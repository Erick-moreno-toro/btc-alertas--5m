from pathlib import Path
import sys

RAIZ_PROYECTO = str(Path(__file__).resolve().parent.parent)
if RAIZ_PROYECTO not in sys.path:
    sys.path.insert(0, RAIZ_PROYECTO)

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from src.db.connection import cargar_config_db, obtener_conexion
from src.notifiers.alerts import registrar_operacion_aceptada

st.set_page_config(
    page_title="BTC 5m - Velas y Señales",
    layout="wide",
)

st.title("Monitor Visual BTC (5m) — Velas Japonesas y Señales")


@st.cache_data(ttl=15)
def cargar_datos_dashboard(limite_velas: int = 150, limite_alertas: int = 50):
    """Carga velas de 5m, alertas y operaciones aceptadas desde PostgreSQL."""
    cfg = cargar_config_db()

    with obtener_conexion(cfg) as conn:
        df_velas = pd.read_sql(
            """
            SELECT open_time, open, high, low, close, volume, rsi, atr
            FROM candles
            WHERE symbol = 'BTC' AND timeframe = '5m'
            ORDER BY open_time DESC
            LIMIT %s
            """,
            conn,
            params=(limite_velas,),
        )

        df_alertas = pd.read_sql(
            """
            SELECT id, signal_time, action, entry_ref, stop_loss, take_profit,
                   confidence, approved_by_reviewer, rationale
            FROM trade_alerts
            WHERE symbol = 'BTC' AND timeframe = '5m'
            ORDER BY signal_time DESC, id DESC
            LIMIT %s
            """,
            conn,
            params=(limite_alertas,),
        )

        df_aceptadas = pd.read_sql(
            """
            SELECT id, alert_id, timeframe, side, entry_price,
                   stop_loss, take_profit, notes, accepted_at
            FROM accepted_trades
            WHERE symbol = 'BTC'
            ORDER BY id DESC
            LIMIT 25
            """,
            conn,
        )

    if not df_velas.empty:
        df_velas["open_time"] = pd.to_datetime(df_velas["open_time"], utc=True)
        df_velas = df_velas.sort_values("open_time", ascending=True).reset_index(drop=True)
        for col in ("open", "high", "low", "close", "volume"):
            df_velas[col] = df_velas[col].astype(float)

    if not df_alertas.empty:
        df_alertas["signal_time"] = pd.to_datetime(df_alertas["signal_time"], utc=True)

    return df_velas, df_alertas, df_aceptadas


# Barra lateral de controles
with st.sidebar:
    st.header("Controles")
    limite_velas = st.slider("Velas de 5m a mostrar", min_value=50, max_value=300, value=150, step=25)
    solo_aprobadas = st.checkbox("Mostrar solo alertas aprobadas en gráfico", value=True)
    if st.button("Actualizar ahora"):
        st.cache_data.clear()

df_velas, df_alertas, df_aceptadas = cargar_datos_dashboard(limite_velas=limite_velas)

if df_velas.empty:
    st.warning("No hay velas de '5m' en la tabla candles para BTC todavía.")
    st.stop()

# Métricas superiores
ultima = df_velas.iloc[-1]
aprobadas_count = int(df_alertas["approved_by_reviewer"].fillna(False).sum()) if not df_alertas.empty else 0

m1, m2, m3, m4 = st.columns(4)
m1.metric("Último cierre BTC (5m)", f"${ultima['close']:,.2f}")
m2.metric("RSI (14)", f"{ultima['rsi']}" if pd.notna(ultima["rsi"]) else "N/A")
m3.metric("ATR (14)", f"{ultima['atr']}" if pd.notna(ultima["atr"]) else "N/A")
m4.metric("Alertas aprobadas (recientes)", aprobadas_count)

# Gráfico combinado: Velas japonesas (arriba) + RSI 14 (abajo)
fig = make_subplots(
    rows=2,
    cols=1,
    shared_xaxes=True,
    vertical_spacing=0.06,
    row_heights=[0.74, 0.26],
    subplot_titles=("BTC/USDT 5m — Velas Japonesas y Señales", "RSI (14)"),
)

fig.add_trace(
    go.Candlestick(
        x=df_velas["open_time"],
        open=df_velas["open"],
        high=df_velas["high"],
        low=df_velas["low"],
        close=df_velas["close"],
        name="Velas 5m",
    ),
    row=1,
    col=1,
)

