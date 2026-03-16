"""Evaluation service."""

import json
from datetime import datetime
from typing import Dict, List, Optional

from src.models.eval import EvalDataset, EvalReport, EvalResult
from src.settings import EVAL_DIR, EVAL_RESULTS_DIR
from src.services.search_service import SearchService


class EvalService:
    """Service for running evaluations."""

    @staticmethod
    def load_dataset(preset: str) -> EvalDataset:
        """
        Load evaluation dataset from file.

        Args:
            preset: Preset name (e.g., "fastapi_demo")

        Returns:
            EvalDataset object
        """
        dataset_file = EVAL_DIR / f"{preset}.json"
        if not dataset_file.exists():
            raise FileNotFoundError(f"Evaluation dataset not found: {dataset_file}")

        with open(dataset_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        return EvalDataset(**data)

    @staticmethod
    def _check_expectations(result, expect: Dict) -> tuple[bool, Optional[str]]:
        """
        Check if result matches expectations.

        Args:
            result: Search result
            expect: Expectations dict

        Returns:
            Tuple of (hit, miss_reason)
        """
        # Check artifact_type
        if "artifact_type_any" in expect:
            expected_types = expect["artifact_type_any"]
            result_type = result.artifact_type
            if not result_type or result_type not in expected_types:
                return False, f"wrong_type: expected one of {expected_types}, got {result_type}"

        # Check file
        if "file_contains_any" in expect:
            expected_files = expect["file_contains_any"]
            result_file = result.file_path or ""
            if not any(exp in result_file for exp in expected_files):
                return False, f"wrong_file: expected one of {expected_files}, got {result_file}"

        # Check signature
        if "signature_contains_any" in expect:
            expected_sigs = expect["signature_contains_any"]
            result_sig = result.signature or ""
            if not any(exp in result_sig for exp in expected_sigs):
                return False, f"wrong_signature: expected one of {expected_sigs}, got {result_sig}"

        return True, None

    @staticmethod
    def run_evaluation(preset: str, top_k: int = 5) -> EvalReport:
        """
        Run evaluation on a dataset.

        Args:
            preset: Preset name
            top_k: Top-K value for search

        Returns:
            EvalReport with metrics
        """
        # Load dataset
        dataset = EvalService.load_dataset(preset)

        # Run queries
        results = []
        hits = 0
        reciprocal_ranks = []
        miss_buckets = {
            "wrong_type": 0,
            "wrong_file": 0,
            "wrong_signature": 0,
            "not_in_top_k": 0,
            "noise": 0,
        }

        for query_obj in dataset.queries:
            query_text = query_obj.text
            expect = query_obj.expect

            # Search
            search_results, _ = SearchService.search(
                collection_name=dataset.collection,
                query=query_text,
                top_k=top_k,
            )

            # Check if any result matches expectations
            hit = False
            rank = None
            score = None
            miss_reason = None
            result_artifact_type = None
            result_file = None
            result_signature = None

            for i, result in enumerate(search_results, 1):
                is_hit, reason = EvalService._check_expectations(result, expect)
                if is_hit:
                    hit = True
                    rank = i
                    score = result.score
                    result_artifact_type = result.artifact_type
                    result_file = result.file_path
                    result_signature = result.signature
                    break
                elif i == 1:
                    # Track first result for miss analysis
                    result_artifact_type = result.artifact_type
                    result_file = result.file_path
                    result_signature = result.signature
                    if reason:
                        if "wrong_type" in reason:
                            miss_buckets["wrong_type"] += 1
                        elif "wrong_file" in reason:
                            miss_buckets["wrong_file"] += 1
                        elif "wrong_signature" in reason:
                            miss_buckets["wrong_signature"] += 1
                        miss_reason = reason
                    else:
                        miss_buckets["noise"] += 1
                        miss_reason = "noise/irrelevant"

            if not hit:
                miss_buckets["not_in_top_k"] += 1
                if not miss_reason:
                    miss_reason = "not_in_top_k"

            if hit:
                hits += 1
                reciprocal_ranks.append(1.0 / rank)
            else:
                reciprocal_ranks.append(0.0)

            results.append(
                EvalResult(
                    query=query_text,
                    hit=hit,
                    rank=rank,
                    score=score,
                    miss_reason=miss_reason,
                    result_artifact_type=result_artifact_type,
                    result_file=result_file,
                    result_signature=result_signature,
                )
            )

        # Calculate metrics
        hit_rate = hits / len(dataset.queries) if dataset.queries else 0.0
        mrr = sum(reciprocal_ranks) / len(reciprocal_ranks) if reciprocal_ranks else 0.0

        report = EvalReport(
            preset=preset,
            collection=dataset.collection,
            top_k=top_k,
            total_queries=len(dataset.queries),
            hit_rate=hit_rate,
            mrr=mrr,
            miss_buckets=miss_buckets,
            results=results,
        )

        # Write results
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        results_file = EVAL_RESULTS_DIR / f"{preset}_{timestamp}.json"
        with open(results_file, "w", encoding="utf-8") as f:
            json.dump(report.model_dump(), f, indent=2)

        return report
