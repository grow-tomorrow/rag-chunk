"""Evaluation endpoints."""

from fastapi import APIRouter, HTTPException

from src.models.eval import EvalRequest, EvalReport
from src.settings import HOSTED_MODE
from src.services.eval_service import EvalService

router = APIRouter()


@router.post("/run", response_model=EvalReport)
async def run_evaluation(request: EvalRequest):
    """
    Run evaluation on a preset dataset.

    Requires a dataset file at data/eval/{preset}.json
    """
    try:
        report = EvalService.run_evaluation(preset=request.preset, top_k=request.top_k)
        return report
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        detail = "Evaluation failed." if HOSTED_MODE else f"Evaluation failed: {str(e)}"
        raise HTTPException(status_code=500, detail=detail)
