"""
Installation knowledge base service for retrieving installation guides.
Uses Qdrant for semantic search of installation instructions.
"""
from typing import List, Optional, Dict, Any

from src.core.models import InstallResponse
from src.retrieval.qdrant_store import qdrant_store
from src.retrieval.embed import embedding_service


class InstallKBService:
    """Service for installation knowledge base operations."""

    def __init__(self):
        """Initialize install KB service."""
        self.collection_name = "install_kb"

    def get_install_instructions(
        self,
        part_id: str,
        appliance_type: Optional[str] = None,
        brand: Optional[str] = None
    ) -> InstallResponse:
        """
        Get installation instructions for a part.

        Args:
            part_id: The part ID to get instructions for
            appliance_type: Optional filter by appliance type
            brand: Optional filter by brand

        Returns:
            InstallResponse with installation details
        """
        try:
            # Build search query
            search_query = f"install {part_id}"
            if appliance_type:
                search_query += f" {appliance_type}"
            if brand:
                search_query += f" {brand}"

            # Generate query embedding
            query_embedding = embedding_service.embed_text(search_query)

            # Build filters
            filters = {"partId": part_id}
            if appliance_type:
                filters["applianceType"] = appliance_type.lower()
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
                # Fallback: search without filters
                results = qdrant_store.search(
                    collection_name=self.collection_name,
                    query_vector=query_embedding,
                    limit=3
                )

            if not results:
                # Return default response if no results
                return InstallResponse(
                    steps=["No installation instructions available for this part."],
                    tools=["Refer to manufacturer documentation"],
                    timeEstimate="Varies",
                    safety=["Always turn off power before starting"]
                )

            # Aggregate results from top matches
            return self._aggregate_install_info(results)

        except Exception as e:
            print(f"Error getting install instructions: {e}")
            # Return error response
            return InstallResponse(
                steps=[f"Error retrieving installation instructions: {str(e)}"],
                tools=["Contact support"],
                timeEstimate="Unknown",
                safety=["Consult a professional"]
            )

    def search_install_guides(
        self,
        query: str,
        appliance_type: Optional[str] = None,
        brand: Optional[str] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search installation guides by text query.

        Args:
            query: Search query text
            appliance_type: Optional filter by appliance type
            brand: Optional filter by brand
            limit: Maximum number of results

        Returns:
            List of matching installation guides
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
            print(f"Error searching install guides: {e}")
            return []

    def _aggregate_install_info(self, results: List[Dict[str, Any]]) -> InstallResponse:
        """
        Aggregate installation information from multiple search results.

        Args:
            results: List of search results from Qdrant

        Returns:
            Aggregated InstallResponse
        """
        if not results:
            return InstallResponse(
                steps=["No installation instructions found."],
                tools=[],
                timeEstimate="Unknown",
                safety=[]
            )

        # Take the best match (highest score)
        best_match = results[0]
        payload = best_match.get("payload", {})

        # Extract installation steps from text
        install_text = payload.get("text", "")
        steps = self._extract_steps_from_text(install_text)

        # Get tools, time estimate, and safety info
        tools = payload.get("tools", [])
        time_estimate = payload.get("timeEstimate", "30-60 minutes")
        safety = payload.get("safety", ["Turn off power before starting"])

        # Enhance with info from other results if available
        for result in results[1:]:
            result_payload = result.get("payload", {})
            additional_tools = result_payload.get("tools", [])
            additional_safety = result_payload.get("safety", [])

            # Add unique tools and safety items
            for tool in additional_tools:
                if tool not in tools:
                    tools.append(tool)

            for safety_item in additional_safety:
                if safety_item not in safety:
                    safety.append(safety_item)

        return InstallResponse(
            steps=steps,
            tools=tools,
            timeEstimate=time_estimate,
            safety=safety
        )

    def _extract_steps_from_text(self, text: str) -> List[str]:
        """
        Extract installation steps from instructional text.

        Args:
            text: Installation instruction text

        Returns:
            List of installation steps
        """
        if not text:
            return ["Installation instructions not available."]

        # Simple step extraction - split by sentences and clean up
        sentences = text.split('. ')
        steps = []

        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and len(sentence) > 10:  # Filter out very short fragments
                # Ensure sentence ends with period
                if not sentence.endswith('.'):
                    sentence += '.'
                steps.append(sentence)

        # If no proper steps found, return the original text as one step
        if not steps:
            steps = [text]

        return steps


# Global service instance
install_kb_service = InstallKBService()