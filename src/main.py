"""
Main FastAPI application entry point.
Creates the app, mounts routers, configures CORS, and handles lifespan events.
"""
import logging
import logging.handlers
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.core.settings import settings
from src.api import health, catalog, compatibility, install, troubleshoot, cart, chat

# Setup simple file-based logging
logs_dir = Path("logs")
logs_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),  # Console output
        logging.handlers.RotatingFileHandler(
            logs_dir / "partselect-agent.log",
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
    ]
)

# Create error-only log file
error_handler = logging.handlers.RotatingFileHandler(
    logs_dir / "errors.log",
    maxBytes=5*1024*1024,   # 5MB
    backupCount=3
)
error_handler.setLevel(logging.ERROR)
error_handler.setFormatter(
    logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
)
logging.getLogger().addHandler(error_handler)

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        docs_url="/docs",
        redoc_url="/redoc"
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount routers
    app.include_router(health.router, tags=["health"])
    app.include_router(catalog.router, tags=["catalog"])
    app.include_router(compatibility.router, tags=["compatibility"])
    app.include_router(install.router, tags=["install"])
    app.include_router(troubleshoot.router, tags=["troubleshoot"])
    app.include_router(cart.router, tags=["cart"])
    app.include_router(chat.router, tags=["chat"])

    return app


# Create the app instance
app = create_app()