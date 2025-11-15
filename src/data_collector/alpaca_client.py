"""
Alpaca API Client Wrapper
Handles data fetching with retry logic and rate limiting
"""

from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from datetime import datetime, timedelta
from typing import List, Optional
import logging
import time
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

from src.config import settings

logger = logging.getLogger(__name__)


class AlpacaDataClient:
    """Wrapper for Alpaca Historical Data API with retry logic"""

    # Map our interval strings to Alpaca TimeFrame objects
    TIMEFRAME_MAP = {
        "1Min": TimeFrame.Minute,
        "5Min": TimeFrame(5, "Min"),
        "15Min": TimeFrame(15, "Min"),
        "30Min": TimeFrame(30, "Min"),
        "1Hour": TimeFrame.Hour,
        "1Day": TimeFrame.Day,
    }

    def __init__(self):
        """Initialize Alpaca client"""
        if not settings.alpaca_api_key or not settings.alpaca_secret_key:
            raise ValueError("Alpaca API credentials not configured")

        self.client = StockHistoricalDataClient(
            api_key=settings.alpaca_api_key,
            secret_key=settings.alpaca_secret_key
        )

        logger.info(
            f"Initialized Alpaca client (Paper: {settings.alpaca_paper})"
        )

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
        reraise=True
    )
    def fetch_bars(
        self,
        symbol: str,
        interval: str,
        start: datetime,
        end: Optional[datetime] = None,
        limit: Optional[int] = None
    ):
        """
        Fetch historical bars for a symbol

        Args:
            symbol: Stock symbol (e.g., 'AAPL')
            interval: Timeframe (1Min, 5Min, 1Hour, 1Day)
            start: Start datetime
            end: End datetime (default: now)
            limit: Max number of bars to return

        Returns:
            BarSet object from Alpaca
        """
        if interval not in self.TIMEFRAME_MAP:
            raise ValueError(
                f"Invalid interval: {interval}. "
                f"Valid options: {list(self.TIMEFRAME_MAP.keys())}"
            )

        if end is None:
            end = datetime.utcnow()

        logger.info(
            f"Fetching {interval} bars for {symbol} "
            f"from {start} to {end}"
        )

        try:
            request = StockBarsRequest(
                symbol_or_symbols=symbol,
                timeframe=self.TIMEFRAME_MAP[interval],
                start=start,
                end=end,
                limit=limit
            )

            bars = self.client.get_stock_bars(request)

            # Extract bars for the symbol
            if symbol in bars:
                bar_list = bars[symbol]
                logger.info(
                    f"Fetched {len(bar_list)} bars for {symbol}"
                )
                return bar_list
            else:
                logger.warning(f"No data returned for {symbol}")
                return []

        except Exception as e:
            logger.error(
                f"Error fetching bars for {symbol}: {e}",
                exc_info=True
            )
            raise

    def fetch_latest_bar(self, symbol: str, interval: str = "1Min"):
        """
        Fetch the most recent bar for a symbol

        Args:
            symbol: Stock symbol
            interval: Timeframe

        Returns:
            Single Bar object or None
        """
        end = datetime.utcnow()
        start = end - timedelta(days=1)  # Look back 1 day

        bars = self.fetch_bars(
            symbol=symbol,
            interval=interval,
            start=start,
            end=end,
            limit=1
        )

        return bars[-1] if bars else None

    def fetch_bars_batch(
        self,
        symbols: List[str],
        interval: str,
        start: datetime,
        end: Optional[datetime] = None,
        batch_delay: float = 0.5
    ) -> dict:
        """
        Fetch bars for multiple symbols with rate limiting

        Args:
            symbols: List of stock symbols
            interval: Timeframe
            start: Start datetime
            end: End datetime
            batch_delay: Delay between requests (seconds)

        Returns:
            Dictionary mapping symbol -> list of bars
        """
        results = {}

        for i, symbol in enumerate(symbols):
            try:
                bars = self.fetch_bars(
                    symbol=symbol,
                    interval=interval,
                    start=start,
                    end=end
                )
                results[symbol] = bars

                # Rate limiting - pause between requests
                if i < len(symbols) - 1:
                    time.sleep(batch_delay)

            except Exception as e:
                logger.error(
                    f"Failed to fetch bars for {symbol}: {e}"
                )
                results[symbol] = []

        return results

    def fetch_bars_paginated(
        self,
        symbol: str,
        interval: str,
        start: datetime,
        end: datetime,
        page_size_days: int = 30
    ):
        """
        Fetch bars in paginated chunks for large date ranges

        Args:
            symbol: Stock symbol
            interval: Timeframe
            start: Start datetime
            end: End datetime
            page_size_days: Days per request

        Yields:
            Lists of bars
        """
        current_start = start
        page_size = timedelta(days=page_size_days)

        while current_start < end:
            current_end = min(current_start + page_size, end)

            logger.info(
                f"Fetching page: {symbol} from {current_start} to {current_end}"
            )

            bars = self.fetch_bars(
                symbol=symbol,
                interval=interval,
                start=current_start,
                end=current_end
            )

            if bars:
                yield bars

            current_start = current_end

            # Small delay between pages
            time.sleep(0.2)

    def is_market_open(self) -> bool:
        """
        Check if market is currently open
        (This is a simple implementation - Alpaca has a clock API for this)
        """
        # TODO: Use Alpaca's clock API for accurate market hours
        now = datetime.utcnow()
        # US market hours: 9:30 AM - 4:00 PM ET (14:30 - 21:00 UTC)
        market_open_utc = 14  # 9:30 AM ET in UTC (approximate)
        market_close_utc = 21  # 4:00 PM ET in UTC (approximate)

        # Check if weekday and within market hours
        is_weekday = now.weekday() < 5
        is_market_hours = market_open_utc <= now.hour < market_close_utc

        return is_weekday and is_market_hours
