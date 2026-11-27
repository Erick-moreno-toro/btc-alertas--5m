from datetime import datetime, timedelta, timezone
import pandas as pd
from psycopg.rows import dict_row
from src.agents.schemas import PropuestaAlerta, RevisionFinal
from src.db.connection import ConfiguracionDB, obtener_conexion


def guardar_velas(
    df_velas: pd.DataFrame,
    timeframe: str,
    symbol: str = "BTC",
    config: ConfiguracionDB | None = None,
) -> int:
    """Inserta velas en PostgreSQL ignorando duplicados por (timeframe, open_time)."""
    if df_velas.empty:
        return 0

    filas: list[tuple] = []
    for _, row in df_velas.iterrows():
        open_time = pd.Timestamp(row["open_time"])
        if open_time.tzinfo is None:
            open_time = open_time.tz_localize(timezone.utc)
        else:
            open_time = open_time.tz_convert(timezone.utc)

        filas.append(
            (
                symbol,
                timeframe,
                open_time.to_pydatetime(),
                float(row["open"]),
                float(row["high"]),
                float(row["low"]),
                float(row["close"]),
                float(row.get("volume", 0.0)),
                row.get("rsi"),
                row.get("atr"),
            )
        )

    sql = """
        INSERT INTO candles (
            symbol, timeframe, open_time, open, high, low, close, volume, rsi, atr
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (timeframe, open_time) DO NOTHING
    """

    with obtener_conexion(config) as conn:
        with conn.cursor() as cur:
            cur.executemany(sql, filas)
            return cur.rowcount if cur.rowcount is not None else len(filas)


def obtener_velas_recientes(
    timeframe: str,
    limite: int = 200,
    symbol: str = "BTC",
    config: ConfiguracionDB | None = None,
) -> pd.DataFrame:
    """Devuelve las últimas N velas ordenadas cronológicamente para análisis."""
    sql = """
        SELECT open_time, open, high, low, close, volume, rsi, atr
        FROM candles
        WHERE symbol = %s AND timeframe = %s
        ORDER BY open_time DESC
        LIMIT %s
    """

    with obtener_conexion(config) as conn:
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(sql, (symbol, timeframe, limite))
            registros = cur.fetchall()

    if not registros:
        return pd.DataFrame(
            columns=["open_time", "open", "high", "low", "close", "volume", "rsi", "atr"]
        )

    df = pd.DataFrame(registros)
    df = df.sort_values("open_time", ascending=True).reset_index(drop=True)
    for col in ("open", "high", "low", "close", "volume"):
        df[col] = df[col].astype(float)
    return df


def registrar_alerta(
    propuesta: PropuestaAlerta,
    revision: RevisionFinal,
    signal_time: datetime,
    timeframe: str,
    symbol: str = "BTC",
    config: ConfiguracionDB | None = None,
) -> int:
    """Guarda el resultado de la evaluación en trade_alerts y devuelve su ID."""
    sql = """
        INSERT INTO trade_alerts (
            symbol, timeframe, signal_time, action,
            entry_ref, stop_loss, take_profit, confidence,
            approved_by_reviewer, rationale
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
    """
    notas_combinadas = f"{propuesta.motivo} | Auditoría: {revision.notas_riesgo}"

    with obtener_conexion(config) as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql,
                (
                    symbol,
                    timeframe,
                    signal_time,
                    revision.accion_final,
                    propuesta.precio_entrada_ref,
                    propuesta.stop_loss,
                    propuesta.take_profit,
                    propuesta.confianza,
                    revision.aprobada,
                    notas_combinadas,
                ),
            )
            fila = cur.fetchone()
            return int(fila["id"])


def purgar_operaciones_antiguas(
    dias_maximos: int = 30,
    config: ConfiguracionDB | None = None,
) -> int:
    """Elimina de accepted_trades las operaciones aceptadas más antiguas que dias_maximos."""
    if dias_maximos < 1:
        raise ValueError("dias_maximos debe ser al menos 1.")

    fecha_limite = datetime.now(timezone.utc) - timedelta(days=dias_maximos)
    sql = """
        DELETE FROM accepted_trades
        WHERE accepted_at < %s
    """

    with obtener_conexion(config) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (fecha_limite,))
            return cur.rowcount if cur.rowcount is not None else 0