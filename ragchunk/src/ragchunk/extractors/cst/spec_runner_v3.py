"""Spec v3 Runner.

Executes Spec v3 extractors against file content.
"""

import re
import fnmatch
from typing import Any, Dict, Iterator, List, Optional, Tuple, Union
from dataclasses import dataclass, field

from ragchunk.core.types import Artifact, SourceRef
from ragchunk.extractors.cst.spec_v3 import (
    ExtractorSpecV3, MatcherSpecV3, RegexPatternV3, 
    AnchorStepV3, FieldSpecV3, TemplateSpecV3, 
    ConfidenceSpecV3, ConfidenceRuleV3, DedupePolicyV3, OverlapPolicyV3
)
from ragchunk.extractors.cst.block_slicer import BlockSlicer
from ragchunk.extractors.cst.helpers import CSTExtractorHelper
from ragchunk.extractors.cst.transforms import apply_transforms

@dataclass
class RawArtifact:
    """Intermediate artifact before final processing."""
    artifact_type: str
    content: str
    start_byte: int
    end_byte: int
    start_line: int
    end_line: int
    metadata: Dict[str, Any]
    signature: str
    symbol_path: Optional[str]
    confidence: float
    match_reason: str
    priority: int
    matcher_id: str

class SpecRunnerV3:
    """Executes a Spec v3 definition."""
    
    def __init__(self, spec: ExtractorSpecV3):
        self.spec = spec
        self.helper = CSTExtractorHelper()
        
    def supports_file(self, file_path: str, content: str) -> bool:
        """Check if file is supported by this spec."""
        # 1. File globs
        if self.spec.file_globs_include:
            matched = False
            for pattern in self.spec.file_globs_include:
                if fnmatch.fnmatch(file_path, pattern):
                    matched = True
                    break
            if not matched:
                return False
                
        if self.spec.file_globs_exclude:
            for pattern in self.spec.file_globs_exclude:
                if fnmatch.fnmatch(file_path, pattern):
                    return False

        # 2. Content Indicators (Any)
        if self.spec.path_substrings_any:
            matched = False
            for substr in self.spec.path_substrings_any:
                if substr in file_path:
                    matched = True
                    break
            if not matched and not self.spec.file_globs_include: 
                pass

        hits = 0
        
        # Path substrings hit
        if self.spec.path_substrings_any:
            for substr in self.spec.path_substrings_any:
                if substr in file_path:
                    hits += 1
        
        # Content indicators any
        if self.spec.content_indicators_any:
            for indicator in self.spec.content_indicators_any:
                if indicator in content:
                    hits += 1
                    
        # Content indicators all
        if self.spec.content_indicators_all:
            for indicator in self.spec.content_indicators_all:
                if indicator not in content:
                    return False
        
        # Imports any (substring check)
        if self.spec.imports_any:
             for imp in self.spec.imports_any:
                 if imp in content: # Simple check
                     hits += 1
                     
        if self.spec.min_indicator_hits is not None:
            if hits < self.spec.min_indicator_hits:
                return False
                
        return True

    def extract_artifacts(
        self, 
        source_ref: SourceRef, 
        file_path: str, 
        content: str, 
        parser_metadata: Dict[str, Any]
    ) -> Iterator[Artifact]:
        """Run extraction pipeline."""
        raw_artifacts: List[RawArtifact] = []
        
        processed_contents = self._run_preprocessors(content)
        
        for subcontent, offset in processed_contents:
            for matcher in self.spec.matchers:
                matcher_results = self._run_matcher(matcher, file_path, subcontent)
                
                # Adjust offsets and recalculate lines
                for res in matcher_results:
                    res.start_byte += offset
                    res.end_byte += offset
                    
                    # Recalculate lines based on original content
                    res.start_line = content.count('\n', 0, res.start_byte) + 1
                    res.end_line = content.count('\n', 0, res.end_byte) + 1
                    
                    raw_artifacts.append(res)
            
        # Dedupe
        if self.spec.dedupe:
            raw_artifacts = self._dedupe(raw_artifacts)
            
        # Overlap
        if self.spec.overlap:
            raw_artifacts = self._resolve_overlaps(raw_artifacts)
            
        # Convert to final Artifacts
        for raw in raw_artifacts:
            # Inject common metadata
            if self.spec.defaults and self.spec.defaults.common_metadata:
                raw.metadata.update(self.spec.defaults.common_metadata)
                
            yield self.helper.create_artifact(
                source_ref=source_ref,
                file_path=file_path,
                artifact_type=raw.artifact_type,
                content=raw.content,
                signature=raw.signature,
                confidence=raw.confidence,
                start_line=raw.start_line,
                end_line=raw.end_line,
                start_byte=raw.start_byte,
                end_byte=raw.end_byte,
                parser_metadata=parser_metadata,
                framework=self.spec.framework,
                language=self.spec.language,
                extractor_name=self.spec.name,
                extractor_version=self.spec.version,
                match_reason=raw.match_reason,
                symbol_path=raw.symbol_path,
                extra_metadata=raw.metadata
            )

    def _run_preprocessors(self, content: str) -> List[Tuple[str, int]]:
        if not self.spec.preprocess:
            return [(content, 0)]
            
        ptype = self.spec.preprocess.get("type")
        if ptype == "vue_script_block" or ptype == "svelte_script_block":
            # Extract content inside <script> tags
            # Return list of (subcontent, offset)
            results = []
            # Regex to find <script> tags
            # <script ...> ... </script>
            # Handle attributes, newlines
            pattern = re.compile(r"<script[^>]*>(.*?)</script>", re.DOTALL | re.IGNORECASE)
            for match in pattern.finditer(content):
                # match.group(1) is the content inside script
                # match.start(1) is the offset
                results.append((match.group(1), match.start(1)))
            
            if not results:
                return []
            return results
        
        return [(content, 0)]

    def _run_matcher(self, matcher: MatcherSpecV3, file_path: str, content: str) -> List[RawArtifact]:
        results = []
        for pattern in matcher.patterns:
            flags = 0
            if pattern.flags:
                for f in pattern.flags:
                    if hasattr(re, f):
                        flags |= getattr(re, f)
            
            # Compile regex
            try:
                regex = re.compile(pattern.regex, flags)
            except re.error:
                # Log error or skip? Skipping for now.
                continue
                
            for match in regex.finditer(content):
                # Check negative patterns
                if matcher.negative_patterns:
                    skip = False
                    for neg_pat in matcher.negative_patterns:
                        neg_flags = 0
                        if neg_pat.flags:
                            for f in neg_pat.flags:
                                if hasattr(re, f):
                                    neg_flags |= getattr(re, f)
                        if re.search(neg_pat.regex, match.group(0), neg_flags):
                            skip = True
                            break
                    if skip:
                        continue

                # Run Anchor Pipeline
                span = self._run_anchor_pipeline(matcher.anchor, content, match)
                if not span:
                    continue
                    
                start, end = span
                
                # Check max_span_bytes
                truncated = False
                original_end = end
                if matcher.max_span_bytes and (end - start) > matcher.max_span_bytes:
                    end = start + matcher.max_span_bytes
                    truncated = True
                
                span_content = content[start:end]
                
                # Context for fields
                captures = {}
                if pattern.captures:
                    for name, group in pattern.captures.items():
                        try:
                            val = match.group(group)
                            if val is not None:
                                captures[name] = val
                        except IndexError:
                            pass
                
                ctx = {
                    "captures": captures,
                    "file_path": file_path,
                    "content": content, # Full content (subcontent here)
                    "span_content": span_content, # Span content
                    "match": match,
                    "start": start,
                    "end": end
                }
                
                # Compute Fields
                fields = self._compute_fields(matcher.fields, ctx)
                if fields is None: # Required field missing
                    continue
                
                # Metadata
                metadata = fields.copy()
                if truncated:
                    metadata["truncated"] = True
                    metadata["original_end_byte"] = original_end
                
                # Signature
                signature = self._expand_template(matcher.signature, {**captures, **fields})
                
                # Symbol Path
                symbol_path = None
                if matcher.symbol_path:
                    symbol_path = self._expand_template(matcher.symbol_path, {**captures, **fields, "file_path": file_path})
                
                # Confidence
                confidence = 1.0 # Default fallback
                if self.spec.defaults and self.spec.defaults.default_confidence:
                    confidence = self.spec.defaults.default_confidence
                
                if matcher.confidence:
                    confidence = matcher.confidence.base
                    if matcher.confidence.rules:
                        for rule in matcher.confidence.rules:
                            if self._eval_condition(rule.when, ctx, metadata):
                                if rule.delta is not None:
                                    confidence += rule.delta
                                elif rule.set_to is not None:
                                    confidence = rule.set_to
                    
                    if matcher.confidence.clamp:
                        c_min, c_max = matcher.confidence.clamp
                        confidence = max(c_min, min(confidence, c_max))
                    else:
                        confidence = max(0.0, min(confidence, 1.0))
                        
                # Line numbers (relative to subcontent, will be fixed in extract_artifacts)
                start_line = content.count('\n', 0, start) + 1
                end_line = content.count('\n', 0, end) + 1
                
                priority = matcher.priority if matcher.priority is not None else (
                    self.spec.defaults.default_priority if self.spec.defaults and self.spec.defaults.default_priority is not None else 0
                )

                results.append(RawArtifact(
                    artifact_type=matcher.artifact_type,
                    content=span_content,
                    start_byte=start,
                    end_byte=end,
                    start_line=start_line,
                    end_line=end_line,
                    metadata=metadata,
                    signature=signature,
                    symbol_path=symbol_path,
                    confidence=confidence,
                    match_reason=f"Matched {matcher.id}",
                    priority=priority,
                    matcher_id=matcher.id
                ))
                
        return results

    def _run_anchor_pipeline(self, anchor: Any, content: str, match: re.Match) -> Optional[Tuple[int, int]]:
        start, end = match.start(), match.end()
        
        for step in anchor.steps:
            args = step.args or {}
            
            if step.op == "rebase_to_match_start":
                end = start # reset end to start? Usually this means we just care about start point.
                # Spec says: "rebase_to_match_start / rebase_to_match_end"
                # Interpreting as: sets the current (start, end) tuple to (match.start, match.start) or (match.end, match.end)?
                # Or maybe it just resets the working span to the match? 
                # "rebase_to_match_start" likely means: span = (match.start, match.start)
                start, end = match.start(), match.start()
            
            elif step.op == "rebase_to_match_end":
                start, end = match.end(), match.end()
            
            elif step.op == "expand_to_line_start":
                start = BlockSlicer.find_line_start(content, start)
                
            elif step.op == "expand_to_line_end":
                end = BlockSlicer.find_line_end(content, end)
                
            elif step.op == "python_expand_decorator_stack":
                # Expects start to be at a decorator or definition
                # scan up from start
                new_start = BlockSlicer.python_find_decorator_stack_start(content, start)
                start = new_start
                
            elif step.op == "python_expand_to_next_def_or_class":
                # Expands from current pos to subsequent def/class
                # The existing helper returns (stack_start, def_start, def_end)
                # But here we are in a pipeline step.
                # "uses slicer search"
                res = BlockSlicer.python_expand_to_def_or_class_from(content, start)
                if not res:
                    return None
                # res is (decorator_start, def_start, def_end)
                # We usually want the whole thing?
                # Spec 6.1:
                # 1) rebase to match start
                # 2) python_expand_decorator_stack
                # 3) python_expand_to_next_def_or_class
                # 4) python_expand_block_by_indent
                
                # If we are at stack start, expand_to_next_def_or_class should probably just find the def/class start?
                # Actually `python_expand_to_def_or_class_from` does both stack scan and fwd search.
                # Let's assume this step updates (start, end) to (start, def_end)? 
                # Or (start, def_start)?
                # The name "expand_to_next_def_or_class" implies finding the def.
                # Then "python_expand_block_by_indent" expands it to the block end.
                
                # Let's look at 6.1 example carefully.
                # 1) rebase match start -> (S, S)
                # 2) expand decorator stack -> (StackS, S) (implied)
                # 3) expand to next def/class -> (StackS, DefS) ?
                # 4) expand block by indent -> (StackS, DefEnd) ?
                
                # I will implement `python_expand_to_next_def_or_class` as finding the start of the def/class after current start.
                found = BlockSlicer.python_find_def_or_class_after(content, start)
                if not found:
                    return None
                def_start, _ = found
                # Update end to def_start? Or start? 
                # Usually we want the span to cover everything.
                end = def_start
            
            elif step.op == "python_expand_block_by_indent":
                # Expands end from current position to block end
                # Assumes we are at start of def/class line?
                # Using 'end' as the point to search from?
                # In previous step we set 'end' to 'def_start'.
                
                # Let's use 'end' as the anchor for the block.
                # But usually block slicer needs the line indentation of the def statement.
                
                block_end = BlockSlicer.python_find_block_end_by_indent(content, end)
                end = block_end
                
            elif step.op == "ts_expand_to_exported_class_after_decorator":
                # (start, end) -> (class_start, class_end)
                # Helper: find_exported_class_after_decorator(content, decorator_pos)
                res = BlockSlicer.find_exported_class_after_decorator(content, start)
                if not res:
                    return None
                start, end = res
                
            elif step.op == "java_expand_to_class_after_annotation":
                res = BlockSlicer.find_java_class_after_annotation(content, start)
                if not res:
                    return None
                start, end = res
                
            elif step.op == "brace_expand_balanced_block":
                # Find first '{' after start? Or just expand from current position?
                # Spec 6.2: "brace_expand_balanced_block (start at match.start, then find first { after match)"
                # Helper: find_first_char_after(pos, '{')
                brace_pos = BlockSlicer.find_first_char_after(content, start, '{')
                if brace_pos is None:
                    return None
                
                block_end = BlockSlicer.brace_find_block_end(content, brace_pos)
                end = block_end
                
            elif step.op == "paren_expand_balanced_block":
                paren_pos = BlockSlicer.find_first_char_after(content, start, '(')
                if paren_pos is None:
                    return None
                
                block_end = BlockSlicer.find_paren_block_end(content, paren_pos)
                end = block_end
                
            elif step.op == "bracket_expand_balanced_block":
                bracket_pos = BlockSlicer.find_first_char_after(content, start, '[')
                if bracket_pos is None:
                    return None
                
                block_end = BlockSlicer.find_bracket_block_end(content, bracket_pos)
                end = block_end
                
            elif step.op == "cap_max_bytes":
                limit = args.get("bytes", 1000)
                if (end - start) > limit:
                    end = start + limit
                    
        return (start, end)

    def _compute_fields(self, field_specs: Dict[str, FieldSpecV3], ctx: Dict) -> Optional[Dict[str, Any]]:
        results = {}
        for name, spec in field_specs.items():
            val = None
            if spec.source == "capture":
                # spec.value is usually the capture group name/index, or implicit if same name?
                # Spec says "value: any (depends on source)"
                # But 6.1 example: "- method = capture(upper)" -> implies value is inferred or empty?
                # Or maybe spec.value is the capture key?
                # Let's assume spec.value is the capture key. If None, use field name.
                cap_key = spec.value if spec.value is not None else name
                val = ctx["captures"].get(cap_key)
                
            elif spec.source == "const":
                val = spec.value
                
            elif spec.source == "template":
                if spec.value:
                    val = self._expand_template(spec.value, {**ctx, **results})
                    
            elif spec.source == "derive":
                # "derive(content_contains("Depends"), within span)"
                # spec.value is function name? Or args?
                # Example 6.1: "has_dependency = derive(content_contains("Depends"), within span)"
                # This syntax in example is pseudo-code.
                # In JSON/Yaml spec it would be:
                # { source: "derive", value: "content_contains", args: {"substr": "Depends", "scope": "span"} }
                # Let's assume 'value' is the derive function name.
                # Need args passed somewhere. Maybe field_specs should have 'args'?
                # Wait, FieldSpecV3 doesn't have args.
                # But TransformV3 does.
                # Maybe derive is implemented via transforms? 
                # "source: derive (built-in derive functions)"
                # "value: any (depends on source)" -> maybe value contains the function name AND args?
                # Let's handle simple cases.
                
                # Implementing basic derive functions from Appendix B
                # content_contains, exported_class_name_after_decorator, path_params, http_method_normalized
                
                if isinstance(spec.value, dict):
                    func = spec.value.get("function")
                    args = spec.value.get("args", {})
                else:
                    func = spec.value
                    args = {}
                    
                if func == "content_contains":
                    substr = args.get("substr")
                    scope = args.get("scope", "span") # span or file
                    search_content = ctx["span_content"] if scope == "span" else ctx["content"]
                    val = substr in search_content
                
                elif func == "exported_class_name":
                    # For NestJS example
                    # "exported_class_name"
                    # We can use regex on span content?
                    # Or use helper?
                    match = re.search(r"export\s+class\s+(\w+)", ctx["span_content"])
                    val = match.group(1) if match else None
                    
                elif func == "java_class_name":
                    match = re.search(r"class\s+(\w+)", ctx["span_content"])
                    val = match.group(1) if match else None
                    
            if spec.required and not val:
                return None
            
            if spec.transforms:
                val = apply_transforms(val, spec.transforms)
                
            results[name] = val
            
        return results

    def _expand_template(self, template_spec: Union[str, TemplateSpecV3], vars: Dict[str, Any]) -> str:
        if isinstance(template_spec, str):
            # Simple substitution
            # But we want transforms?
            # Using basic python format? or regex replacement?
            # Example: "${method}:${path}"
            # Let's support ${var}
            s = template_spec
            for k, v in vars.items():
                s = s.replace(f"${{{k}}}", str(v))
            return s
        
        # TemplateSpecV3
        s = template_spec.template
        # Apply transforms to vars before substitution
        local_vars = vars.copy()
        if template_spec.transforms:
            for var, transforms in template_spec.transforms.items():
                if var in local_vars:
                    local_vars[var] = apply_transforms(local_vars[var], transforms)
        
        for k, v in local_vars.items():
            s = s.replace(f"${{{k}}}", str(v))
        return s

    def _eval_condition(self, condition: Any, ctx: Dict, metadata: Dict) -> bool:
        # any_of, all_of
        if condition.any_of:
            for sub in condition.any_of:
                if self._eval_condition(sub, ctx, metadata):
                    return True
            return False
            
        if condition.all_of:
            for sub in condition.all_of:
                if not self._eval_condition(sub, ctx, metadata):
                    return False
            return True
            
        if condition.field_exists:
            return metadata.get(condition.field_exists) is not None
            
        if condition.content_contains:
            return condition.content_contains in ctx["span_content"]
            
        if condition.path_contains:
            return condition.path_contains in ctx["file_path"]
            
        if condition.regex_match:
            return bool(re.search(condition.regex_match, ctx["span_content"]))
            
        return True

    def _dedupe(self, artifacts: List[RawArtifact]) -> List[RawArtifact]:
        if not self.spec.dedupe:
            return artifacts
            
        key_fields = self.spec.dedupe.key_fields
        policy = self.spec.dedupe.keep
        
        groups = {}
        for art in artifacts:
            key_parts = []
            for k in key_fields:
                if k == "artifact_type":
                    key_parts.append(art.artifact_type)
                elif k == "signature":
                    key_parts.append(art.signature)
                elif k == "start_byte":
                    key_parts.append(str(art.start_byte))
                elif k == "end_byte":
                    key_parts.append(str(art.end_byte))
            key = tuple(key_parts)
            
            if key not in groups:
                groups[key] = []
            groups[key].append(art)
            
        results = []
        for group in groups.values():
            if len(group) == 1:
                results.append(group[0])
                continue
                
            if policy == "highest_confidence":
                results.append(max(group, key=lambda x: x.confidence))
            elif policy == "first":
                results.append(group[0])
            elif policy == "largest_span":
                results.append(max(group, key=lambda x: x.end_byte - x.start_byte))
            elif policy == "smallest_span":
                results.append(min(group, key=lambda x: x.end_byte - x.start_byte))
            else:
                results.append(group[0]) # Fallback
                
        return results

    def _resolve_overlaps(self, artifacts: List[RawArtifact]) -> List[RawArtifact]:
        if not self.spec.overlap:
            return artifacts
            
        mode = self.spec.overlap.mode
        if mode == "keep_all":
            return artifacts
            
        # Sort by start position
        sorted_arts = sorted(artifacts, key=lambda x: x.start_byte)
        
        kept = []
        # Simple overlap resolution
        # Compare each with already kept?
        # Or standard interval scheduling?
        
        # We need to handle nested vs partial overlap
        
        # "keep_best_by_priority_then_confidence"
        # "drop_nested_lower_priority"
        
        # Let's do a simple pass: compare every pair, mark for deletion
        to_remove = set()
        
        for i in range(len(sorted_arts)):
            if i in to_remove:
                continue
            a = sorted_arts[i]
            
            for j in range(i + 1, len(sorted_arts)):
                if j in to_remove:
                    continue
                b = sorted_arts[j]
                
                # Check overlap
                if b.start_byte >= a.end_byte:
                    break # No more overlap possible with a (sorted by start)
                
                # They overlap
                # Determine relationship
                is_nested = (b.start_byte >= a.start_byte and b.end_byte <= a.end_byte) or \
                            (a.start_byte >= b.start_byte and a.end_byte <= b.end_byte)
                
                if mode == "drop_nested_lower_priority" and not is_nested:
                    continue # Partial overlap allowed? Assume so for this mode
                
                # Conflict resolution
                if a.priority > b.priority:
                    to_remove.add(j)
                elif b.priority > a.priority:
                    to_remove.add(i)
                    break # a is removed, stop checking a
                else:
                    # Tie break by confidence
                    if a.confidence > b.confidence:
                        to_remove.add(j)
                    elif b.confidence > a.confidence:
                        to_remove.add(i)
                        break
                    else:
                        # Tie break by size?
                        len_a = a.end_byte - a.start_byte
                        len_b = b.end_byte - b.start_byte
                        
                        prefer_larger = self.spec.overlap.prefer_larger_span
                        if prefer_larger:
                            if len_a >= len_b:
                                to_remove.add(j)
                            else:
                                to_remove.add(i)
                                break
                        else:
                            # Prefer keep a (first)
                            to_remove.add(j)
                            
        return [a for i, a in enumerate(sorted_arts) if i not in to_remove]
