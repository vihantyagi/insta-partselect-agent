"""
Compatibility API endpoints.
HTTP adapters for compatibility operations - thin layer with no business logic.
"""
from fastapi import APIRouter, HTTPException

from src.core.models import CompatibilityRequest, CompatibilityResponse
from src.services.compatibility import compatibility_service

router = APIRouter()


@router.post("/compatibility", response_model=CompatibilityResponse)
async def check_compatibility(request: CompatibilityRequest):
    """Check if a part is compatible with an appliance model."""
    try:
        response = compatibility_service.check_compatibility(
            part_id=request.partId,
            model_number=request.modelNumber
        )
        return response

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error checking compatibility: {str(e)}"
        )