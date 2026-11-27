import numpy as np
import pandas as pd
from src.agents.schemas import ResumenVelas1m


def calcular_rsi(series_cierre: pd.Series, periodo: int = 14) -> float | None:
    """Calcula RSI de Wilder y devuelve el último valor o None si hay pocos datos."""
    if len(series_cierre) < periodo + 1:
        return None

    delta = series_cierre.diff()
    ganancias = delta.clip(lower=0.0)
    perdidas = (-delta.clip(upper=0.0))

    avg_ganancia = ganancias.ewm(alpha=1 / periodo, min_periods=periodo, adjust=False).mean()
    avg_perdida = perdidas.ewm(alpha=1 / periodo, min_periods=periodo, adjust=False).mean()

    ultimo_per = float(avg_perdida.iloc[-1])
    ultimo_gan = float(avg_ganancia.iloc[-1])

    if ultimo_per == 0.0:
        return 100.0 if ultimo_gan > 0.0 else 50.0

    rs = ultimo_gan / ultimo_per
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return round(float(np.clip(rsi, 0.0, 100.0)), 4)


def calcular_atr(df_velas: pd.DataFrame, periodo: int = 14) -> float | None:
    """Calcula ATR sobre un DataFrame con columnas high, low y close."""
    columnas_requeridas = {"high", "low", "close"}
    if not columnas_requeridas.issubset(df_velas.columns) or len(df_velas) < periodo + 1:
        return None

    high = df_velas["high"].astype(float)
    low = df_velas["low"].astype(float)
    close_prev = df_velas["close"].astype(float).shift(1)

    tr1 = high - low
    tr2 = (high - close_prev).abs()
    tr3 = (low - close_prev).abs()

    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / periodo, min_periods=periodo, adjust=False).mean()
    valor = float(atr.iloc[-1])
    return round(max(valor, 0.0), 6)


def calcular_volumen_relativo(series_volumen: pd.Series, ventana: int = 20) -> float:
    """Compara el último volumen con el promedio reciente; devuelve >= 0."""
    if series_volumen.empty:
        return 0.0

    ultimo_vol = float(series_volumen.iloc[-1])
    if len(series_volumen) < 2:
        return 1.0 if ultimo_vol > 0 else 0.0

    base = series_volumen.iloc[-(ventana + 1):-1]
    if base.empty:
        base = series_volumen.iloc[:-1]

    promedio = float(base.mean())
    if promedio <= 0.0:
        return 0.0

    return round(max(ultimo_vol / promedio, 0.0), 4)


def resumir_velas_1m(df_1m: pd.DataFrame, ultimas_n: int = 5) -> ResumenVelas1m:
    """Resume las últimas N velas de 1m para entender la estructura interna y mechas."""
    if df_1m.empty:
        raise ValueError("El DataFrame de velas de 1m está vacío.")

    sub = df_1m.tail(ultimas_n).copy()
    for col in ("open", "high", "low", "close"):
        sub[col] = sub[col].astype(float)

    alcistas = int((sub["close"] > sub["open"]).sum())
    bajistas = int((sub["close"] < sub["open"]).sum())

    precio_inicial = float(sub["open"].iloc[0])
    precio_final = float(sub["close"].iloc[-1])
    cambio_neto_pct = round(((precio_final - precio_inicial) / precio_inicial) * 100.0, 4)

    cuerpo = (sub["close"] - sub["open"]).abs()
    mecha_sup = sub["high"] - sub[["open", "close"]].max(axis=1)
    mecha_inf = sub[["open", "close"]].min(axis=1) - sub["low"]
    mecha_max_vela = pd.concat([mecha_sup, mecha_inf], axis=1).max(axis=1)

    piso_cuerpo = np.maximum(cuerpo.values, precio_final * 0.0001)
    ratios = mecha_max_vela.values / piso_cuerpo
    max_mecha_ratio = round(float(np.max(ratios)), 4)

    return ResumenVelas1m(
        velas_evaluadas=len(sub),
        velas_alcistas=alcistas,
        velas_bajistas=bajistas,
        cambio_neto_pct=cambio_neto_pct,
        max_mecha_ratio=max(max_mecha_ratio, 0.0),
    )


def calcular_serie_rsi(series_cierre: pd.Series, periodo: int = 14) -> pd.Series:
    """Calcula la serie histórica de RSI de Wilder (None donde no hay datos suficientes)."""
    resultado = pd.Series([None] * len(series_cierre), index=series_cierre.index, dtype=object)
    if len(series_cierre) < periodo + 1:
        return resultado

    cierres = series_cierre.astype(float)
    delta = cierres.diff()
    ganancias = delta.clip(lower=0.0)
    perdidas = (-delta.clip(upper=0.0))

    avg_ganancia = ganancias.ewm(alpha=1 / periodo, min_periods=periodo, adjust=False).mean()
    avg_perdida = perdidas.ewm(alpha=1 / periodo, min_periods=periodo, adjust=False).mean()

    for idx in range(periodo, len(cierres)):
        gan = float(avg_ganancia.iloc[idx])
        per = float(avg_perdida.iloc[idx])
        if pd.isna(gan) or pd.isna(per):
            continue
        if per == 0.0:
            rsi_val = 100.0 if gan > 0.0 else 50.0
        else:
            rs = gan / per
            rsi_val = float(np.clip(100.0 - (100.0 / (1.0 + rs)), 0.0, 100.0))
        resultado.iloc[idx] = round(rsi_val, 4)

    return resultado


def calcular_serie_atr(df_velas: pd.DataFrame, periodo: int = 14) -> pd.Series:
    """Calcula la serie histórica de ATR de Wilder (None donde no hay datos suficientes)."""
    resultado = pd.Series([None] * len(df_velas), index=df_velas.index, dtype=object)
    columnas_requeridas = {"high", "low", "close"}
    if not columnas_requeridas.issubset(df_velas.columns) or len(df_velas) < periodo + 1:
        return resultado

    high = df_velas["high"].astype(float)
    low = df_velas["low"].astype(float)
    close_prev = df_velas["close"].astype(float).shift(1)

    tr1 = high - low
    tr2 = (high - close_prev).abs()
    tr3 = (low - close_prev).abs()

    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr_serie = tr.ewm(alpha=1 / periodo, min_periods=periodo, adjust=False).mean()

    for idx in range(periodo, len(df_velas)):
        val = float(atr_serie.iloc[idx])
        if not pd.isna(val):
            resultado.iloc[idx] = round(max(val, 0.0), 6)

    return resultado