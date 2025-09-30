"""
Install API endpoints.
HTTP adapters for installation guide operations.
"""
from fastapi import APIRouter, HTTPException

from src.core.models import InstallRequest, InstallResponse
from src.services.install_kb import install_kb_service

router = APIRouter()


@router.post("/install", response_model=InstallResponse)
async def get_install_instructions(request: InstallRequest):
    """Get installation instructions for a part."""
    try:
        response = install_kb_service.get_install_instructions(
            part_id=request.partId,
            appliance_type=request.applianceType,
            brand=request.brand
        )
        return response

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving installation instructions: {str(e)}"
        )