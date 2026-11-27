# btc-alertas-5m — Pipeline de Alertas BTC/USDT (5m) y Monitor Visual

Sistema automatizado desarrollado en Python para sincronizar velas de **BTC/USDT** desde Binance, calcular indicadores técnicos, evaluar señales mediante un flujo multi-agente, almacenar la información en **PostgreSQL** y visualizar el mercado mediante un dashboard interactivo con **Streamlit** y **Plotly**.

El proyecto centraliza el seguimiento del mercado en intervalos de 5 minutos, desde la ingesta de datos hasta la evaluación y auditoría de alertas, el registro manual de operaciones aceptadas y su consulta visual.

> **Nota:** Esta herramienta está destinada al análisis técnico y al apoyo de decisiones manuales. No constituye asesoría financiera ni garantiza movimientos de precio en un plazo específico.

---

# 📁 Estructura del Proyecto

```text
btc-alertas-5m/
│
├── src/
│   ├── agents/
│   │   └── pipeline.py          # Flujo multi-agente: Context, Strategy y Reviewer
│   │
│   ├── db/
│   │   └── connection.py        # Configuración y conexión a PostgreSQL (mercado_btc)
│   │
│   ├── market/
│   │   └── ...                  # Sincronización Binance, RSI, ATR, volumen, 1m y similitud histórica
│   │
│   ├── notifiers/
│   │   └── alerts.py            # Registro de operaciones aceptadas, retención y notificaciones
│   │
│   ├── dashboard.py             # Monitor visual con Streamlit y Plotly (puerto 8501)
│   │
│   └── main.py                  # Orquestación del ciclo único y del bucle continuo
│
├── docker-compose.yml           # Servicio de base de datos PostgreSQL
├── .env.example                 # Plantilla de variables de entorno
├── .gitignore                   # Exclusiones de Git (.env, .venv/, logs/, etc.)
└── README.md                    # Documentación técnica del proyecto
```

---

# 🛠️ Resumen Detallado de Módulos y Funcionamiento

A continuación se detalla cada componente del sistema, su responsabilidad y las decisiones técnicas descritas para el proyecto.

## 1. Base de Datos y Conexión (`src/db/` y `docker-compose.yml`)

**Persistencia en PostgreSQL (`mercado_btc`):**

- Centraliza la información del sistema en las tablas `candles`, `trade_alerts` y `accepted_trades`.
- Utiliza `cargar_config_db` y `obtener_conexion` para cargar la configuración y establecer la conexión con PostgreSQL.
- Las velas descargadas, las alertas generadas y las operaciones aceptadas quedan almacenadas para su consulta posterior.

**Retención de operaciones (`dias_retencion_trades`):**

- Permite depurar registros antiguos de `accepted_trades`.
- La retención predeterminada descrita para el proyecto es de **30 días**.
- El periodo puede configurarse mediante el parámetro `dias_retencion_trades`.

**Entorno WSL2 + Docker:**

- PostgreSQL se ejecuta como servicio mediante Docker Compose.
- La aplicación Python se ejecuta desde el entorno virtual de WSL2 y se conecta a la base de datos.

## 2. Mercado e Indicadores Técnicos (`src/market/`)

**Sincronización de velas:**

- El intervalo principal de análisis es `5m`.
- También se consulta información de `1m` para obtener un resumen de microestructura.
- Se descargan velas cerradas de BTC/USDT desde la API de Binance.
- Los datos sincronizados se persisten en PostgreSQL, en la tabla `candles`.

**Cálculo de indicadores y contexto:**

- **RSI (14) de Wilder:** indicador utilizado para evaluar el comportamiento del movimiento del precio.
- **ATR (14):** métrica de rango verdadero promedio para analizar la volatilidad.
- **Volumen relativo:** permite comparar la actividad de volumen con su referencia.
- **Microestructura `1m`:** aporta información de un intervalo inferior al marco principal.
- **Similitud histórica:** incorpora métricas de comparación con comportamientos de mercado anteriores.

## 3. Flujo Multi-Agente (`src/agents/pipeline.py`)

El pipeline separa la evaluación de señales en tres responsabilidades:

