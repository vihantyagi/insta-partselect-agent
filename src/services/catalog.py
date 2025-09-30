"""
Catalog service for part search and retrieval operations.
Handles business logic for searching and getting part information.
"""
import json
from typing import List, Optional
from pathlib import Path

from src.core.models import Part
import logging

logger = logging.getLogger(__name__)


class CatalogService:
    """Service for catalog operations."""

    def __init__(self):
        """Initialize catalog service and load data."""
        self._parts: List[Part] = []
        self._load_data()

    def _load_data(self) -> None:
        """Load parts data from JSON file."""
        data_path = Path(__file__).parent.parent.parent / "data" / "parts.json"

        try:
            with open(data_path, 'r') as f:
                parts_data = json.load(f)

            # Validate and convert to Part models
            self._parts = [Part(**part_data) for part_data in parts_data]

        except FileNotFoundError:
            print(f"Warning: Parts data file not found at {data_path}")
            self._parts = []
        except Exception as e:
            print(f"Error loading parts data: {e}")
            self._parts = []

    def get_part_by_id(self, part_id: str) -> Optional[Part]:
        """Get a part by its ID."""
        for part in self._parts:
            if part.id == part_id:
                return part
        return None

    def search_parts(
        self,
        query: str,
        appliance_type: Optional[str] = None,
        brand: Optional[str] = None
    ) -> List[Part]:
        """
        Search parts by query with optional filters.

        Args:
            query: Search query to match against title and id
            appliance_type: Filter by appliance type
            brand: Filter by brand

        Returns:
            List of matching parts
        """
        results = []
        query_lower = query.lower()

        for part in self._parts:
            # Check if query matches title or id
            title_match = query_lower in part.title.lower()
            id_match = query_lower in part.id.lower()

            if not (title_match or id_match):
                continue

            # Apply filters
            if appliance_type and part.applianceType.lower() != appliance_type.lower():
                continue

            if brand and part.brand.lower() != brand.lower():
                continue

            results.append(part)

        return results

    def get_all_parts(self) -> List[Part]:
        """Get all parts in the catalog."""
        return self._parts.copy()


# Global service instance
catalog_service = CatalogService()