from datetime import datetime, timezone
from typing import Literal
import httpx
import pandas as pd
from src.db.connection import ConfiguracionDB
from src.db.repositorio import guardar_velas, obtener_velas_recientes

IntervaloVela = Literal["1m", "5m", "10m"]

_INTERVALOS_API: dict[IntervaloVela, str] = {
    "1m": "1m",
    "5m": "5m",
    "10m": "10m",
}


def descargar_velas_cerradas_btc(
    intervalo: IntervaloVela,
    limite: int = 200,
    symbol_api: str = "BTCUSDT",
    timeout_seg: float = 10.0,
) -> pd.DataFrame:
    """Descarga velas históricas y excluye la vela abierta actual."""
    limite_api = min(max(limite + 2, 5), 1000)
    url = "https://api.binance.com/api/v3/klines"
    params = {
        "symbol": symbol_api,
        "interval": _INTERVALOS_API[intervalo],
        "limit": limite_api,
    }

    with httpx.Client(timeout=timeout_seg) as cliente:
        respuesta = cliente.get(url, params=params)
        respuesta.raise_for_status()
        payload = respuesta.json()

    if not isinstance(payload, list) or not payload:
        return pd.DataFrame(
            columns=["open_time", "open", "high", "low", "close", "volume"]
        )

    ahora_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    filas: list[dict] = []

    for item in payload:
        open_time_ms = int(item[0])
        close_time_ms = int(item[6])
        # Solo conservar velas ya cerradas
        if close_time_ms >= ahora_ms:
            continue

        filas.append(
            {
                "open_time": datetime.fromtimestamp(open_time_ms / 1000.0, tz=timezone.utc),
                "open": float(item[1]),
                "high": float(item[2]),
                "low": float(item[3]),
                "close": float(item[4]),
                "volume": float(item[5]),
            }
        )

    if not filas:
        return pd.DataFrame(
            columns=["open_time", "open", "high", "low", "close", "volume"]
        )

    df = pd.DataFrame(filas).sort_values("open_time", ascending=True).tail(limite)
    return df.reset_index(drop=True)


def sincronizar_velas_btc(
    intervalo: IntervaloVela,
    limite: int = 200,
    symbol_db: str = "BTC",
    config: ConfiguracionDB | None = None,
) -> pd.DataFrame:
    """Descarga velas cerradas de BTC, las guarda en PostgreSQL y devuelve el historial."""
    df_nuevo = descargar_velas_cerradas_btc(intervalo=intervalo, limite=limite)
    if not df_nuevo.empty:
        guardar_velas(
            df_velas=df_nuevo,
            timeframe=intervalo,
            symbol=symbol_db,
            config=config,
        )
    return obtener_velas_recientes(
        timeframe=intervalo,
        limite=limite,
        symbol=symbol_db,
        config=config,
    )