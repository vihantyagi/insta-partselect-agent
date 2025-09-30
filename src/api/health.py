"""
Health check endpoint for monitoring and Docker health checks.
"""
from fastapi import APIRouter

router = APIRouter()


@router.get("/healthz")
async def health_check():
    """
    Health check endpoint.
    Returns 200 status to indicate the service is running.
    """
    return {"status": "ok"}