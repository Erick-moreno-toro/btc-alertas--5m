from datetime import datetime, timezone
from src.agents.schemas import PropuestaAlerta, RevisionFinal
from src.db.connection import ConfiguracionDB, obtener_conexion


def formatear_mensaje_alerta(
    propuesta: PropuestaAlerta,
    revision: RevisionFinal,
    intervalo: str,
    signal_time: datetime,
    symbol: str = "BTC",
) -> str:
    """Construye un texto legible con los datos clave de una alerta aprobada."""
    return (
        f"[{symbol} | {intervalo}] ALERTA APROBADA: {revision.accion_final}\n"
        f"Hora vela (UTC): {signal_time.astimezone(timezone.utc).strftime('%Y-%m-%d %H:%M')}\n"
        f"Entrada ref: {propuesta.precio_entrada_ref}\n"
        f"Stop Loss: {propuesta.stop_loss} | Take Profit: {propuesta.take_profit}\n"
        f"Confianza: {propuesta.confianza}%\n"
        f"Motivo: {propuesta.motivo}\n"
        f"Auditoría: {revision.notas_riesgo}"
    )


def notificar_alerta_si_aprobada(
    propuesta: PropuestaAlerta,
    revision: RevisionFinal,
    intervalo: str,
    signal_time: datetime,
    symbol: str = "BTC",
) -> bool:
    """Imprime o despacha la alerta únicamente si está aprobada y es BUY/SELL."""
    if not revision.aprobada or revision.accion_final == "NO_TRADE":
        return False

    mensaje = formatear_mensaje_alerta(
        propuesta=propuesta,
        revision=revision,
        intervalo=intervalo,
        signal_time=signal_time,
        symbol=symbol,
    )
    print(mensaje)
    return True


def registrar_operacion_aceptada(
    alert_id: int,
    timeframe: str,
    side: str,
    entry_price: float,
    stop_loss: float | None = None,
    take_profit: float | None = None,
    notes: str | None = None,
    symbol: str = "BTC",
    config: ConfiguracionDB | None = None,
) -> int:
    """Inserta una operación aceptada por el usuario en accepted_trades y devuelve su ID."""
    if side not in ("BUY", "SELL"):
        raise ValueError(f"Dirección inválida para operación aceptada: {side!r}")

    sql = """
        INSERT INTO accepted_trades (
            alert_id, symbol, timeframe, side,
            entry_price, stop_loss, take_profit, notes
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
    """

    with obtener_conexion(config) as conn:
        with conn.cursor() as cur:
            cur.execute(
                sql,
                (
                    alert_id,
                    symbol,
                    timeframe,
                    side,
                    entry_price,
                    stop_loss,
                    take_profit,
                    notes,
                ),
            )
            fila = cur.fetchone()
            return int(fila["id"])