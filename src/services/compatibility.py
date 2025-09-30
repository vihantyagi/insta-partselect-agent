"""
Compatibility service for checking part fitment with appliance models.
Handles business logic for compatibility checks and alternatives.
"""
import json
from typing import List, Optional, Tuple
from pathlib import Path

from src.core.models import Fitment, CompatibilityResponse
from src.services.catalog import catalog_service
import logging

logger = logging.getLogger(__name__)


class CompatibilityService:
    """Service for part compatibility operations."""

    def __init__(self):
        """Initialize compatibility service and load fitment data."""
        self._fitments: List[Fitment] = []
        self._load_fitment_data()

    def _load_fitment_data(self) -> None:
        """Load fitment data from JSON file."""
        data_path = Path(__file__).parent.parent.parent / "data" / "fitment.json"

        try:
            with open(data_path, 'r') as f:
                fitment_data = json.load(f)

            # Validate and convert to Fitment models
            self._fitments = [Fitment(**fitment) for fitment in fitment_data]

        except FileNotFoundError:
            print(f"Warning: Fitment data file not found at {data_path}")
            self._fitments = []
        except Exception as e:
            print(f"Error loading fitment data: {e}")
            self._fitments = []

    def check_compatibility(self, part_id: str, model_number: str) -> CompatibilityResponse:
        """
        Check if a part fits a specific appliance model.

        Args:
            part_id: The part ID to check
            model_number: The appliance model number

        Returns:
            CompatibilityResponse with fitment info and alternatives
        """
        # Check direct compatibility
        fits = self._check_direct_fit(part_id, model_number)

        if fits:
            return CompatibilityResponse(
                fits=True,
                rationale=f"Model {model_number} is listed in the fitment table for {part_id}.",
                alternatives=[]
            )
        else:
            # Find alternatives if no direct fit
            alternatives = self._find_alternatives(part_id, model_number)

            return CompatibilityResponse(
                fits=False,
                rationale=f"Part {part_id} is not compatible with model {model_number}.",
                alternatives=alternatives
            )

    def _check_direct_fit(self, part_id: str, model_number: str) -> bool:
        """Check if part directly fits the model."""
        for fitment in self._fitments:
            if (fitment.partId == part_id and
                fitment.modelNumber == model_number and
                fitment.fits):
                return True
        return False

    def _find_alternatives(self, part_id: str, model_number: str) -> List[str]:
        """
        Find alternative parts that fit the model.

        Logic: Find other parts that fit this model number.
        """
        alternatives = []

        # Get the original part to understand what we're looking for
        original_part = catalog_service.get_part_by_id(part_id)
        if not original_part:
            return alternatives

        # Find parts that fit this model and have same appliance type
        for fitment in self._fitments:
            if (fitment.modelNumber == model_number and
                fitment.fits and
                fitment.partId != part_id):

                # Check if it's the same appliance type
                alt_part = catalog_service.get_part_by_id(fitment.partId)
                if (alt_part and
                    alt_part.applianceType == original_part.applianceType):
                    alternatives.append(fitment.partId)

        # Remove duplicates and limit to 3 alternatives
        return list(set(alternatives))[:3]

    def get_compatible_models(self, part_id: str) -> List[str]:
        """Get all model numbers compatible with a part."""
        compatible_models = []

        for fitment in self._fitments:
            if fitment.partId == part_id and fitment.fits:
                compatible_models.append(fitment.modelNumber)

        return compatible_models


# Global service instance
compatibility_service = CompatibilityService()