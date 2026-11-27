import time
from typing import Literal
from src.agents.pipeline import ejecutar_cadena_agentes
from src.db.connection import ConfiguracionDB, cargar_config_db
from src.db.repositorio import purgar_operaciones_antiguas, registrar_alerta
from src.market.fetcher import sincronizar_velas_btc
from src.market.foto_mercado import construir_foto_mercado
from src.market.similitud import calcular_similitud_historica
from src.notifiers.alerts import notificar_alerta_si_aprobada

IntervaloOperacion = Literal["5m", "15m"]


def ejecutar_ciclo_btc(
    intervalo: IntervaloOperacion = "5m",
    dias_retencion_trades: int = 30,
    config: ConfiguracionDB | None = None,
) -> None:
    """Ejecuta una iteración completa para BTC sobre el marco de 5m o 10m."""
    cfg = config or cargar_config_db()

    df_principal = sincronizar_velas_btc(
        intervalo=intervalo,
        limite=200,
        symbol_db="BTC",
        config=cfg,
    )
    df_1m = sincronizar_velas_btc(
        intervalo="1m",
        limite=60,
        symbol_db="BTC",
        config=cfg,
    )

    if df_principal.empty or df_1m.empty:
        print(f"[BTC | {intervalo}] Sin suficientes velas cerradas para evaluar.")
        return

    historial = calcular_similitud_historica(series_cierre=df_principal["close"])
    foto = construir_foto_mercado(
        df_principal=df_principal,
        df_1m=df_1m,
        historial_parecido=historial,
        intervalo=intervalo,
        activo="BTC",
    )

    _, propuesta, revision = ejecutar_cadena_agentes(foto)

    registrar_alerta(
        propuesta=propuesta,
        revision=revision,
        signal_time=foto.cierre_vela_hora,
        timeframe=intervalo,
        symbol="BTC",
        config=cfg,
    )

    notificar_alerta_si_aprobada(
        propuesta=propuesta,
        revision=revision,
        intervalo=intervalo,
        signal_time=foto.cierre_vela_hora,
        symbol="BTC",
    )

    purgar_operaciones_antiguas(dias_maximos=dias_retencion_trades, config=cfg)


def correr_bucle(
    intervalo: IntervaloOperacion = "5m",
    dias_retencion_trades: int = 30,
) -> None:
    """Ejecuta el ciclo continuamente cada 5 o 10 minutos."""
    segundos_espera = 300 if intervalo == "5m" else 600
    cfg = cargar_config_db()

    while True:
        try:
            ejecutar_ciclo_btc(
                intervalo=intervalo,
                dias_retencion_trades=dias_retencion_trades,
                config=cfg,
            )
        except Exception as exc:
            print(f"[BTC | {intervalo}] Error en ciclo (modo seguro NO_TRADE): {exc}")
        time.sleep(segundos_espera)


if __name__ == "__main__":
    correr_bucle(intervalo="5m", dias_retencion_trades=30)