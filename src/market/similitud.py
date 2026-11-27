import numpy as np
import pandas as pd
from src.agents.schemas import HistorialParecido


def calcular_similitud_historica(
    series_cierre: pd.Series,
    ventana_patron: int = 6,
    horizonte_futuro: int = 3,
    umbral_distancia_pct: float = 0.35,
    max_casos: int = 30,
) -> HistorialParecido:
    """Compara la última ventana de retornos de BTC contra ventanas pasadas
    y resume el comportamiento posterior en horizonte_futuro velas."""
    min_requerido = ventana_patron + horizonte_futuro + 2
    if len(series_cierre) < min_requerido:
        return HistorialParecido(
            casos_encontrados=0,
            retorno_prom_15m_pct=0.0,
            acierto_pct=0.0,
            peor_caida_pct=0.0,
        )

    precios = series_cierre.astype(float).reset_index(drop=True)
    retornos = precios.pct_change().dropna().reset_index(drop=True) * 100.0

    if len(retornos) < ventana_patron + horizonte_futuro:
        return HistorialParecido(
            casos_encontrados=0,
            retorno_prom_15m_pct=0.0,
            acierto_pct=0.0,
            peor_caida_pct=0.0,
        )

    patron_actual = retornos.iloc[-ventana_patron:].to_numpy(dtype=float)

    # Deja al menos horizonte_futuro velas después del cierre de cada ventana pasada
    ultimo_fin_patron = len(retornos) - horizonte_futuro
    coincidencias: list[tuple[float, float, float]] = []

    for fin_idx in range(ventana_patron, ultimo_fin_patron + 1):
        inicio_idx = fin_idx - ventana_patron
        ventana_pasada = retornos.iloc[inicio_idx:fin_idx].to_numpy(dtype=float)
        distancia = float(np.mean(np.abs(ventana_pasada - patron_actual)))

        if distancia <= umbral_distancia_pct:
            # retornos[k] mide (precios[k+1] - precios[k]) / precios[k],
            # por lo que retornos[fin_idx - 1] cierra en precios[fin_idx].
            precio_base_idx = fin_idx
            precio_base = float(precios.iloc[precio_base_idx])
            if precio_base <= 0.0:
                continue

            futuro_precios = precios.iloc[
                precio_base_idx + 1 : precio_base_idx + 1 + horizonte_futuro
            ].to_numpy(dtype=float)

            if len(futuro_precios) < horizonte_futuro:
                continue

            retorno_final_pct = ((futuro_precios[-1] - precio_base) / precio_base) * 100.0
            peor_mov_pct = ((float(np.min(futuro_precios)) - precio_base) / precio_base) * 100.0
            coincidencias.append((distancia, retorno_final_pct, peor_mov_pct))

    if not coincidencias:
        return HistorialParecido(
            casos_encontrados=0,
            retorno_prom_15m_pct=0.0,
            acierto_pct=0.0,
            peor_caida_pct=0.0,
        )

    coincidencias.sort(key=lambda item: item[0])
    seleccionadas = coincidencias[:max_casos]

    retornos_finales = np.array([item[1] for item in seleccionadas], dtype=float)
    peores_caidas = np.array([item[2] for item in seleccionadas], dtype=float)

    casos = len(seleccionadas)
    retorno_prom = round(float(np.mean(retornos_finales)), 4)
    acierto = round(float(np.mean(retornos_finales > 0.0) * 100.0), 2)
    peor_caida = round(float(np.min(peores_caidas)), 4)

    return HistorialParecido(
        casos_encontrados=casos,
        retorno_prom_15m_pct=retorno_prom,
        acierto_pct=float(np.clip(acierto, 0.0, 100.0)),
        peor_caida_pct=peor_caida,
    )