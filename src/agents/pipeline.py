from src.agents.schemas import (
    AnalisisContexto,
    FotoMercado,
    PropuestaAlerta,
    RevisionFinal,
)


def analizar_contexto(foto: FotoMercado) -> AnalisisContexto:
    """Evalúa el régimen de BTC y si conviene bloquear la operación."""
    atr_pct = ((foto.atr_14 or 0.0) / foto.precio_cierre) * 100.0
    mov_1m = abs(foto.velas_1m.cambio_neto_pct)

    riesgo_externo = "ALTO" if "evento crítico" in foto.eventos_recientes.lower() else "BAJO"

    if atr_pct >= 1.2 or mov_1m >= 1.5 or foto.velas_1m.max_mecha_ratio >= 3.0:
        return AnalisisContexto(
            estado_mercado="MUY_VOLATIL",
            riesgo_externo=riesgo_externo,
            bloquear_operacion=True,
            notas="Volatilidad elevada o mechas largas en sub-velas de 1m.",
        )

    if foto.volumen_relativo < 0.5:
        return AnalisisContexto(
            estado_mercado="POCA_ACTIVIDAD",
            riesgo_externo=riesgo_externo,
            bloquear_operacion=True,
            notas="Volumen relativo bajo; liquidez insuficiente para señal limpia.",
        )

    if abs(foto.velas_1m.cambio_neto_pct) >= 0.45 and foto.volumen_relativo >= 1.1:
        return AnalisisContexto(
            estado_mercado="TENDENCIA",
            riesgo_externo=riesgo_externo,
            bloquear_operacion=riesgo_externo == "ALTO",
            notas="Impulso direccional acompañado de volumen relativo superior al promedio.",
        )

    return AnalisisContexto(
        estado_mercado="RANGO",
        riesgo_externo=riesgo_externo,
        bloquear_operacion=riesgo_externo == "ALTO",
        notas="Mercado en rango moderado.",
    )


def proponer_alerta(foto: FotoMercado, contexto: AnalisisContexto) -> PropuestaAlerta:
    """Genera una propuesta BUY/SELL o cae en NO_TRADE cuando no hay ventaja clara."""
    if (
        contexto.bloquear_operacion
        or foto.rsi_14 is None
        or foto.atr_14 is None
        or foto.atr_14 <= 0.0
    ):
        return PropuestaAlerta(
            accion="NO_TRADE",
            precio_entrada_ref=None,
            stop_loss=None,
            take_profit=None,
            confianza=0.0,
            motivo="Contexto bloqueado o indicadores incompletos para operar BTC.",
        )

    hist = foto.historial_parecido
    entrada = round(foto.precio_cierre, 2)
    riesgo_sl = round(foto.atr_14 * 1.2, 2)
    recompensa_tp = round(foto.atr_14 * 2.0, 2)

    if (
        foto.rsi_14 <= 35.0
        and foto.velas_1m.cambio_neto_pct > 0.0
        and hist.casos_encontrados >= 5
        and hist.acierto_pct >= 55.0
    ):
        return PropuestaAlerta(
            accion="BUY",
            precio_entrada_ref=entrada,
            stop_loss=max(round(entrada - riesgo_sl, 2), 0.01),
            take_profit=round(entrada + recompensa_tp, 2),
            confianza=round(min(hist.acierto_pct, 95.0), 2),
            motivo="Rebote de sobreventa en RSI con respaldo histórico positivo.",
        )

    if (
        foto.rsi_14 >= 65.0
        and foto.velas_1m.cambio_neto_pct < 0.0
        and hist.casos_encontrados >= 5
        and hist.acierto_pct >= 55.0
    ):
        return PropuestaAlerta(
            accion="SELL",
            precio_entrada_ref=entrada,
            stop_loss=round(entrada + riesgo_sl, 2),
            take_profit=max(round(entrada - recompensa_tp, 2), 0.01),
            confianza=round(min(hist.acierto_pct, 95.0), 2),
            motivo="Rechazo desde zona alta de RSI con confirmación en 1m e historial.",
        )

    return PropuestaAlerta(
        accion="NO_TRADE",
        precio_entrada_ref=None,
        stop_loss=None,
        take_profit=None,
        confianza=25.0,
        motivo="Sin confluencia suficiente entre RSI, sub-velas de 1m y similitud histórica.",
    )


def revisar_propuesta(
    foto: FotoMercado,
    contexto: AnalisisContexto,
    propuesta: PropuestaAlerta,
) -> RevisionFinal:
    """Audita riesgos antes de aprobar una alerta; fuerza NO_TRADE ante anomalías."""
    if propuesta.accion == "NO_TRADE" or contexto.bloquear_operacion:
        return RevisionFinal(
            aprobada=False,
            accion_final="NO_TRADE",
            notas_riesgo="Operación no aprobada: propuesta NO_TRADE o contexto bloqueado.",
        )

    if foto.velas_1m.max_mecha_ratio > 2.5:
        return RevisionFinal(
            aprobada=False,
            accion_final="NO_TRADE",
            notas_riesgo="Bloqueada por mecha excesiva en sub-velas de 1m.",
        )

    if foto.historial_parecido.casos_encontrados < 5:
        return RevisionFinal(
            aprobada=False,
            accion_final="NO_TRADE",
            notas_riesgo="Bloqueada por muestra histórica insuficiente.",
        )

    if (
        propuesta.precio_entrada_ref is None
        or propuesta.stop_loss is None
        or propuesta.take_profit is None
    ):
        return RevisionFinal(
            aprobada=False,
            accion_final="NO_TRADE",
            notas_riesgo="Faltan niveles de entrada, stop loss o take profit.",
        )

    return RevisionFinal(
        aprobada=True,
        accion_final=propuesta.accion,
        notas_riesgo="Aprobada tras validar contexto, mechas de 1m, historial y niveles.",
    )


def ejecutar_cadena_agentes(
    foto: FotoMercado,
) -> tuple[AnalisisContexto, PropuestaAlerta, RevisionFinal]:
    """Ejecuta la cadena completa y cae de forma segura en NO_TRADE ante cualquier fallo."""
    try:
        contexto = analizar_contexto(foto)
        propuesta = proponer_alerta(foto, contexto)
        revision = revisar_propuesta(foto, contexto, propuesta)
        return contexto, propuesta, revision
    except Exception as exc:
        contexto_seguro = AnalisisContexto(
            estado_mercado="MUY_VOLATIL",
            riesgo_externo="ALTO",
            bloquear_operacion=True,
            notas=f"Fallo controlado en cadena de agentes: {exc}",
        )
        propuesta_segura = PropuestaAlerta(
            accion="NO_TRADE",
            precio_entrada_ref=None,
            stop_loss=None,
            take_profit=None,
            confianza=0.0,
            motivo="Caída segura a NO_TRADE por excepción en evaluación.",
        )
        revision_segura = RevisionFinal(
            aprobada=False,
            accion_final="NO_TRADE",
            notas_riesgo="Bloqueo automático por excepción durante la revisión.",
        )
        return contexto_seguro, propuesta_segura, revision_segura