- **Context:** reúne y analiza el contexto de mercado y los indicadores disponibles.
- **Strategy:** propone una acción entre `BUY`, `SELL` o `NO_TRADE`.
- **Reviewer:** revisa la propuesta y determina si queda aprobada.

La propuesta de estrategia contempla los siguientes campos:

- `entry_ref`: precio de referencia de entrada.
- `stop_loss`: nivel de stop loss.
- `take_profit`: objetivo de toma de ganancias.
- `confidence`: nivel de confianza de la propuesta.
- `rationale`: justificación de la señal.

La revisión final se refleja mediante `approved_by_reviewer`. Ante errores, el flujo contempla un respaldo seguro a `NO_TRADE`.

## 4. Notificaciones y Operaciones Aceptadas (`src/notifiers/alerts.py`)

**Registro manual de operaciones (`registrar_operacion_aceptada`):**

- Guarda en `accepted_trades` las alertas aprobadas que el usuario decide tomar manualmente.
- Registra información como `alert_id`, `timeframe`, `side`, `entry_price`, `stop_loss`, `take_profit`, `notes` y `symbol`.
- Mantiene separado el registro de alertas generadas del registro de operaciones que el usuario acepta.

**Gestión de alertas:**

- Centraliza la gestión de señales validadas por el agente revisor.
- Permite extender el envío de notificaciones hacia canales externos cuando se requiera.

## 5. Dashboard y Monitor Visual (`src/dashboard.py`)

El dashboard utiliza **Streamlit** y **Plotly** para consultar la información almacenada y visualizar el comportamiento del mercado.

**Gráfico de velas:**

- Muestra velas japonesas de BTC/USDT en intervalo `5m`.
- Incorpora marcadores verdes para señales `BUY` y rojos para señales `SELL`.
- Al pasar el cursor sobre los marcadores, permite consultar información como `ID`, confianza, `SL` y `TP`.

**Panel de indicadores:**

- Incluye un gráfico inferior para el **RSI (14)**.
- Muestra los niveles de referencia `35` y `65`.

**Controles y tablas:**

- Slider para seleccionar la cantidad de velas visibles.
- Filtro de alertas aprobadas.
- Botón de actualización manual mediante `st.cache_data.clear()`.
- Formulario para aceptar alertas y registrarlas en `accepted_trades`.
- Tablas históricas de `trade_alerts` y `accepted_trades`.

**Resolución de importaciones:**

- El dashboard inserta la raíz del proyecto (`RAIZ_PROYECTO`) en `sys.path` antes de importar módulos `src.*`.
- Esto evita errores `ModuleNotFoundError` al ejecutar `streamlit run src/dashboard.py`.

---

# ⚙️ Guía de Instalación y Puesta en Marcha

## 1. Clonar el repositorio

```bash
git clone git@github.com:USUARIO/btc-alertas-5m.git
cd btc-alertas-5m
```

Sustituye `USUARIO` por el nombre correspondiente a la cuenta de GitHub donde se encuentre el repositorio.

## 2. Crear el entorno virtual

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Actualizar `pip` e instalar las dependencias:

```bash
pip install --upgrade pip
pip install httpx pandas numpy pydantic "psycopg[binary]" streamlit plotly
```

## 3. Configurar las variables de entorno

Crear el archivo `.env` a partir de la plantilla:

```bash
cp .env.example .env
```

Completar en `.env` los datos necesarios para la conexión a PostgreSQL (`mercado_btc`).

**Importante:** no subir el archivo `.env`, credenciales, el entorno `.venv/` ni los registros de `logs/` al repositorio. Verificar que estén incluidos en `.gitignore`.

## 4. Levantar PostgreSQL con Docker Compose

```bash
docker-compose up -d db
```

Este comando inicia el servicio de base de datos definido en `docker-compose.yml`.

---

# 🧪 Guía de Ejecución y Pruebas

## 1. Ejecutar un ciclo único en intervalo `5m`

Permite ejecutar una sola vez el proceso de sincronización, cálculo y evaluación:

```bash
PYTHONPATH=. python3 -c '
from src.main import ejecutar_ciclo_btc

ejecutar_ciclo_btc(intervalo="5m", dias_retencion_trades=30)
'
```

