"""
SQLAlchemy Models for Market Data
"""

from sqlalchemy import Column, String, Numeric, Integer, DateTime, Index
from sqlalchemy.sql import func
from datetime import datetime
from decimal import Decimal
from src.database import Base


class Candle(Base):
    """OHLCV Candle Data Model"""

    __tablename__ = "candles"
    __table_args__ = (
        {"schema": "market_data"},
        Index("idx_candles_symbol_time", "symbol", "time"),
        Index("idx_candles_interval", "interval"),
    )

    # Composite primary key
    time = Column(DateTime(timezone=True), primary_key=True, nullable=False)
    symbol = Column(String(20), primary_key=True, nullable=False)
    interval = Column(String(10), primary_key=True, nullable=False)

    # OHLCV data
    open = Column(Numeric(20, 8), nullable=False)
    high = Column(Numeric(20, 8), nullable=False)
    low = Column(Numeric(20, 8), nullable=False)
    close = Column(Numeric(20, 8), nullable=False)
    volume = Column(Numeric(20, 8), nullable=False)

    # Additional data
    vwap = Column(Numeric(20, 8), nullable=True)
    trade_count = Column(Integer, nullable=True)

    def __repr__(self):
        return f"<Candle(symbol={self.symbol}, time={self.time}, interval={self.interval}, close={self.close})>"

    def to_dict(self):
        """Convert to dictionary"""
        return {
            "time": self.time.isoformat() if self.time else None,
            "symbol": self.symbol,
            "interval": self.interval,
            "open": float(self.open) if self.open else None,
            "high": float(self.high) if self.high else None,
            "low": float(self.low) if self.low else None,
            "close": float(self.close) if self.close else None,
            "volume": float(self.volume) if self.volume else None,
            "vwap": float(self.vwap) if self.vwap else None,
            "trade_count": self.trade_count,
        }

    @classmethod
    def from_alpaca_bar(cls, symbol: str, interval: str, bar):
        """
        Create Candle from Alpaca Bar object

        Args:
            symbol: Stock symbol
            interval: Timeframe (1Min, 5Min, 1Hour, 1Day, etc.)
            bar: Alpaca Bar object
        """
        return cls(
            time=bar.timestamp,
            symbol=symbol,
            interval=interval,
            open=Decimal(str(bar.open)),
            high=Decimal(str(bar.high)),
            low=Decimal(str(bar.low)),
            close=Decimal(str(bar.close)),
            volume=Decimal(str(bar.volume)),
            vwap=Decimal(str(bar.vwap)) if hasattr(bar, "vwap") and bar.vwap else None,
            trade_count=bar.trade_count if hasattr(bar, "trade_count") else None,
        )
