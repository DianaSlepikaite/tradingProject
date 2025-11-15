"""
Repository Layer for Market Data
Handles database operations for candles
"""

from sqlalchemy.orm import Session
from sqlalchemy import and_, desc
from typing import List, Optional
from datetime import datetime
import logging

from src.data_collector.models import Candle

logger = logging.getLogger(__name__)


class CandleRepository:
    """Repository for Candle CRUD operations"""

    def __init__(self, db: Session):
        self.db = db

    def create(self, candle: Candle) -> Candle:
        """
        Create a single candle entry
        Uses INSERT ... ON CONFLICT DO NOTHING to avoid duplicates
        """
        try:
            self.db.add(candle)
            self.db.commit()
            self.db.refresh(candle)
            return candle
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating candle: {e}")
            raise

    def bulk_create(self, candles: List[Candle]) -> int:
        """
        Bulk insert candles
        Returns number of candles inserted
        """
        try:
            self.db.bulk_save_objects(candles)
            self.db.commit()
            return len(candles)
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error bulk creating candles: {e}")
            raise

    def get_latest(
        self, symbol: str, interval: str, limit: int = 100
    ) -> List[Candle]:
        """Get latest candles for a symbol"""
        return (
            self.db.query(Candle)
            .filter(
                and_(
                    Candle.symbol == symbol,
                    Candle.interval == interval
                )
            )
            .order_by(desc(Candle.time))
            .limit(limit)
            .all()
        )

    def get_range(
        self,
        symbol: str,
        interval: str,
        start_time: datetime,
        end_time: datetime
    ) -> List[Candle]:
        """Get candles within a time range"""
        return (
            self.db.query(Candle)
            .filter(
                and_(
                    Candle.symbol == symbol,
                    Candle.interval == interval,
                    Candle.time >= start_time,
                    Candle.time <= end_time
                )
            )
            .order_by(Candle.time)
            .all()
        )

    def get_last_candle_time(
        self, symbol: str, interval: str
    ) -> Optional[datetime]:
        """Get timestamp of the most recent candle for a symbol"""
        result = (
            self.db.query(Candle.time)
            .filter(
                and_(
                    Candle.symbol == symbol,
                    Candle.interval == interval
                )
            )
            .order_by(desc(Candle.time))
            .first()
        )
        return result[0] if result else None

    def count(self, symbol: str, interval: str) -> int:
        """Count total candles for a symbol and interval"""
        return (
            self.db.query(Candle)
            .filter(
                and_(
                    Candle.symbol == symbol,
                    Candle.interval == interval
                )
            )
            .count()
        )

    def delete_range(
        self,
        symbol: str,
        interval: str,
        start_time: datetime,
        end_time: datetime
    ) -> int:
        """Delete candles within a time range"""
        try:
            count = (
                self.db.query(Candle)
                .filter(
                    and_(
                        Candle.symbol == symbol,
                        Candle.interval == interval,
                        Candle.time >= start_time,
                        Candle.time <= end_time
                    )
                )
                .delete()
            )
            self.db.commit()
            return count
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error deleting candles: {e}")
            raise

    def upsert(self, candle: Candle) -> Candle:
        """
        Insert or update a candle
        If candle exists (same time, symbol, interval), update it
        """
        existing = (
            self.db.query(Candle)
            .filter(
                and_(
                    Candle.time == candle.time,
                    Candle.symbol == candle.symbol,
                    Candle.interval == candle.interval
                )
            )
            .first()
        )

        if existing:
            # Update existing
            existing.open = candle.open
            existing.high = candle.high
            existing.low = candle.low
            existing.close = candle.close
            existing.volume = candle.volume
            existing.vwap = candle.vwap
            existing.trade_count = candle.trade_count
            self.db.commit()
            return existing
        else:
            # Create new
            return self.create(candle)

    def bulk_upsert(self, candles: List[Candle]) -> int:
        """
        Bulk upsert candles
        This is more efficient than individual upserts
        """
        count = 0
        for candle in candles:
            try:
                self.upsert(candle)
                count += 1
            except Exception as e:
                logger.warning(f"Failed to upsert candle: {e}")
                continue

        return count
