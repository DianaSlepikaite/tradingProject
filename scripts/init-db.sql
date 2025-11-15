-- Database initialization script for Autonomous Trading System
-- Creates TimescaleDB hypertables and necessary schemas

-- Enable TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Create schemas
CREATE SCHEMA IF NOT EXISTS market_data;
CREATE SCHEMA IF NOT EXISTS trading;
CREATE SCHEMA IF NOT EXISTS ml_models;
CREATE SCHEMA IF NOT EXISTS news;

-- =============================================
-- MARKET DATA TABLES
-- =============================================

-- Table for OHLCV candle data
CREATE TABLE IF NOT EXISTS market_data.candles (
    time TIMESTAMPTZ NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    interval VARCHAR(10) NOT NULL,  -- 1m, 5m, 15m, 1h, 1d, etc.
    open DECIMAL(20, 8) NOT NULL,
    high DECIMAL(20, 8) NOT NULL,
    low DECIMAL(20, 8) NOT NULL,
    close DECIMAL(20, 8) NOT NULL,
    volume DECIMAL(20, 8) NOT NULL,
    vwap DECIMAL(20, 8),
    trade_count INTEGER,
    PRIMARY KEY (time, symbol, interval)
);

-- Convert to hypertable for efficient time-series queries
SELECT create_hypertable('market_data.candles', 'time', if_not_exists => TRUE);

-- Create indexes for faster queries
CREATE INDEX IF NOT EXISTS idx_candles_symbol_time ON market_data.candles (symbol, time DESC);
CREATE INDEX IF NOT EXISTS idx_candles_interval ON market_data.candles (interval);

-- =============================================
-- TRADING TABLES
-- =============================================

-- Orders table
CREATE TABLE IF NOT EXISTS trading.orders (
    id SERIAL PRIMARY KEY,
    order_id VARCHAR(100) UNIQUE NOT NULL,  -- Broker's order ID
    symbol VARCHAR(20) NOT NULL,
    side VARCHAR(10) NOT NULL,  -- buy, sell
    type VARCHAR(20) NOT NULL,  -- market, limit, stop, stop_limit
    quantity DECIMAL(20, 8) NOT NULL,
    limit_price DECIMAL(20, 8),
    stop_price DECIMAL(20, 8),
    status VARCHAR(20) NOT NULL,  -- pending, filled, cancelled, rejected
    filled_qty DECIMAL(20, 8) DEFAULT 0,
    filled_avg_price DECIMAL(20, 8),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    filled_at TIMESTAMPTZ,
    metadata JSONB  -- Additional broker-specific data
);

CREATE INDEX IF NOT EXISTS idx_orders_symbol ON trading.orders (symbol);
CREATE INDEX IF NOT EXISTS idx_orders_status ON trading.orders (status);
CREATE INDEX IF NOT EXISTS idx_orders_created_at ON trading.orders (created_at DESC);

-- Positions table
CREATE TABLE IF NOT EXISTS trading.positions (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) UNIQUE NOT NULL,
    quantity DECIMAL(20, 8) NOT NULL,
    avg_entry_price DECIMAL(20, 8) NOT NULL,
    current_price DECIMAL(20, 8),
    market_value DECIMAL(20, 8),
    unrealized_pnl DECIMAL(20, 8),
    realized_pnl DECIMAL(20, 8) DEFAULT 0,
    opened_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Trades table (filled orders)
CREATE TABLE IF NOT EXISTS trading.trades (
    id SERIAL PRIMARY KEY,
    order_id VARCHAR(100) NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    side VARCHAR(10) NOT NULL,
    quantity DECIMAL(20, 8) NOT NULL,
    price DECIMAL(20, 8) NOT NULL,
    commission DECIMAL(20, 8) DEFAULT 0,
    executed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    FOREIGN KEY (order_id) REFERENCES trading.orders(order_id)
);

CREATE INDEX IF NOT EXISTS idx_trades_symbol ON trading.trades (symbol);
CREATE INDEX IF NOT EXISTS idx_trades_executed_at ON trading.trades (executed_at DESC);

