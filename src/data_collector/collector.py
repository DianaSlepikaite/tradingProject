"""
Market Data Collector Service
Fetches historical and real-time market data
"""

from datetime import datetime, timedelta
from typing import List, Optional
import logging

from src.data_collector.alpaca_client import AlpacaDataClient
from src.data_collector.repository import CandleRepository
from src.data_collector.models import Candle
from src.database import get_db
from src.config import settings

logger = logging.getLogger(__name__)


class MarketDataCollector:
    """Main service for collecting and storing market data"""

    def __init__(self):
        self.alpaca_client = AlpacaDataClient()
        logger.info("Market Data Collector initialized")

    def collect_historical(
        self,
        symbol: str,
        interval: str = "1Day",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        db_session=None
    ) -> int:
        """
        Collect historical data for a symbol

        Args:
            symbol: Stock symbol
            interval: Timeframe (1Min, 5Min, 1Hour, 1Day)
            start_date: Start date (default: 1 year ago)
            end_date: End date (default: now)
            db_session: Database session (optional)

        Returns:
            Number of candles stored
        """
        if start_date is None:
            start_date = datetime.utcnow() - timedelta(days=365)

        if end_date is None:
            end_date = datetime.utcnow()

        logger.info(
            f"Collecting historical data for {symbol} ({interval}) "
            f"from {start_date} to {end_date}"
        )

        # Get database session
        if db_session is None:
            db_gen = get_db()
            db_session = next(db_gen)

        repo = CandleRepository(db_session)

        total_stored = 0

        try:
            # Fetch data in paginated chunks
            for bars in self.alpaca_client.fetch_bars_paginated(
                symbol=symbol,
                interval=interval,
                start=start_date,
                end=end_date,
                page_size_days=30
            ):
                # Convert Alpaca bars to Candle models
                candles = [
                    Candle.from_alpaca_bar(symbol, interval, bar)
                    for bar in bars
                ]

                # Store in database (bulk upsert)
                count = repo.bulk_upsert(candles)
                total_stored += count

                logger.info(
                    f"Stored {count} candles for {symbol} "
                    f"(total: {total_stored})"
                )

            logger.info(
                f"Completed historical collection for {symbol}: "
                f"{total_stored} candles stored"
            )

            return total_stored

        except Exception as e:
            logger.error(
                f"Error collecting historical data for {symbol}: {e}",
                exc_info=True
            )
            raise

    def backfill_missing_data(
        self,
        symbol: str,
        interval: str = "1Day",
        lookback_days: int = 365,
        db_session=None
    ) -> int:
        """
        Backfill missing data for a symbol

        Checks for gaps in existing data and fills them

        Args:
            symbol: Stock symbol
            interval: Timeframe
            lookback_days: How far back to check
            db_session: Database session (optional)

        Returns:
            Number of candles backfilled
        """
        if db_session is None:
            db_gen = get_db()
            db_session = next(db_gen)

        repo = CandleRepository(db_session)

        # Get the last candle time in database
        last_time = repo.get_last_candle_time(symbol, interval)

        if last_time is None:
            # No data exists, fetch everything
            logger.info(
                f"No existing data for {symbol}, fetching full history"
            )
            return self.collect_historical(
                symbol=symbol,
                interval=interval,
                start_date=datetime.utcnow() - timedelta(days=lookback_days),
                db_session=db_session
            )

        # Check if we're up to date
        now = datetime.utcnow()
        time_diff = now - last_time

        # Determine expected gap based on interval
        expected_gap_minutes = {
            "1Min": 1,
            "5Min": 5,
            "15Min": 15,
            "30Min": 30,
            "1Hour": 60,
            "1Day": 1440
        }

        gap_threshold = timedelta(
            minutes=expected_gap_minutes.get(interval, 1440) * 2
        )

        if time_diff < gap_threshold:
            logger.info(
                f"Data for {symbol} is up to date (last: {last_time})"
            )
            return 0

        # Backfill from last known time to now
        logger.info(
            f"Backfilling {symbol} from {last_time} to {now}"
        )

        return self.collect_historical(
            symbol=symbol,
            interval=interval,
            start_date=last_time,
            end_date=now,
            db_session=db_session
        )

    def collect_batch(
        self,
        symbols: List[str],
        interval: str = "1Day",
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None
    ) -> dict:
        """
        Collect historical data for multiple symbols

        Args:
            symbols: List of stock symbols
            interval: Timeframe
            start_date: Start date
            end_date: End date

        Returns:
            Dictionary mapping symbol -> count of candles stored
        """
        results = {}

        for symbol in symbols:
            try:
                count = self.collect_historical(
                    symbol=symbol,
                    interval=interval,
                    start_date=start_date,
                    end_date=end_date
                )
                results[symbol] = count
            except Exception as e:
                logger.error(
                    f"Failed to collect data for {symbol}: {e}"
                )
                results[symbol] = 0

        return results

    def update_latest(self, symbol: str, interval: str = "1Min") -> int:
        """
        Update with the latest available data

        Useful for real-time/near-real-time updates

        Args:
            symbol: Stock symbol
            interval: Timeframe

        Returns:
            Number of new candles added
        """
        db_gen = get_db()
        db_session = next(db_gen)
        repo = CandleRepository(db_session)

        # Get the last candle time
        last_time = repo.get_last_candle_time(symbol, interval)

        if last_time is None:
            # No data yet, fetch recent data
            start_date = datetime.utcnow() - timedelta(days=7)
        else:
            # Fetch from last known time
            start_date = last_time

        return self.collect_historical(
            symbol=symbol,
            interval=interval,
            start_date=start_date,
            end_date=datetime.utcnow(),
            db_session=db_session
        )

    def get_statistics(
        self, symbol: str, interval: str = "1Day"
    ) -> dict:
        """
        Get statistics about stored data

        Args:
            symbol: Stock symbol
            interval: Timeframe

        Returns:
            Dictionary with statistics
        """
        db_gen = get_db()
        db_session = next(db_gen)
        repo = CandleRepository(db_session)

        count = repo.count(symbol, interval)
        last_time = repo.get_last_candle_time(symbol, interval)

        return {
            "symbol": symbol,
            "interval": interval,
            "total_candles": count,
            "last_update": last_time.isoformat() if last_time else None,
            "data_exists": count > 0
        }
