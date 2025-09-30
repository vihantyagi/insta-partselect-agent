"""
Qdrant vector store service for semantic search operations.
Handles CRUD operations with Qdrant vector database.
"""
from typing import List, Dict, Any, Optional
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
    SearchRequest
)

from src.core.settings import settings


class QdrantStore:
    """Service for Qdrant vector database operations."""

    def __init__(self):
        """Initialize Qdrant client."""
        self.client = None
        self.embedding_dim = 384  # all-MiniLM-L6-v2 dimension
        self._connect()

    def _connect(self) -> None:
        """Connect to Qdrant database."""
        try:
            self.client = QdrantClient(url=settings.qdrant_url)
            print(f"Connected to Qdrant at {settings.qdrant_url}")
        except Exception as e:
            print(f"Error connecting to Qdrant: {e}")
            self.client = None

    def create_collection(self, collection_name: str) -> bool:
        """
        Create a new collection in Qdrant.

        Args:
            collection_name: Name of the collection

        Returns:
            True if successful, False otherwise
        """
        if not self.client:
            return False

        try:
            # Check if collection already exists
            collections = self.client.get_collections()
            existing_names = [col.name for col in collections.collections]

            if collection_name in existing_names:
                print(f"Collection {collection_name} already exists")
                return True

            # Create collection with HNSW index
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=self.embedding_dim,
                    distance=Distance.COSINE
                )
            )
            print(f"Created collection: {collection_name}")
            return True

        except Exception as e:
            print(f"Error creating collection {collection_name}: {e}")
            return False

    def upsert_points(
        self,
        collection_name: str,
        points: List[Dict[str, Any]]
    ) -> bool:
        """
        Insert or update points in a collection.

        Args:
            collection_name: Name of the collection
            points: List of point data with id, vector, and payload

        Returns:
            True if successful, False otherwise
        """
        if not self.client:
            return False

        try:
            # Convert to PointStruct objects
            point_structs = []
            for point in points:
                point_struct = PointStruct(
                    id=point["id"],
                    vector=point["vector"],
                    payload=point.get("payload", {})
                )
                point_structs.append(point_struct)

            # Upsert points
            self.client.upsert(
                collection_name=collection_name,
                points=point_structs
            )
            print(f"Upserted {len(points)} points to {collection_name}")
            return True

        except Exception as e:
            print(f"Error upserting points to {collection_name}: {e}")
            return False

    def search(
        self,
        collection_name: str,
        query_vector: List[float],
        limit: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for similar vectors in a collection.

        Args:
            collection_name: Name of the collection
            query_vector: Query vector for similarity search
            limit: Maximum number of results
            filters: Optional filters for the search

        Returns:
            List of search results with scores and payloads
        """
        if not self.client:
            return []

        try:
            # Build filter conditions if provided
            search_filter = None
            if filters:
                conditions = []
                for key, value in filters.items():
                    condition = FieldCondition(
                        key=key,
                        match=MatchValue(value=value)
                    )
                    conditions.append(condition)

                if conditions:
                    search_filter = Filter(must=conditions)

            # Perform search
            search_result = self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                query_filter=search_filter,
                limit=limit,
                with_payload=True,
                with_vectors=False
            )

            # Format results
            results = []
            for scored_point in search_result:
                result = {
                    "id": scored_point.id,
                    "score": scored_point.score,
                    "payload": scored_point.payload or {}
                }
                results.append(result)

            return results

        except Exception as e:
            print(f"Error searching in {collection_name}: {e}")
            return []

    def delete_collection(self, collection_name: str) -> bool:
        """
        Delete a collection.

        Args:
            collection_name: Name of the collection to delete

        Returns:
            True if successful, False otherwise
        """
        if not self.client:
            return False

        try:
            self.client.delete_collection(collection_name)
            print(f"Deleted collection: {collection_name}")
            return True

        except Exception as e:
            print(f"Error deleting collection {collection_name}: {e}")
            return False

    def get_collection_info(self, collection_name: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a collection.

        Args:
            collection_name: Name of the collection

        Returns:
            Collection info or None if error
        """
        if not self.client:
            return None

        try:
            info = self.client.get_collection(collection_name)
            return {
                "name": collection_name,
                "vectors_count": info.vectors_count,
                "status": info.status
            }

        except Exception as e:
            print(f"Error getting collection info for {collection_name}: {e}")
            return None


# Global Qdrant store instance
qdrant_store = QdrantStore()