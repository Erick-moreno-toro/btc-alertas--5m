from collections.abc import Iterator
from contextlib import contextmanager
import os
from pydantic import BaseModel, Field
import psycopg
from psycopg.rows import dict_row


class ConfiguracionDB(BaseModel):
    host: str = Field(default="localhost", min_length=1)
    port: int = Field(default=5432, ge=1, le=65535)
    dbname: str = Field(default="mercado_btc", min_length=1)
    user: str = Field(default="btc_user", min_length=1)
    password: str = Field(default="erick", min_length=1)


def cargar_config_db() -> ConfiguracionDB:
    """Carga y valida los parametros de PostgreSQL desde el entorno."""
    puerto_raw = os.getenv("DB_PORT", "5432")
    try:
        puerto = int(puerto_raw)
    except ValueError as exc:
        raise ValueError(f"DB_PORT invalido: {puerto_raw!r}") from exc

    return ConfiguracionDB(
        host=os.getenv("DB_HOST", "localhost"),
        port=puerto,
        dbname=os.getenv("DB_NAME", "mercado_btc"),
        user=os.getenv("DB_USER", "btc_user"),
        password=os.getenv("DB_PASSWORD", "erick"),
    )


@contextmanager
def obtener_conexion(config: ConfiguracionDB | None = None) -> Iterator[psycopg.Connection]:
    """Abre una conexion a PostgreSQL, confirma en exito y revierte si hay error."""
    cfg = config or cargar_config_db()
    conn = psycopg.connect(
        host=cfg.host,
        port=cfg.port,
        dbname=cfg.dbname,
        user=cfg.user,
        password=cfg.password,
        row_factory=dict_row,
        connect_timeout=5,
    )
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()