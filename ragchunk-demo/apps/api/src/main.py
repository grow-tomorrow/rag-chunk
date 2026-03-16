"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.routes import eval, health, ingest, records, search
from src.settings import CORS_ORIGINS

app = FastAPI(
    title="Ragchunk Demo API",
    description="API for ragchunk demo application",
    version="0.1.0",
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router, tags=["health"])
app.include_router(ingest.router, prefix="/ingest", tags=["ingest"])
app.include_router(search.router, prefix="/search", tags=["search"])
app.include_router(records.router, prefix="/records", tags=["records"])
app.include_router(eval.router, prefix="/eval", tags=["eval"])

@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Ragchunk Demo API", "version": "0.1.0"}

