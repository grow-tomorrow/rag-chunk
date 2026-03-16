"""OpenAPI/Swagger schema extractor."""

import json
import re
from typing import Iterator

import yaml

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extract.ast.base import ASTArtifactExtractor


class OpenAPIExtractor(ASTArtifactExtractor):
    """Extract OpenAPI/Swagger paths, schemas, and operations."""

    def __init__(self):
        """Initialize OpenAPI extractor."""

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: dict,
    ) -> Iterator[Artifact]:
        """
        Extract OpenAPI artifacts from file.

        Args:
            source_ref: Source reference
            file_path: File path
            content: File content
            parser_metadata: Parser metadata

        Yields:
            Artifact objects for paths, schemas, and operations
        """
        try:
            if file_path.endswith(".yaml") or file_path.endswith(".yml"):
                spec = yaml.safe_load(content)
            else:
                spec = json.loads(content)
        except (yaml.YAMLError, json.JSONDecodeError):
            return

        if not spec or ("openapi" not in spec and "swagger" not in spec):
            return

        paths = spec.get("paths", {})
        for path, path_item in paths.items():
            for method, operation in path_item.items():
                if method.lower() in ["get", "post", "put", "delete", "patch", "head", "options"]:
                    operation_id = operation.get("operationId", f"{method}_{path.replace('/', '_')}")
                    summary = operation.get("summary", "")

                    signature = f"{method.upper()}:{path}:{operation_id}"
                    signature_quality = "strong"

                    # Serialize operation for content
                    operation_content = json.dumps(operation, indent=2)

                    artifact = Artifact(
                        artifact_id="",
                        source_ref=source_ref,
                        artifact_path=file_path,
                        artifact_type="openapi_operation",
                        content=operation_content,
                        metadata={
                            **parser_metadata,
                            "path": path,
                            "method": method.upper(),
                            "operation_id": operation_id,
                            "summary": summary,
                            "signature": signature,
                            "signature_quality": signature_quality,
                            "start_line": 1,  # Approximate
                            "end_line": 1,
                            "start_byte": 0,
                            "end_byte": len(operation_content),
                            "extractor_version": self.get_extractor_version(),
                        },
                    )
                    yield artifact

        # Extract schemas
        components = spec.get("components", {})
        schemas = components.get("schemas", {})
        for schema_name, schema_def in schemas.items():
            signature = f"schema:{schema_name}"
            signature_quality = "strong"

            schema_content = json.dumps(schema_def, indent=2)

            artifact = Artifact(
                artifact_id="",
                source_ref=source_ref,
                artifact_path=file_path,
                artifact_type="openapi_schema",
                content=schema_content,
                metadata={
                    **parser_metadata,
                    "schema_name": schema_name,
                    "signature": signature,
                    "signature_quality": signature_quality,
                    "start_line": 1,
                    "end_line": 1,
                    "start_byte": 0,
                    "end_byte": len(schema_content),
                    "extractor_version": self.get_extractor_version(),
                },
            )
            yield artifact

    def get_artifact_types(self) -> list[str]:
        """Get artifact types."""
        return ["openapi_path", "openapi_schema", "openapi_operation"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "1.0.0"

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file is an OpenAPI/Swagger spec."""
        if file_path.endswith((".yaml", ".yml", ".json")):
            try:
                if file_path.endswith(".json"):
                    spec = json.loads(content)
                else:
                    spec = yaml.safe_load(content)
                return spec and ("openapi" in spec or "swagger" in spec)
            except (yaml.YAMLError, json.JSONDecodeError):
                return False
        return False

