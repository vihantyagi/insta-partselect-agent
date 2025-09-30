"""
Troubleshoot service for diagnostic and repair guidance.
Uses Qdrant for semantic search of troubleshooting information.
"""
from typing import List, Optional, Dict, Any

from src.core.models import TroubleshootResponse
from src.retrieval.qdrant_store import qdrant_store
from src.retrieval.embed import embedding_service


class TroubleshootService:
    """Service for troubleshooting operations."""

    def __init__(self):
        """Initialize troubleshoot service."""
        self.collection_name = "troubleshoot_kb"

    def get_troubleshoot_guidance(
        self,
        appliance_type: str,
        symptom: str,
        brand: Optional[str] = None,
        model_number: Optional[str] = None
    ) -> TroubleshootResponse:
        """
        Get troubleshooting guidance for an appliance issue.

        Args:
            appliance_type: Type of appliance (refrigerator/dishwasher)
            symptom: Description of the problem
            brand: Optional brand filter
            model_number: Optional model number

        Returns:
            TroubleshootResponse with diagnostic information
        """
        try:
            # Build search query
            search_query = f"{appliance_type} {symptom}"
            if brand:
                search_query += f" {brand}"
            if model_number:
                search_query += f" {model_number}"

            # Generate query embedding
            query_embedding = embedding_service.embed_text(search_query)

            # Build filters
            filters = {"applianceType": appliance_type.lower()}
            if brand:
                filters["brand"] = brand

            # Search in Qdrant
            results = qdrant_store.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=3,
                filters=filters
            )

            if not results:
                # Fallback: search without brand filter
                results = qdrant_store.search(
                    collection_name=self.collection_name,
                    query_vector=query_embedding,
                    limit=3,
                    filters={"applianceType": appliance_type.lower()}
                )

            if not results:
                # Return default response if no results
                return TroubleshootResponse(
                    likelyCauses=["Unable to determine cause with available information"],
                    checks=["Consult appliance manual", "Contact customer service"],
                    suggestedParts=[]
                )

            # Aggregate results from top matches
            return self._aggregate_troubleshoot_info(results)

        except Exception as e:
            print(f"Error getting troubleshoot guidance: {e}")
            # Return error response
            return TroubleshootResponse(
                likelyCauses=[f"Error retrieving troubleshoot information: {str(e)}"],
                checks=["Contact technical support"],
                suggestedParts=[]
            )

    def search_troubleshoot_guides(
        self,
        query: str,
        appliance_type: Optional[str] = None,
        brand: Optional[str] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search troubleshooting guides by text query.

        Args:
            query: Search query text
            appliance_type: Optional filter by appliance type
            brand: Optional filter by brand
            limit: Maximum number of results

        Returns:
            List of matching troubleshooting guides
        """
        try:
            # Generate query embedding
            query_embedding = embedding_service.embed_text(query)

            # Build filters
            filters = {}
            if appliance_type:
                filters["applianceType"] = appliance_type.lower()
            if brand:
                filters["brand"] = brand

            # Search in Qdrant
            results = qdrant_store.search(
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=limit,
                filters=filters if filters else None
            )

            return results

        except Exception as e:
            print(f"Error searching troubleshoot guides: {e}")
            return []

    def _aggregate_troubleshoot_info(self, results: List[Dict[str, Any]]) -> TroubleshootResponse:
        """
        Aggregate troubleshooting information from multiple search results.

        Args:
            results: List of search results from Qdrant

        Returns:
            Aggregated TroubleshootResponse
        """
        if not results:
            return TroubleshootResponse(
                likelyCauses=["No troubleshooting information found"],
                checks=[],
                suggestedParts=[]
            )

        # Start with the best match (highest score)
        best_match = results[0]
        payload = best_match.get("payload", {})

        # Get base information from best match
        likely_causes = list(payload.get("likelyCauses", []))
        checks = list(payload.get("checks", []))
        suggested_parts = list(payload.get("suggestedParts", []))

        # Enhance with information from other results
        for result in results[1:]:
            result_payload = result.get("payload", {})

            # Add unique causes
            for cause in result_payload.get("likelyCauses", []):
                if cause not in likely_causes:
                    likely_causes.append(cause)

            # Add unique checks
            for check in result_payload.get("checks", []):
                if check not in checks:
                    checks.append(check)

            # Add unique suggested parts
            for part in result_payload.get("suggestedParts", []):
                if part not in suggested_parts:
                    suggested_parts.append(part)

        # Limit the number of items to keep responses manageable
        likely_causes = likely_causes[:5]
        checks = checks[:6]
        suggested_parts = suggested_parts[:4]

        return TroubleshootResponse(
            likelyCauses=likely_causes,
            checks=checks,
            suggestedParts=suggested_parts
        )

    def get_symptom_matches(self, symptom: str, appliance_type: str) -> List[str]:
        """
        Get similar symptoms for a given symptom and appliance type.

        Args:
            symptom: The symptom to match
            appliance_type: Type of appliance

        Returns:
            List of similar symptoms
        """
        try:
            # Search for similar symptoms
            results = self.search_troubleshoot_guides(
                query=symptom,
                appliance_type=appliance_type,
                limit=5
            )

            # Extract unique symptoms
            symptoms = []
            for result in results:
                payload = result.get("payload", {})
                result_symptom = payload.get("symptom", "")
                if result_symptom and result_symptom not in symptoms:
                    symptoms.append(result_symptom)

            return symptoms[:3]  # Return top 3 similar symptoms

        except Exception as e:
            print(f"Error getting symptom matches: {e}")
            return []


# Global service instance
troubleshoot_service = TroubleshootService()