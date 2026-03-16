"""Search endpoints."""

from typing import List, Optional

from fastapi import APIRouter, HTTPException

from src.models.search import SearchRequest, SearchResponse, TextSearchRequest
from src.services.index_service import IndexService
from src.services.search_service import SearchService

router = APIRouter()


@router.post("/text", response_model=SearchResponse)
async def search_text(request: TextSearchRequest):
    """
    Search for similar records using text query (embeds query server-side).

    Uses the same embedding provider/config as the ingest job.
    """
    # Determine collection name
    collection_name = request.collection
    if not collection_name:
        collections = IndexService.get_collections()
        if not collections:
            raise HTTPException(status_code=404, detail="No collections available. Index records first.")
        collection_name = collections[0]

    # Perform text search
    results, explain = SearchService.search(
        collection_name=collection_name,
        query=request.query,
        top_k=request.top_k,
        filters=request.filters,
    )

    return SearchResponse(results=results, total=len(results), explain=explain)


@router.post("/", response_model=SearchResponse)
async def search(
    request: SearchRequest,
    collection_name: Optional[str] = None,
    query_vector: Optional[List[float]] = None,
):
    """
    Search for similar records using pre-computed query vector.

    For text queries, use POST /search/text instead.
    """
    if not query_vector and not request.query:
        raise HTTPException(status_code=400, detail="Either query or query_vector must be provided")

    # For text queries, redirect to text endpoint
    if request.query and not query_vector:
        # Use text search endpoint logic
        if not collection_name:
            collections = IndexService.get_collections()
            if not collections:
                raise HTTPException(status_code=404, detail="No collections available. Index records first.")
            collection_name = collections[0]

        results, explain = SearchService.search(
            collection_name=collection_name,
            query=request.query,
            top_k=request.top_k,
            filters=request.filters,
        )
        return SearchResponse(results=results, total=len(results), explain=explain)

    if not query_vector:
        raise HTTPException(
            status_code=400,
            detail="Query vector required. Use POST /search/text for text queries.",
        )

    # Use first collection if not specified
    if not collection_name:
        collections = IndexService.get_collections()
        if not collections:
            raise HTTPException(status_code=404, detail="No collections available. Index records first.")
        collection_name = collections[0]

    # Perform search with vector
    results, explain = SearchService.search_with_vector(
        collection_name=collection_name,
        query_vector=query_vector,
        top_k=request.top_k,
        filters=request.filters,
    )

    return SearchResponse(results=results, total=len(results), explain=explain)


@router.post("/collections/{collection_name}/index")
async def index_collection(collection_name: str, job_id: Optional[str] = None):
    """Index records from a job into a collection."""
    if not job_id:
        # Extract job_id from collection_name if it's job_* format
        if collection_name.startswith("job_"):
            job_id = collection_name[4:]
        else:
            raise HTTPException(status_code=400, detail="job_id required if collection_name is not job_* format")

    indexed = IndexService.index_job_records(job_id, collection_name)
    return {"collection_name": collection_name, "indexed": indexed}


@router.get("/collections")
async def list_collections():
    """List available collections."""
    collections = IndexService.get_collections()
    return {"collections": collections}

