#!/usr/bin/env python3
"""
Seed Qdrant database with knowledge base data.
Loads install_kb.json and troubleshoot.json, creates embeddings, and stores in Qdrant.
"""
import json
import sys
from pathlib import Path
from typing import List, Dict, Any

# Add src to path for imports
sys.path.append(str(Path(__file__).parent.parent))

from src.retrieval.qdrant_store import qdrant_store
from src.retrieval.embed import embedding_service


def load_json_data(file_path: Path) -> List[Dict[str, Any]]:
    """Load JSON data from file."""
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Warning: File not found: {file_path}")
        return []
    except Exception as e:
        print(f"Error loading {file_path}: {e}")
        return []


def prepare_install_points(install_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Prepare install KB data for Qdrant insertion."""
    points = []

    for idx, item in enumerate(install_data):
        # Create searchable text by combining relevant fields
        searchable_text = " ".join([
            item.get("text", ""),
            item.get("section", ""),
            " ".join(item.get("tools", [])),
            " ".join(item.get("safety", [])),
            " ".join(item.get("youtubeLinks", [])),
            " ".join(item.get("blogLinks", []))
        ])

        # Generate embedding
        try:
            embedding = embedding_service.embed_text(searchable_text)
        except Exception as e:
            print(f"Error generating embedding for install item {idx}: {e}")
            continue

        # Create point with integer ID
        point = {
            "id": idx + 1,  # Use integer ID starting from 1
            "vector": embedding,
            "payload": {
                "partId": item.get("partId", ""),
                "brand": item.get("brand", ""),
                "applianceType": item.get("applianceType", ""),
                "modelNumbers": item.get("modelNumbers", []),
                "text": item.get("text", ""),
                "section": item.get("section", ""),
                "tools": item.get("tools", []),
                "timeEstimate": item.get("timeEstimate", ""),
                "safety": item.get("safety", []),
                "url": item.get("url", ""),
                "youtubeLinks": item.get("youtubeLinks", []),
                "blogLinks": item.get("blogLinks", []),
                "type": "install"
            }
        }
        points.append(point)

    return points


def prepare_troubleshoot_points(troubleshoot_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Prepare troubleshoot data for Qdrant insertion."""
    points = []

    for idx, item in enumerate(troubleshoot_data):
        # Create searchable text by combining relevant fields
        searchable_text = " ".join([
            item.get("symptom", ""),
            item.get("text", ""),
            " ".join(item.get("likelyCauses", [])),
            " ".join(item.get("checks", [])),
            " ".join(item.get("youtubeLinks", [])),
            " ".join(item.get("blogLinks", []))
        ])

        # Generate embedding
        try:
            embedding = embedding_service.embed_text(searchable_text)
        except Exception as e:
            print(f"Error generating embedding for troubleshoot item {idx}: {e}")
            continue

        # Create point with integer ID
        point = {
            "id": idx + 100,  # Use integer ID starting from 100 to avoid conflicts
            "vector": embedding,
            "payload": {
                "applianceType": item.get("applianceType", ""),
                "brand": item.get("brand", ""),
                "symptom": item.get("symptom", ""),
                "text": item.get("text", ""),
                "likelyCauses": item.get("likelyCauses", []),
                "checks": item.get("checks", []),
                "suggestedParts": item.get("suggestedParts", []),
                "url": item.get("url", ""),
                "youtubeLinks": item.get("youtubeLinks", []),
                "blogLinks": item.get("blogLinks", []),
                "type": "troubleshoot"
            }
        }
        points.append(point)

    return points


def seed_collection(collection_name: str, points: List[Dict[str, Any]]) -> bool:
    """Seed a collection with points."""
    print(f"\n=== Seeding {collection_name} ===")

    # Create collection
    success = qdrant_store.create_collection(collection_name)
    if not success:
        print(f"Failed to create collection: {collection_name}")
        return False

    # Insert points
    if points:
        success = qdrant_store.upsert_points(collection_name, points)
        if success:
            print(f"Successfully seeded {len(points)} points to {collection_name}")
        else:
            print(f"Failed to upsert points to {collection_name}")
        return success
    else:
        print(f"No points to insert for {collection_name}")
        return True


def test_search(collection_name: str, test_query: str) -> None:
    """Test search functionality with realistic filters (matching production behavior)."""
    print(f"\n=== Testing search in {collection_name} ===")
    print(f"Query: {test_query}")

    try:
        # Generate query embedding
        query_embedding = embedding_service.embed_text(test_query)

        # Test with realistic filters (like production code would use)
        if collection_name == "install_kb":
            filters = {"applianceType": "dishwasher"}
            print(f"Testing with filter: {filters}")
        else:
            filters = {"applianceType": "refrigerator"}
            print(f"Testing with filter: {filters}")

        # Search with filters (matching production behavior)
        results = qdrant_store.search(
            collection_name=collection_name,
            query_vector=query_embedding,
            filters=filters,
            limit=2
        )

        print(f"Found {len(results)} results with filters:")
        for i, result in enumerate(results):
            print(f"  {i+1}. Score: {result['score']:.3f}")
            payload = result['payload']
            if payload.get('type') == 'install':
                print(f"     Part: {payload.get('partId', 'N/A')}")
                print(f"     Appliance: {payload.get('applianceType', 'N/A')}")
                print(f"     Text: {payload.get('text', 'N/A')[:100]}...")
            else:
                print(f"     Symptom: {payload.get('symptom', 'N/A')}")
                print(f"     Appliance: {payload.get('applianceType', 'N/A')}")
                print(f"     Text: {payload.get('text', 'N/A')[:100]}...")

        # Also test without filters for comparison
        print(f"\n--- Comparison: Search without filters ---")
        unfiltered_results = qdrant_store.search(
            collection_name=collection_name,
            query_vector=query_embedding,
            limit=2
        )

        print(f"Found {len(unfiltered_results)} unfiltered results:")
        for i, result in enumerate(unfiltered_results):
            payload = result['payload']
            appliance_type = payload.get('applianceType', 'N/A')
            print(f"  {i+1}. Score: {result['score']:.3f} - Appliance: {appliance_type}")

    except Exception as e:
        print(f"Error testing search: {e}")


def main():
    """Main seeding function."""
    print("Starting Qdrant seeding process...")

    # Get data directory path
    data_dir = Path(__file__).parent.parent / "data"

    # Load data files
    install_data = load_json_data(data_dir / "install_kb.json")
    troubleshoot_data = load_json_data(data_dir / "troubleshoot.json")

    print(f"Loaded {len(install_data)} install records")
    print(f"Loaded {len(troubleshoot_data)} troubleshoot records")

    # Prepare points
    install_points = prepare_install_points(install_data)
    troubleshoot_points = prepare_troubleshoot_points(troubleshoot_data)

    print(f"Prepared {len(install_points)} install points")
    print(f"Prepared {len(troubleshoot_points)} troubleshoot points")

    # Seed collections
    install_success = seed_collection("install_kb", install_points)
    troubleshoot_success = seed_collection("troubleshoot_kb", troubleshoot_points)

    # Test searches
    if install_success and install_points:
        test_search("install_kb", "water inlet valve installation")

    if troubleshoot_success and troubleshoot_points:
        test_search("troubleshoot_kb", "ice maker not working")

    # Summary
    print(f"\n=== Summary ===")
    print(f"Install KB: {'✓' if install_success else '✗'}")
    print(f"Troubleshoot KB: {'✓' if troubleshoot_success else '✗'}")

    if install_success and troubleshoot_success:
        print("Seeding completed successfully!")
        return 0
    else:
        print("Seeding failed!")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)