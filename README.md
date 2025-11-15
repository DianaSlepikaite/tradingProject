# Autonomous AI Trading System

A fully functional autonomous trading system with ML/RL-based predictions, risk management, and automated execution.

## 🎯 Features

- **Market Data Collection**: Real-time and historical data from multiple sources
- **ML/RL Models**: Deep learning and reinforcement learning for trade decisions
- **Risk Management**: Strict position limits, drawdown controls, and kill-switch
- **News Sentiment**: FinBERT-based sentiment analysis
- **Automated Execution**: Paper and live trading via broker APIs
- **Orchestration**: n8n workflows for automation
- **Monitoring**: Prometheus + Grafana dashboards
- **Dashboard**: Real-time PnL, positions, and system health

## 🏗️ Architecture

```
┌─────────────┐
│   n8n       │ ← Orchestration & Automation
└──────┬──────┘
       │
┌──────▼──────────────────────────────────────┐
│          FastAPI Gateway                     │
└──────┬──────────────────────────────────────┘
       │
   ┌───┴────┬─────────┬──────────┬────────────┐
   │        │         │          │            │
┌──▼──┐ ┌──▼──┐  ┌───▼───┐  ┌──▼───┐   ┌────▼────┐
│Data │ │Feat │  │ML/RL  │  │Risk  │   │ Broker  │
│Coll │ │Store│  │Models │  │Mgr   │   │ Adapter │
└──┬──┘ └──┬──┘  └───┬───┘  └──┬───┘   └────┬────┘
   │       │         │         │            │
   └───────┴─────────┴─────────┴────────────┘
                     │
        ┌────────────┴────────────┐
        │                         │
   ┌────▼─────┐            ┌─────▼─────┐
   │TimescaleDB│            │   Redis   │
   │(Postgres) │            │  (Cache)  │
   └───────────┘            └───────────┘
```

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+
- Git

### Installation

1. Clone the repository:
```bash
git clone <repo-url>
cd tradingProject
```

2. Copy environment template:
```bash
cp .env.example .env
# Edit .env with your API keys
```

3. Start all services:
```bash
docker compose up -d
```

4. Verify services:
```bash
curl http://localhost:8000/health
```

## 📁 Project Structure

```
tradingProject/
├── src/
│   ├── api/                 # FastAPI gateway
│   ├── data_collector/      # Market data fetching
│   ├── feature_store/       # Technical indicators
│   ├── models/              # ML/RL models
│   ├── strategy/            # Trading strategy engine
│   ├── risk_manager/        # Risk controls
│   ├── broker_adapter/      # Broker API integration
│   └── orchestration/       # n8n workflows
├── tests/                   # Unit & integration tests
├── docs/                    # Documentation
├── config/                  # Configuration files
├── scripts/                 # Utility scripts
├── docker-compose.yml       # Service definitions
└── requirements.txt         # Python dependencies
```

## 🔧 Configuration

See `.env.example` for all available configuration options.

Key environment variables:
- `ALPACA_API_KEY`: Alpaca API key
- `ALPACA_SECRET_KEY`: Alpaca secret key
- `ALPACA_PAPER`: Set to `true` for paper trading
- `DB_HOST`, `DB_PORT`, `DB_NAME`: Database configuration
- `REDIS_HOST`, `REDIS_PORT`: Redis configuration

## 📊 Development Phases

- [x] Phase 1: Project initialization & environment setup
- [ ] Phase 2: Market data pipeline
- [ ] Phase 3: Feature store
- [ ] Phase 4: News & sentiment ingestion
- [ ] Phase 5: ML/RL model prototype
- [ ] Phase 6: Strategy engine
- [ ] Phase 7: Risk manager
- [ ] Phase 8: Broker adapter
- [ ] Phase 9: Full trade lifecycle
- [ ] Phase 10: Dashboard/UI
- [ ] Phase 11: Monitoring & reliability
- [ ] Phase 12: Transition to live trading

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src tests/

# Run specific test file
pytest tests/test_risk_manager.py
```

## 📈 Monitoring

Access monitoring dashboards:
- **Grafana**: http://localhost:3000
- **n8n**: http://localhost:5678
- **API Docs**: http://localhost:8000/docs

## ⚠️ Safety Features

- **Kill Switch**: Emergency stop via `/admin/kill-switch`
- **Position Limits**: Max size per symbol
- **Drawdown Protection**: Auto-pause on daily loss limit
- **Paper Trading**: Test strategies risk-free
- **Audit Logs**: Complete decision trail

## 📝 License

MIT

## 🤝 Contributing

See [CONTRIBUTING.md](docs/CONTRIBUTING.md) for guidelines.