-- Portfolio history
CREATE TABLE IF NOT EXISTS trading.portfolio_snapshots (
    time TIMESTAMPTZ NOT NULL,
    total_equity DECIMAL(20, 8) NOT NULL,
    cash DECIMAL(20, 8) NOT NULL,
    positions_value DECIMAL(20, 8) NOT NULL,
    daily_pnl DECIMAL(20, 8),
    total_pnl DECIMAL(20, 8),
    num_positions INTEGER,
    metadata JSONB,
    PRIMARY KEY (time)
);

SELECT create_hypertable('trading.portfolio_snapshots', 'time', if_not_exists => TRUE);

-- =============================================
-- ML MODELS TABLES
-- =============================================

-- Model metadata and checkpoints
CREATE TABLE IF NOT EXISTS ml_models.models (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    version VARCHAR(50) NOT NULL,
    model_type VARCHAR(50) NOT NULL,  -- rl, supervised, ensemble
    checkpoint_path VARCHAR(500),
    metrics JSONB,  -- accuracy, sharpe, etc.
    hyperparameters JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    is_active BOOLEAN DEFAULT FALSE,
    UNIQUE (name, version)
);

-- Model predictions log
CREATE TABLE IF NOT EXISTS ml_models.predictions (
    time TIMESTAMPTZ NOT NULL,
    model_id INTEGER NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    action VARCHAR(20) NOT NULL,  -- buy, sell, hold
    confidence DECIMAL(5, 4),
    features JSONB,
    metadata JSONB,
    PRIMARY KEY (time, model_id, symbol),
    FOREIGN KEY (model_id) REFERENCES ml_models.models(id)
);

SELECT create_hypertable('ml_models.predictions', 'time', if_not_exists => TRUE);

-- =============================================
-- NEWS & SENTIMENT TABLES
-- =============================================

-- News articles
CREATE TABLE IF NOT EXISTS news.articles (
    id SERIAL PRIMARY KEY,
    article_id VARCHAR(200) UNIQUE,
    title TEXT NOT NULL,
    content TEXT,
    source VARCHAR(100),
    author VARCHAR(200),
    url TEXT,
    published_at TIMESTAMPTZ NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    sentiment_score DECIMAL(5, 4),  -- -1 to 1
    sentiment_label VARCHAR(20),  -- negative, neutral, positive
    symbols VARCHAR(20)[],  -- Array of related symbols
    metadata JSONB
);

CREATE INDEX IF NOT EXISTS idx_articles_published_at ON news.articles (published_at DESC);
CREATE INDEX IF NOT EXISTS idx_articles_symbols ON news.articles USING GIN (symbols);
CREATE INDEX IF NOT EXISTS idx_articles_sentiment ON news.articles (sentiment_score);

-- =============================================
-- FEATURES TABLES
-- =============================================

-- Computed features for ML models
CREATE TABLE IF NOT EXISTS market_data.features (
    time TIMESTAMPTZ NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    interval VARCHAR(10) NOT NULL,
    features JSONB NOT NULL,  -- All computed indicators
    PRIMARY KEY (time, symbol, interval)
);

SELECT create_hypertable('market_data.features', 'time', if_not_exists => TRUE);

-- =============================================
-- SYSTEM TABLES
-- =============================================

-- System logs and audit trail
CREATE TABLE IF NOT EXISTS public.system_logs (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    level VARCHAR(20) NOT NULL,  -- DEBUG, INFO, WARNING, ERROR, CRITICAL
    component VARCHAR(100) NOT NULL,  -- api, data_collector, model, etc.
    message TEXT NOT NULL,
    metadata JSONB
);

CREATE INDEX IF NOT EXISTS idx_system_logs_timestamp ON public.system_logs (timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_system_logs_level ON public.system_logs (level);

-- Risk management events
CREATE TABLE IF NOT EXISTS trading.risk_events (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    event_type VARCHAR(50) NOT NULL,  -- position_limit, drawdown_limit, kill_switch
    symbol VARCHAR(20),
    severity VARCHAR(20) NOT NULL,  -- low, medium, high, critical
    description TEXT,
    action_taken VARCHAR(100),
    metadata JSONB
);

CREATE INDEX IF NOT EXISTS idx_risk_events_timestamp ON trading.risk_events (timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_risk_events_severity ON trading.risk_events (severity);

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA market_data TO trading;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA trading TO trading;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA ml_models TO trading;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA news TO trading;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO trading;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA trading TO trading;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA ml_models TO trading;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA news TO trading;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO trading;
