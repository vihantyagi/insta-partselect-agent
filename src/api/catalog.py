"""
Catalog API endpoints.
HTTP adapters for catalog operations - thin layer with no business logic.
"""
from typing import Optional
from fastapi import APIRouter, HTTPException, Query

from src.core.models import CatalogSearchResponse, PartResponse
from src.services.catalog import catalog_service

router = APIRouter()


@router.get("/catalog/search", response_model=CatalogSearchResponse)
async def search_parts(
    q: str = Query(..., description="Search query"),
    applianceType: Optional[str] = Query(None, description="Filter by appliance type"),
    brand: Optional[str] = Query(None, description="Filter by brand")
):
    """Search parts in the catalog."""
    parts = catalog_service.search_parts(
        query=q,
        appliance_type=applianceType,
        brand=brand
    )

    return CatalogSearchResponse(
        parts=parts,
        total=len(parts)
    )


@router.get("/catalog/{part_id}", response_model=PartResponse)
async def get_part(part_id: str):
    """Get a part by its ID."""
    part = catalog_service.get_part_by_id(part_id)

    if not part:
        raise HTTPException(status_code=404, detail="Part not found")

    return PartResponse(part=part)