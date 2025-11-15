"""
Data Collection API Routes
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import logging

from src.data_collector.collector import MarketDataCollector
from src.data_collector.repository import CandleRepository
from src.database import get_db
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/data", tags=["data"])


class CollectHistoricalRequest(BaseModel):
    """Request model for collecting historical data"""
    symbol: str
    interval: str = "1Day"
    start_date: Optional[str] = None  # ISO format
    end_date: Optional[str] = None


class CollectBatchRequest(BaseModel):
    """Request model for batch collection"""
    symbols: List[str]
    interval: str = "1Day"
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class BackfillRequest(BaseModel):
    """Request model for backfill"""
    symbol: str
    interval: str = "1Day"
    lookback_days: int = 365


@router.post("/collect/historical")
async def collect_historical(
    request: CollectHistoricalRequest,
    background_tasks: BackgroundTasks
):
    """
    Collect historical market data for a symbol
    Runs in background to avoid timeout
    """
    try:
        collector = MarketDataCollector()

        # Parse dates
        start_date = (
            datetime.fromisoformat(request.start_date)
            if request.start_date else None
        )
        end_date = (
            datetime.fromisoformat(request.end_date)
            if request.end_date else None
        )

        # Run collection in background
        background_tasks.add_task(
            collector.collect_historical,
            symbol=request.symbol,
            interval=request.interval,
            start_date=start_date,
            end_date=end_date
        )

        return {
            "status": "started",
            "message": f"Historical data collection started for {request.symbol}",
            "symbol": request.symbol,
            "interval": request.interval
        }

    except Exception as e:
        logger.error(f"Error starting historical collection: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/collect/batch")
async def collect_batch(
    request: CollectBatchRequest,
    background_tasks: BackgroundTasks
):
    """
    Collect historical data for multiple symbols
    Runs in background
    """
    try:
        collector = MarketDataCollector()

        start_date = (
            datetime.fromisoformat(request.start_date)
            if request.start_date else None
        )
        end_date = (
            datetime.fromisoformat(request.end_date)
            if request.end_date else None
        )

        background_tasks.add_task(
            collector.collect_batch,
            symbols=request.symbols,
            interval=request.interval,
            start_date=start_date,
            end_date=end_date
        )

        return {
            "status": "started",
            "message": f"Batch collection started for {len(request.symbols)} symbols",
            "symbols": request.symbols,
            "interval": request.interval
        }

    except Exception as e:
        logger.error(f"Error starting batch collection: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/backfill")
async def backfill(
    request: BackfillRequest,
    background_tasks: BackgroundTasks
):
    """
    Backfill missing data for a symbol
    """
    try:
        collector = MarketDataCollector()

        background_tasks.add_task(
            collector.backfill_missing_data,
            symbol=request.symbol,
            interval=request.interval,
            lookback_days=request.lookback_days
        )

        return {
            "status": "started",
            "message": f"Backfill started for {request.symbol}",
            "symbol": request.symbol,
            "interval": request.interval,
            "lookback_days": request.lookback_days
        }

    except Exception as e:
        logger.error(f"Error starting backfill: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats/{symbol}")
async def get_statistics(symbol: str, interval: str = "1Day"):
    """Get statistics about stored data for a symbol"""
    try:
        collector = MarketDataCollector()
        stats = collector.get_statistics(symbol, interval)
        return stats

    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/candles/{symbol}")
async def get_candles(
    symbol: str,
    interval: str = "1Day",
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get latest candles for a symbol"""
    try:
        repo = CandleRepository(db)
        candles = repo.get_latest(symbol, interval, limit)

        return {
            "symbol": symbol,
            "interval": interval,
            "count": len(candles),
            "candles": [candle.to_dict() for candle in candles]
        }

    except Exception as e:
        logger.error(f"Error fetching candles: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/candles/{symbol}/range")
async def get_candles_range(
    symbol: str,
    interval: str,
    start_time: str,
    end_time: str,
    db: Session = Depends(get_db)
):
    """Get candles within a time range"""
    try:
        repo = CandleRepository(db)

        start_dt = datetime.fromisoformat(start_time)
        end_dt = datetime.fromisoformat(end_time)

        candles = repo.get_range(symbol, interval, start_dt, end_dt)

        return {
            "symbol": symbol,
            "interval": interval,
            "start_time": start_time,
            "end_time": end_time,
            "count": len(candles),
            "candles": [candle.to_dict() for candle in candles]
        }

    except Exception as e:
        logger.error(f"Error fetching candles range: {e}")
        raise HTTPException(status_code=500, detail=str(e))