# Filtrar señales BUY / SELL dentro del rango visible de velas
if not df_alertas.empty:
    rango_inicio = df_velas["open_time"].min()
    rango_fin = df_velas["open_time"].max()

    senales = df_alertas[
        df_alertas["action"].isin(["BUY", "SELL"])
        & (df_alertas["signal_time"] >= rango_inicio)
        & (df_alertas["signal_time"] <= rango_fin)
    ].copy()

    if solo_aprobadas:
        senales = senales[senales["approved_by_reviewer"] == True]  # noqa: E712

    # Asociar precio de referencia (entry_ref o close de la vela más cercana)
    precios_close = df_velas.set_index("open_time")["close"]
    y_senales: list[float] = []
    for _, row_al in senales.iterrows():
        if pd.notna(row_al["entry_ref"]):
            y_senales.append(float(row_al["entry_ref"]))
        else:
            idx_cercano = precios_close.index.get_indexer([row_al["signal_time"]], method="nearest")[0]
            y_senales.append(float(precios_close.iloc[idx_cercano]))
    senales["y_plot"] = y_senales

    compras = senales[senales["action"] == "BUY"]
    ventas = senales[senales["action"] == "SELL"]

    if not compras.empty:
        fig.add_trace(
            go.Scatter(
                x=compras["signal_time"],
                y=compras["y_plot"],
                mode="markers",
                name="BUY",
                marker=dict(symbol="triangle-up", size=14, color="#16a34a"),
                text=[
                    f"ID #{r.id} | Conf: {r.confidence}% | SL: {r.stop_loss} | TP: {r.take_profit}"
                    for _, r in compras.iterrows()
                ],
                hovertemplate="%{text}<br>Hora: %{x}<br>Precio: %{y}<extra>BUY</extra>",
            ),
            row=1,
            col=1,
        )

    if not ventas.empty:
        fig.add_trace(
            go.Scatter(
                x=ventas["signal_time"],
                y=ventas["y_plot"],
                mode="markers",
                name="SELL",
                marker=dict(symbol="triangle-down", size=14, color="#dc2626"),
                text=[
                    f"ID #{r.id} | Conf: {r.confidence}% | SL: {r.stop_loss} | TP: {r.take_profit}"
                    for _, r in ventas.iterrows()
                ],
                hovertemplate="%{text}<br>Hora: %{x}<br>Precio: %{y}<extra>SELL</extra>",
            ),
            row=1,
            col=1,
        )

# Subplot inferior: RSI (14) + niveles 35 / 65
if df_velas["rsi"].notna().any():
    fig.add_trace(
        go.Scatter(
            x=df_velas["open_time"],
            y=df_velas["rsi"].astype(float),
            mode="lines",
            name="RSI (14)",
        ),
        row=2,
        col=1,
    )
    fig.add_hline(y=35, line_dash="dot", row=2, col=1)
    fig.add_hline(y=65, line_dash="dot", row=2, col=1)

fig.update_layout(
    height=680,
    xaxis_rangeslider_visible=False,
    hovermode="x unified",
)
fig.update_yaxes(title_text="Precio (USDT)", row=1, col=1)
fig.update_yaxes(title_text="RSI", range=[0, 100], row=2, col=1)

st.plotly_chart(fig, use_container_width=True)

# Aceptar una alerta aprobada directamente en accepted_trades
st.subheader("Registrar alerta aprobada en accepted_trades")
if not df_alertas.empty:
    aprobadas_df = df_alertas[
        (df_alertas["approved_by_reviewer"] == True)  # noqa: E712
        & (df_alertas["action"].isin(["BUY", "SELL"]))
    ]
    if not aprobadas_df.empty:
        opciones = {
            f"#{int(r.id)} | {r.action} @ {r.entry_ref} ({r.signal_time.strftime('%Y-%m-%d %H:%M UTC')})": r
            for _, r in aprobadas_df.iterrows()
        }
        seleccion_etiqueta = st.selectbox("Selecciona una alerta aprobada", list(opciones.keys()))
        alerta_sel = opciones[seleccion_etiqueta]
        notas_usuario = st.text_input("Notas (opcional)", value="Aceptada desde dashboard")

        if st.button("Aceptar operación"):
            cfg = cargar_config_db()
            precio_entrada = float(alerta_sel["entry_ref"] if pd.notna(alerta_sel["entry_ref"]) else ultima["close"])
            sl_val = float(alerta_sel["stop_loss"]) if pd.notna(alerta_sel["stop_loss"]) else None
            tp_val = float(alerta_sel["take_profit"]) if pd.notna(alerta_sel["take_profit"]) else None

            nuevo_id = registrar_operacion_aceptada(
                alert_id=int(alerta_sel["id"]),
                timeframe="5m",
                side=str(alerta_sel["action"]),
                entry_price=precio_entrada,
                stop_loss=sl_val,
                take_profit=tp_val,
                notes=notas_usuario,
                symbol="BTC",
                config=cfg,
            )
            st.cache_data.clear()
            st.success(f"Operación guardada en accepted_trades con ID #{nuevo_id}.")
            st.rerun()
    else:
        st.info("No hay alertas BUY/SELL aprobadas disponibles para aceptar en este momento.")

# Tablas de historial
st.subheader("Historial reciente de alertas (trade_alerts)")
st.dataframe(df_alertas, use_container_width=True)

st.subheader("Operaciones aceptadas (accepted_trades)")
st.dataframe(df_aceptadas, use_container_width=True)