"""
Troubleshoot API endpoints.
HTTP adapters for troubleshooting operations.
"""
from fastapi import APIRouter, HTTPException

from src.core.models import TroubleshootRequest, TroubleshootResponse
from src.services.troubleshoot import troubleshoot_service

router = APIRouter()


@router.post("/troubleshoot", response_model=TroubleshootResponse)
async def get_troubleshoot_guidance(request: TroubleshootRequest):
    """Get troubleshooting guidance for an appliance issue."""
    try:
        response = troubleshoot_service.get_troubleshoot_guidance(
            appliance_type=request.applianceType,
            symptom=request.symptom,
            brand=request.brand,
            model_number=request.modelNumber
        )
        return response

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Error retrieving troubleshoot guidance: {str(e)}"
        )