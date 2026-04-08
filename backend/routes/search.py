"""
Semantic search endpoint - converts text queries to embeddings and searches ChromaDB.
"""

from fastapi import APIRouter, Query, HTTPException, status
from pydantic import BaseModel

from ..config import DEFAULT_SEARCH_LIMIT, MAX_SEARCH_LIMIT
from ..database import db
from ..vectordb import vectordb
from ..embeddings import embedding_model


router = APIRouter(prefix="/api", tags=["search"])


class SearchResult(BaseModel):
    """A single search result."""

    id: str
    filepath: str
    width: int
    height: int
    score: float  # Similarity score (higher = more similar)


class SearchResponse(BaseModel):
    """Response model for search endpoint."""

    query: str
    count: int
    results: list[SearchResult]


@router.get("/search", response_model=SearchResponse)
async def search_photos(
    q: str = Query(
        ...,
        min_length=1,
        max_length=500,
        description="Natural language search query (e.g., 'sunset on the beach', 'red dress')",
    ),
    limit: int = Query(
        default=DEFAULT_SEARCH_LIMIT,
        ge=1,
        le=MAX_SEARCH_LIMIT,
        description="Maximum number of results to return",
    ),
) -> SearchResponse:
    """
    Search photos using natural language.

    Uses CLIP to convert your text query into an embedding, then finds
    the most visually similar photos in your gallery.

    Examples:
    - "drinking wine on the beach"
    - "red dress"
    - "mountains at sunset"
    - "family dinner"
    - "cute dog playing"
    """
    # Check if we have any photos
    if vectordb.count() == 0:
        return SearchResponse(query=q, count=0, results=[])

    # Convert text query to CLIP embedding
    try:
        query_embedding = embedding_model.encode_text(q)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to encode query: {str(e)}",
        )

    # Search ChromaDB for similar images
    try:
        results = vectordb.search(
            query_embedding=query_embedding,
            n_results=min(limit, vectordb.count()),  # Can't return more than we have
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}",
        )

    # Process results
    search_results: list[SearchResult] = []

    if results["ids"] and results["ids"][0]:
        ids = results["ids"][0]
        distances = results["distances"][0] if results["distances"] else []
        metadatas = results["metadatas"][0] if results["metadatas"] else []

        for i, photo_id in enumerate(ids):
            metadata = metadatas[i] if i < len(metadatas) else {}

            # ChromaDB returns distances for cosine (0 = identical, 2 = opposite)
            # Convert to similarity score (1 = identical, 0 = opposite)
            distance = distances[i] if i < len(distances) else 1.0
            similarity_score = 1.0 - (distance / 2.0)

            search_results.append(
                SearchResult(
                    id=photo_id,
                    filepath=f"/uploads/{metadata.get('filepath', '')}",
                    width=metadata.get("width", 0),
                    height=metadata.get("height", 0),
                    score=round(similarity_score, 4),
                )
            )

    return SearchResponse(query=q, count=len(search_results), results=search_results)


@router.get("/search/similar/{photo_id}", response_model=SearchResponse)
async def find_similar_photos(
    photo_id: str,
    limit: int = Query(
        default=DEFAULT_SEARCH_LIMIT,
        ge=1,
        le=MAX_SEARCH_LIMIT,
        description="Maximum number of results to return",
    ),
) -> SearchResponse:
    """
    Find photos similar to a given photo.

    Uses the image embedding of the specified photo to find
    visually similar photos in your gallery.
    """
    # Get the photo's embedding
    embedding_data = vectordb.get_embedding(photo_id)

    if not embedding_data or not embedding_data["embedding"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Photo not found or has no embedding",
        )

    # Search for similar images (excluding the query image itself)
    try:
        # Request one extra result since we'll exclude the query image
        results = vectordb.search(
            query_embedding=embedding_data["embedding"],
            n_results=min(limit + 1, vectordb.count()),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Search failed: {str(e)}",
        )

    # Process results, excluding the query photo
    search_results: list[SearchResult] = []

    if results["ids"] and results["ids"][0]:
        ids = results["ids"][0]
        distances = results["distances"][0] if results["distances"] else []
        metadatas = results["metadatas"][0] if results["metadatas"] else []

        for i, result_id in enumerate(ids):
            # Skip the query photo itself
            if result_id == photo_id:
                continue

            if len(search_results) >= limit:
                break

            metadata = metadatas[i] if i < len(metadatas) else {}
            distance = distances[i] if i < len(distances) else 1.0
            similarity_score = 1.0 - (distance / 2.0)

            search_results.append(
                SearchResult(
                    id=result_id,
                    filepath=f"/uploads/{metadata.get('filepath', '')}",
                    width=metadata.get("width", 0),
                    height=metadata.get("height", 0),
                    score=round(similarity_score, 4),
                )
            )

    return SearchResponse(
        query=f"similar to {photo_id}",
        count=len(search_results),
        results=search_results,
    )
