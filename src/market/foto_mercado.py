from typing import Literal
import pandas as pd
from src.agents.schemas import FotoMercado, HistorialParecido
from src.market.indicadores import (
    calcular_atr,
    calcular_rsi,
    calcular_volumen_relativo,
    resumir_velas_1m,
)


def _asegurar_historial_parecido(
    historial: HistorialParecido | dict | None,
) -> HistorialParecido:
    if isinstance(historial, HistorialParecido):
        return historial
    if isinstance(historial, dict):
        return HistorialParecido(**historial)
    return HistorialParecido()


def construir_foto_mercado(
    df_principal: pd.DataFrame,
    df_1m: pd.DataFrame,
    historial_parecido: HistorialParecido | dict | None,
    intervalo: Literal["5m", "10m"],
    activo: str = "BTC",
    eventos_recientes: str = "Sin eventos críticos reportados.",
) -> FotoMercado:
    """Une indicadores, sub-velas de 1m y similitud histórica en una FotoMercado válida."""
    if df_principal.empty:
        raise ValueError("El DataFrame principal de velas está vacío.")

    ultima = df_principal.iloc[-1]
    n_velas_1m = 5 if intervalo == "5m" else 10

    rsi_14 = calcular_rsi(df_principal["close"], periodo=14)
    atr_14 = calcular_atr(df_principal, periodo=14)
    volumen_relativo = calcular_volumen_relativo(df_principal["volume"], ventana=20)
    velas_1m = resumir_velas_1m(df_1m, ultimas_n=n_velas_1m)
    historial_normalizado = _asegurar_historial_parecido(historial_parecido)

    return FotoMercado(
        activo=activo,
        intervalo=intervalo,
        cierre_vela_hora=pd.Timestamp(ultima["open_time"]).to_pydatetime(),
        precio_cierre=float(ultima["close"]),
        volumen=float(ultima["volume"]),
        volumen_relativo=volumen_relativo,
        rsi_14=rsi_14,
        atr_14=atr_14,
        velas_1m=velas_1m,
        historial_parecido=historial_normalizado,
        eventos_recientes=eventos_recientes,
    )