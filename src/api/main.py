"""
FastAPI Gateway - Main Entry Point
Autonomous AI Trading System
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import make_asgi_app
import logging
from datetime import datetime

# Import routes
from src.api.routes import data as data_routes
from src.database import test_connection

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Autonomous Trading System API",
    description="ML/RL-based autonomous trading system with risk management",
    version="0.2.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Prometheus metrics endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# Include routers
app.include_router(data_routes.router)

# Global state for kill switch
class SystemState:
    def __init__(self):
        self.kill_switch_active = False
        self.trading_enabled = True
        self.started_at = datetime.utcnow()
        self.last_error = None

system_state = SystemState()


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Autonomous Trading System API",
        "version": "0.1.0",
        "status": "operational",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint
    Returns system status and health information
    """
    try:
        uptime = (datetime.utcnow() - system_state.started_at).total_seconds()

        # Check database connectivity
        db_status = "ok" if test_connection() else "error"

        # TODO: Add checks for:
        # - Redis connectivity
        # - Broker API connectivity
        # - Model availability

        overall_status = "healthy" if db_status == "ok" else "degraded"

        return {
            "status": overall_status,
            "timestamp": datetime.utcnow().isoformat(),
            "uptime_seconds": uptime,
            "kill_switch_active": system_state.kill_switch_active,
            "trading_enabled": system_state.trading_enabled,
            "components": {
                "api": "ok",
                "database": db_status,
                "redis": "ok",  # TODO: actual check
                "broker": "ok",  # TODO: actual check
            }
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(status_code=500, detail="Health check failed")


@app.get("/admin/status")
async def get_system_status():
    """Get detailed system status"""
    return {
        "kill_switch_active": system_state.kill_switch_active,
        "trading_enabled": system_state.trading_enabled,
        "started_at": system_state.started_at.isoformat(),
        "last_error": system_state.last_error,
        "uptime_seconds": (datetime.utcnow() - system_state.started_at).total_seconds()
    }


@app.post("/admin/kill-switch")
async def toggle_kill_switch(activate: bool = True):
    """
    Emergency kill switch
    Stops all trading activity immediately
    """
    system_state.kill_switch_active = activate
    system_state.trading_enabled = not activate

    logger.warning(f"Kill switch {'ACTIVATED' if activate else 'DEACTIVATED'}")

    return {
        "status": "success",
        "kill_switch_active": system_state.kill_switch_active,
        "trading_enabled": system_state.trading_enabled,
        "message": f"Kill switch {'activated' if activate else 'deactivated'} successfully"
    }


@app.post("/admin/pause")
async def pause_trading():
    """Pause trading without full kill switch"""
    system_state.trading_enabled = False
    logger.info("Trading paused")
    return {"status": "success", "trading_enabled": False}


@app.post("/admin/resume")
async def resume_trading():
    """Resume trading (if kill switch is not active)"""
    if system_state.kill_switch_active:
        raise HTTPException(
            status_code=400,
            detail="Cannot resume - kill switch is active"
        )

    system_state.trading_enabled = True
    logger.info("Trading resumed")
    return {"status": "success", "trading_enabled": True}


# TODO: Add these endpoints in subsequent phases:
# - /predict - ML model predictions
# - /orders - Order management
# - /positions - Current positions
# - /features/{symbol} - Feature data
# - /strategy/signal - Strategy signals
# - /backtest - Backtesting

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    system_state.last_error = str(exc)

    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "timestamp": datetime.utcnow().isoformat()
        }
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
