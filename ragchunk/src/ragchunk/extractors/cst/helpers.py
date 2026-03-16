"""Helper utilities for CST extractors."""

from typing import Dict, Optional

from ragchunk.core.hashing import cst_artifact_id
from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.block_slicer import BlockSlicer


class CSTExtractorHelper:
    """Helper class providing common CST extraction functionality."""
    
    def __init__(self):
        self.slicer = BlockSlicer()
    
    def create_artifact(
        self,
        source_ref: SourceRef,
        file_path: str,
        artifact_type: str,
        content: str,
        signature: str,
        confidence: float,
        start_line: int,
        end_line: int,
        start_byte: int,
        end_byte: int,
        parser_metadata: dict,
        framework: str,
        language: str,
        extractor_name: str,
        extractor_version: str,
        match_reason: Optional[str] = None,
        symbol_path: Optional[str] = None,
        extra_metadata: Optional[Dict] = None,
    ) -> Artifact:
        """
        Create artifact with standardized metadata contract.
        
        Args:
            source_ref: Source reference
            file_path: File path
            artifact_type: Type of artifact
            content: Artifact content
            signature: Signature string
            confidence: Confidence score (0-1)
            start_line: Start line number
            end_line: End line number
            start_byte: Start byte offset
            end_byte: End byte offset
            parser_metadata: Parser metadata
            framework: Framework name
            language: Language name
            extractor_name: Extractor name
            extractor_version: Extractor version
            match_reason: Reason for matching (required per plan)
            symbol_path: Symbol path if available (optional per plan)
            extra_metadata: Additional metadata
        
        Returns:
            Artifact object with full metadata contract
        """
        # Determine signature quality
        if confidence >= 0.95:
            signature_quality = "strong"
        elif confidence >= 0.8:
            signature_quality = "medium"
        else:
            signature_quality = "weak"
        
        # Build metadata with required contract fields
        metadata = {
            **parser_metadata,
            "signature": signature,
            "signature_quality": signature_quality,
            "confidence": confidence,
            "framework": framework,
            "language": language,
            "extractor": extractor_name,
            "extractor_version": extractor_version,
            "start_line": start_line,
            "end_line": end_line,
            "start_byte": start_byte,
            "end_byte": end_byte,
        }
        
        # Add required match_reason (per plan Step 4)
        if match_reason:
            metadata["match_reason"] = match_reason
        else:
            metadata["match_reason"] = f"Matched by {extractor_name} extractor"
        
        # Add optional symbol_path if available (per plan Step 4)
        if symbol_path:
            metadata["symbol_path"] = symbol_path
        
        if extra_metadata:
            metadata.update(extra_metadata)
        
        # Generate artifact ID
        # FUTURE CONSIDERATION: For strong signatures, we may want to include 
        # both signature and span in the hash to handle cases where formatting 
        # shifts spans but signatures remain stable, or vice versa.
        # See Spec v3 migration plan notes.
        if signature_quality == "strong":
            artifact_id = cst_artifact_id(
                source_ref,
                file_path,
                artifact_type,
                symbol_signature=signature,
                extractor_version=extractor_version,
            )
        else:
            artifact_id = cst_artifact_id(
                source_ref,
                file_path,
                artifact_type,
                symbol_signature=None,
                extractor_version=extractor_version,
                fallback_offset=start_byte,
            )
        
        return Artifact(
            artifact_id=artifact_id,
            source_ref=source_ref,
            artifact_path=file_path,
            artifact_type=artifact_type,
            content=content,
            metadata=metadata,
        )

