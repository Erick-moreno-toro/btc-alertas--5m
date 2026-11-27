-- 1. Velas históricas y recientes de BTC (marcos 1m, 5m y 10m)
CREATE TABLE IF NOT EXISTS candles (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL DEFAULT 'BTC',
    timeframe VARCHAR(10) NOT NULL,
    open_time TIMESTAMPTZ NOT NULL,
    open NUMERIC(18, 6) NOT NULL,
    high NUMERIC(18, 6) NOT NULL,
    low NUMERIC(18, 6) NOT NULL,
    close NUMERIC(18, 6) NOT NULL,
    volume NUMERIC(24, 8) NOT NULL DEFAULT 0,
    rsi NUMERIC(8, 4),
    atr NUMERIC(18, 6),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_candles_tf_time UNIQUE (timeframe, open_time)
);

CREATE INDEX IF NOT EXISTS idx_candles_tf_time_desc
    ON candles (timeframe, open_time DESC);

-- 2. Alertas emitidas por el flujo multi-agente
CREATE TABLE IF NOT EXISTS trade_alerts (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL DEFAULT 'BTC',
    timeframe VARCHAR(10) NOT NULL,
    signal_time TIMESTAMPTZ NOT NULL,
    action VARCHAR(12) NOT NULL CHECK (action IN ('BUY', 'SELL', 'NO_TRADE')),
    entry_ref NUMERIC(18, 6),
    stop_loss NUMERIC(18, 6),
    take_profit NUMERIC(18, 6),
    confidence NUMERIC(5, 2),
    approved_by_reviewer BOOLEAN NOT NULL DEFAULT FALSE,
    rationale TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_trade_alerts_signal_time
    ON trade_alerts (signal_time DESC);

-- 3. Operaciones aceptadas por ti (purgables por antigüedad)
CREATE TABLE IF NOT EXISTS accepted_trades (
    id BIGSERIAL PRIMARY KEY,
    alert_id BIGINT REFERENCES trade_alerts(id) ON DELETE SET NULL,
    symbol VARCHAR(20) NOT NULL DEFAULT 'BTC',
    timeframe VARCHAR(10) NOT NULL,
    side VARCHAR(10) NOT NULL CHECK (side IN ('BUY', 'SELL')),
    entry_price NUMERIC(18, 6) NOT NULL,
    stop_loss NUMERIC(18, 6),
    take_profit NUMERIC(18, 6),
    accepted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    notes TEXT
);

CREATE INDEX IF NOT EXISTS idx_accepted_trades_accepted_at
    ON accepted_trades (accepted_at ASC);