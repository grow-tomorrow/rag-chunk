"""Health check endpoint."""

from fastapi import APIRouter

from src.settings import ALLOWED_SOURCE_TYPES, HOSTED_MODE

router = APIRouter()


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "deployment_mode": "hosted" if HOSTED_MODE else "local",
        "allowed_source_types": ALLOWED_SOURCE_TYPES,
    }

