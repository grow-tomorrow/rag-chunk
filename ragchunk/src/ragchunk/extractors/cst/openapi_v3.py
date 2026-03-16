"""OpenAPI v3: Spec-driven CST extractor."""

import json
from typing import Iterator, Dict, Any, List

import yaml

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.base import CSTArtifactExtractor
from ragchunk.extractors.cst.helpers import CSTExtractorHelper


class OpenAPIV3Extractor(CSTArtifactExtractor):
    """OpenAPI v3 extractor using Spec v3 CST extraction.
    
    Emits typed artifacts:
    - openapi_operation
    - openapi_schema
    """

    def __init__(self):
        """Initialize OpenAPI v3 extractor."""
        self.helper = CSTExtractorHelper()

    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file is an OpenAPI spec."""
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

    def extract_from_file(
        self,
        source_ref: SourceRef,
        file_path: str,
        content: str,
        parser_metadata: Dict[str, Any],
    ) -> Iterator[Artifact]:
        """Extract OpenAPI artifacts."""
        try:
            if file_path.endswith(".yaml") or file_path.endswith(".yml"):
                spec = yaml.safe_load(content)
            else:
                spec = json.loads(content)
        except (yaml.YAMLError, json.JSONDecodeError):
            return

        if not spec or ("openapi" not in spec and "swagger" not in spec):
            return

        # Extract operations
        paths = spec.get("paths", {})
        for path, path_item in paths.items():
            for method, operation in path_item.items():
                if method.lower() in ["get", "post", "put", "delete", "patch", "head", "options"]:
                    operation_id = operation.get("operationId", f"{method}_{path.replace('/', '_')}")
                    signature = f"{method.upper()}:{path}:{operation_id}"
                    operation_content = json.dumps(operation, indent=2)
                    symbol_path = f"{file_path}::operation.{operation_id}" if file_path else None
                    
                    artifact = self.helper.create_artifact(
                        source_ref=source_ref,
                        file_path=file_path,
                        artifact_type="openapi_operation",
                        content=operation_content,
                        signature=signature,
                        confidence=0.95,
                        start_line=1,
                        end_line=1,
                        start_byte=0,
                        end_byte=len(operation_content),
                        parser_metadata=parser_metadata,
                        framework="openapi",
                        language="yaml",
                        extractor_name="openapi_v3",
                        extractor_version="3.0.0",
                        match_reason=f"OpenAPI {method.upper()} operation found at path '{path}' with operationId '{operation_id}'",
                        symbol_path=symbol_path,
                        extra_metadata={"path": path, "method": method.upper(), "operation_id": operation_id},
                    )
                    yield artifact

        # Extract schemas
        components = spec.get("components", {})
        schemas = components.get("schemas", {})
        for schema_name, schema_def in schemas.items():
            signature = f"schema:{schema_name}"
            schema_content = json.dumps(schema_def, indent=2)
            symbol_path = f"{file_path}::schema.{schema_name}" if file_path else None
            
            artifact = self.helper.create_artifact(
                source_ref=source_ref,
                file_path=file_path,
                artifact_type="openapi_schema",
                content=schema_content,
                signature=signature,
                confidence=0.95,
                start_line=1,
                end_line=1,
                start_byte=0,
                end_byte=len(schema_content),
                parser_metadata=parser_metadata,
                framework="openapi",
                language="yaml",
                extractor_name="openapi_v3",
                extractor_version="3.0.0",
                match_reason=f"OpenAPI schema found: '{schema_name}'",
                symbol_path=symbol_path,
                extra_metadata={"schema_name": schema_name},
            )
            yield artifact

    def get_artifact_types(self) -> List[str]:
        """Get artifact types."""
        return ["openapi_path", "openapi_schema", "openapi_operation"]

    def get_extractor_version(self) -> str:
        """Get extractor version."""
        return "3.0.0"

