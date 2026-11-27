from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field



class ResumenVelas1m(BaseModel):
    velas_evaluadas: int = Field(..., ge=1)
    velas_alcistas: int = Field(..., ge=0)
    velas_bajistas: int = Field(..., ge=0)
    cambio_neto_pct: float
    max_mecha_ratio: float = Field(..., ge=0.0)
    
    
class HistorialParecido(BaseModel):
    casos_encontrados: int = Field(..., ge=0)
    retorno_prom_15m_pct: float
    acierto_pct : float = Field(..., ge=0.0, le=100.0)
    peor_caida_pct: float
    
    
class FotoMercado(BaseModel):
    activo : str ="BTC"
    intervalo: Literal["5m", "10m"]
    cierre_vela_hora: datetime
    precio_cierre: float = Field(..., gt=0)
    volumen: float = Field(..., ge=0)
    volumen_relativo:float = Field(..., ge=0)
    rsi_14: float | None = Field(default=None, ge=0.0, le=100) #indice de fuerza relativa scilador de impulso técnico que mide la velocidad y magnitud de los cambios recientes en el precio de un activo en una escala de 0 a 100.
    atr_14: float |None = Field(default=None, ge=0.0) # rango verdadero promedio indicador de análisis técnico que mide la volatilidad de un activo durante un período determinado
    velas_1m: ResumenVelas1m
    historial_parecido: HistorialParecido
    eventos_recientes: str = "Sin eventos criticos reportados."
    
    
class AnalisisContexto(BaseModel):
    estado_mercado: Literal["TENDENCIA", "RANGO", "MUY_VOLATIL", "POCA_ACTIVIDAD"]
    riesgo_externo: Literal["BAJO", "MEDIO", "ALTO"]
    bloquear_operacion: bool = False
    notas: str
    
    
class PropuestaAlerta(BaseModel):
    accion: Literal["BUY", "SELL", "NO_TRADE"]
    precio_entrada_ref: float | None = Field(default=None, gt=0)
    stop_loss: float | None =Field(default=None, gt=0)
    take_profit: float | None = Field(default=None, gt=0)
    confianza: float = Field(..., ge=0.0, le=100.0)
    motivo:str
    
    
class RevisionFinal(BaseModel):
    aprobada: bool
    accion_final: Literal["BUY", "SELL", "NO_TRADE"]
    notas_riesgo: str
    

 
    