## 2. Ejecutar el bucle continuo (`correr_bucle`)

**Ejecución en primer plano:**

```bash
PYTHONPATH=. python3 -c '
from src.main import correr_bucle

correr_bucle(intervalo="5m", dias_retencion_trades=30)
'
```

**Ejecución en segundo plano con registro en WSL2:**

```bash
mkdir -p logs
nohup env PYTHONPATH=. python3 -c '
from src.main import correr_bucle

correr_bucle(intervalo="5m", dias_retencion_trades=30)
' > logs/btc_5m.log 2>&1 &
```

La salida del proceso se guarda en `logs/btc_5m.log`.

## 3. Levantar el dashboard visual

```bash
PYTHONPATH=. streamlit run src/dashboard.py
```

Abrir en el navegador:

```text
http://localhost:8501
```

Si es la primera ejecución de Streamlit, aparecerá una solicitud de correo (`Email:`). Se puede presionar `Enter` si se desea omitirla.

---

# ✅ Flujos de Validación Recomendados

## 1. Verificar la conexión con PostgreSQL

- Confirmar que el contenedor `db` esté activo.
- Si es necesario, iniciarlo con `docker-compose up -d db`.
- Comprobar que `cargar_config_db()` y `obtener_conexion()` puedan conectarse a `mercado_btc`.

## 2. Validar la ingesta y evaluación de mercado

Ejecutar:

```bash
PYTHONPATH=. python3 -c '
from src.main import ejecutar_ciclo_btc

ejecutar_ciclo_btc(intervalo="5m", dias_retencion_trades=30)
'
```

Después, comprobar que se actualicen las tablas:

- `candles`: velas sincronizadas.
- `trade_alerts`: alertas generadas por el pipeline.

## 3. Validar la visualización

- Abrir `http://localhost:8501`.
- Comprobar que se muestren las velas de `5m`.
- Revisar los marcadores `BUY` y `SELL`.
- Verificar el panel del RSI (14).
- Probar el botón **Actualizar ahora**.

## 4. Validar el registro de operaciones aceptadas

- Seleccionar una alerta aprobada desde el dashboard.
- Añadir notas si corresponde.
- Pulsar **Aceptar operación**.
- Comprobar que la operación quede registrada en `accepted_trades` de PostgreSQL.

---

# 🔄 Cómo Contribuir

1. Crear una rama a partir de `main`:

   ```bash
   git checkout -b feat/mejora-dashboard-5m
   ```

2. Realizar los cambios manteniendo el código limpio y organizado.
3. No incluir `.env`, credenciales, `.venv/` ni archivos de `logs/`.
4. Validar la ejecución del pipeline y del dashboard en `http://localhost:8501`.
5. Subir los cambios a la rama y abrir un **Pull Request** hacia `main`, describiendo las modificaciones y los pasos para probarlas.

---

# 📌 Consideraciones del Proyecto

- El mercado monitoreado es **BTC/USDT**.
- El intervalo principal de análisis es **5 minutos (`5m`)**.
- El intervalo `1m` se utiliza como información complementaria de microestructura.
- PostgreSQL almacena las velas, las alertas y las operaciones aceptadas.
- Las señales pasan por una evaluación multi-agente antes de considerarse aprobadas.
- La aceptación de una operación es una acción manual del usuario desde el dashboard.
- El sistema es una herramienta de análisis y monitoreo; no ejecuta ni garantiza operaciones rentables.

---

# 👨‍💻 Licencia y Créditos

- **Autor:** Erick Moreno.
- **Proyecto:** `btc-alertas-5m`.
- **Lenguaje:** Python.
- **Base de datos:** PostgreSQL.
- **Dashboard:** Streamlit.
- **Visualización:** Plotly.
- **Validación de datos:** Pydantic.
- **Procesamiento:** pandas y numpy.
- **Comunicación HTTP:** httpx.
- **Fuente de datos de mercado:** Binance (BTC/USDT).

La licencia del proyecto debe definirse según las condiciones bajo las que se publique o distribuya el repositorio.
