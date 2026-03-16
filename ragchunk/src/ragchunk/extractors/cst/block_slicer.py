"""Shared block slicer for CST extraction.

This is the single source of truth for block boundaries across all extractors.
Handles indentation, braces, decorators, strings, comments correctly.
"""

import re
from typing import Optional, Tuple


class BlockSlicer:
    """Shared block boundary detection for CST extraction."""

    @staticmethod
    def find_line_start(content: str, pos: int) -> int:
        """Find start of line containing position."""
        while pos > 0 and content[pos - 1] != "\n":
            pos -= 1
        return pos

    @staticmethod
    def find_line_end(content: str, pos: int) -> int:
        """Find end of line containing position."""
        while pos < len(content) and content[pos] != "\n":
            pos += 1
        return pos

    @staticmethod
    def line_indent(content: str, line_start: int) -> int:
        """Get indentation level of line (number of spaces/tabs)."""
        indent = 0
        pos = line_start
        while pos < len(content) and content[pos] in " \t":
            if content[pos] == "\t":
                indent += 4  # Tab = 4 spaces for Python
            else:
                indent += 1
            pos += 1
        return indent

    @staticmethod
    def find_next_non_ws(content: str, pos: int) -> int:
        """Find next non-whitespace character position."""
        while pos < len(content) and content[pos].isspace():
            pos += 1
        return pos

    @staticmethod
    def find_prev_non_ws(content: str, pos: int) -> int:
        """Find previous non-whitespace character position."""
        while pos > 0 and content[pos - 1].isspace():
            pos -= 1
        return pos

    @staticmethod
    def find_first_char_after(content: str, pos: int, target_char: str) -> Optional[int]:
        """
        Find first occurrence of target_char after pos, skipping comments/strings.
        """
        curr = pos
        in_string = False
        string_char = None
        in_comment = False

        while curr < len(content):
            char = content[curr]

            # Handle comments
            if not in_string:
                if char == '#':  # Python style comment
                    in_comment = True
                elif in_comment and char == '\n':
                    in_comment = False

            if not in_comment:
                # Handle strings
                if char in ('"', "'") and (curr == 0 or content[curr - 1] != "\\"):
                    if not in_string:
                        in_string = True
                        string_char = char
                    elif char == string_char:
                        in_string = False
                        string_char = None
                
                if not in_string and char == target_char:
                    return curr

            curr += 1
        
        return None

    @staticmethod
    def python_find_decorator_stack_start(content: str, decorator_pos: int, allow_comments_between: bool = True) -> int:
        """
        Find start of decorator stack (first @decorator above).
        
        Handles:
        - Multiple decorators
        - Blank lines between decorators (but excludes leading blank lines)
        - Comments between decorators (if allowed)
        """
        pos = decorator_pos
        # Go to start of current line
        pos = BlockSlicer.find_line_start(content, pos)
        
        valid_start = pos
        
        # Look backwards
        current_pos = pos
        while current_pos > 0:
            # Check previous line
            prev_line_end = current_pos - 1
            if prev_line_end < 0:
                break
                
            prev_line_start = BlockSlicer.find_line_start(content, prev_line_end)
            prev_line = content[prev_line_start:prev_line_end].strip()
            
            # If blank line
            if not prev_line:
                current_pos = prev_line_start
                continue
            
            # If comment
            if prev_line.startswith("#"):
                if allow_comments_between:
                    valid_start = prev_line_start
                    current_pos = prev_line_start
                    continue
                else:
                    break
            
            # If decorator
            if prev_line.startswith("@"):
                valid_start = prev_line_start
                current_pos = prev_line_start
                continue
                
            # If other
            break
        
        return valid_start

    @staticmethod
    def python_expand_to_def_or_class_from(content: str, pos: int) -> Optional[Tuple[int, int, int]]:
        """
        From a position (e.g. decorator match), expand to find the subsequent def/class
        and return (decorator_stack_start, def_start, def_end).
        """
        # 1. Find decorator stack start
        stack_start = BlockSlicer.python_find_decorator_stack_start(content, pos)
        
        # 2. Find def/class after original match pos (or stack start? usually match pos is inside stack)
        # Using the existing helper which searches forward from pos
        def_info = BlockSlicer.python_find_def_or_class_after(content, pos)
        if not def_info:
            return None
        
        def_start, _ = def_info
        
        # 3. Find block end
        base_indent = BlockSlicer.line_indent(content, BlockSlicer.find_line_start(content, def_start))
        def_end = BlockSlicer.python_find_block_end_by_indent(content, def_start, base_indent)
        
        return (stack_start, def_start, def_end)

    @staticmethod
    def _find_match_after(content: str, pos: int, pattern: str, flags: int = 0) -> Optional[Tuple[int, re.Match]]:
        """
        Helper to find a regex match after a position and return absolute position.
        
        Args:
            content: Full content
            pos: Start position
            pattern: Regex pattern
            flags: Regex flags
            
        Returns:
            (absolute_start_pos, match_object) or None
        """
        remaining = content[pos:]
        match = re.search(pattern, remaining, flags)
        if match:
            return (pos + match.start(), match)
        return None

    @staticmethod
    def python_find_def_or_class_after(content: str, pos: int) -> Optional[Tuple[int, str]]:
        """
        Find def or class definition after position.
        
        Returns:
            (position, type) where type is 'def' or 'class', or None
        """
        # Look for async def, def, or class
        patterns = [
            (r"^\s*async\s+def\s+(\w+)", "def"),
            (r"^\s*def\s+(\w+)", "def"),
            (r"^\s*class\s+(\w+)", "class"),
        ]
        
        for pattern, def_type in patterns:
            result = BlockSlicer._find_match_after(content, pos, pattern, re.MULTILINE)
            if result:
                return (result[0], def_type)
        
        return None

    @staticmethod
    def python_find_block_end_by_indent(
        content: str, start_pos: int, base_indent: Optional[int] = None
    ) -> int:
        """
        Find end of Python block by indentation.
        
        Handles:
        - Triple-quoted strings (''' and \"\"\")
        - Escaped quotes
        - Nested blocks
        - Blank lines
        """
        pos = start_pos
        
        # Find base indent if not provided
        if base_indent is None:
            line_start = BlockSlicer.find_line_start(content, pos)
            base_indent = BlockSlicer.line_indent(content, line_start)
        
        in_string = False
        string_char = None
        triple_quote = False
        
        # Move to start of next line
        while pos < len(content) and content[pos] != "\n":
            pos += 1
        if pos < len(content):
            pos += 1  # Move past newline
        
        while pos < len(content):
            char = content[pos]
            
            # Handle triple-quoted strings
            if pos + 2 < len(content):
                triple = content[pos : pos + 3]
                if triple in ('"""', "'''"):
                    if not in_string:
                        in_string = True
                        string_char = triple
                        triple_quote = True
                        pos += 3
                        continue
                    elif triple == string_char:
                        in_string = False
                        string_char = None
                        triple_quote = False
                        pos += 3
                        continue
            
            if not triple_quote:
                # Handle regular strings
                if char in ('"', "'") and (pos == 0 or content[pos - 1] != "\\"):
                    if not in_string:
                        in_string = True
                        string_char = char
                    elif char == string_char:
                        in_string = False
                        string_char = None
            
            if not in_string:
                # Check for end of block (line with same or less indent)
                if char == "\n":
                    next_line_start = pos + 1
                    if next_line_start >= len(content):
                        return len(content)
                    
                    # Get next line
                    next_line_end = next_line_start
                    while next_line_end < len(content) and content[next_line_end] != "\n":
                        next_line_end += 1
                    
                    next_line = content[next_line_start:next_line_end]
                    next_indent = BlockSlicer.line_indent(content, next_line_start)
                    
                    # If non-empty line with same or less indent, block ended
                    if next_line.strip() and next_indent <= base_indent:
                        return pos + 1
            
            pos += 1
        
        return len(content)

    @staticmethod
    def brace_find_block_end(content: str, start_pos: int) -> int:
        """
        Find end of block delimited by braces { }.
        
        Used for C#, Java, JavaScript, PHP, etc.
        Handles strings and comments correctly.
        """
        pos = start_pos
        brace_count = 0
        found_opening = False
        in_string = False
        string_char = None
        in_single_comment = False
        in_multi_comment = False
        
        while pos < len(content):
            char = content[pos]
            
            # Handle comments
            if not in_string:
                if pos + 1 < len(content):
                    two_chars = content[pos : pos + 2]
                    if two_chars == "//" and not in_multi_comment:
                        in_single_comment = True
                    elif two_chars == "/*" and not in_single_comment:
                        in_multi_comment = True
                    elif two_chars == "*/" and in_multi_comment:
                        in_multi_comment = False
                        pos += 2
                        continue
                
                if in_single_comment and char == "\n":
                    in_single_comment = False
            
            if in_single_comment or in_multi_comment:
                pos += 1
                continue
            
            # Handle strings
            if char in ('"', "'", "`") and (pos == 0 or content[pos - 1] != "\\"):
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
                    string_char = None
            
            if not in_string:
                if char == "{":
                    brace_count += 1
                    found_opening = True
                elif char == "}":
                    brace_count -= 1
                    if found_opening and brace_count == 0:
                        return pos + 1
            
            pos += 1
        
        return len(content)

    @staticmethod
    def csharp_find_attribute_stack_start(content: str, attr_pos: int) -> int:
        """
        Find start of C# attribute stack.
        
        Handles:
        - Multiple attributes
        - Attribute parameters
        """
        pos = attr_pos
        pos = BlockSlicer.find_line_start(content, pos)
        
        # Look backwards for attributes
        while pos > 0:
            prev_line_end = pos - 1
            if prev_line_end < 0:
                break
            
            prev_line_start = BlockSlicer.find_line_start(content, prev_line_end)
            prev_line = content[prev_line_start:prev_line_end].strip()
            
            # Stop if blank line or non-attribute
            if not prev_line or not prev_line.startswith("["):
                break
            
            pos = prev_line_start
        
        return pos

    @staticmethod
    def find_paren_block_end(content: str, start_pos: int) -> int:
        """
        Find end of block delimited by parentheses ( ).
        
        Handles strings correctly.
        """
        pos = start_pos
        paren_count = 0
        found_opening = False
        in_string = False
        string_char = None
        
        while pos < len(content):
            char = content[pos]
            
            if char in ('"', "'") and (pos == 0 or content[pos - 1] != "\\"):
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
                    string_char = None
            
            if not in_string:
                if char == "(":
                    paren_count += 1
                    found_opening = True
                elif char == ")":
                    paren_count -= 1
                    if found_opening and paren_count == 0:
                        return pos + 1
            
            pos += 1
        
        return len(content)

    @staticmethod
    def find_bracket_block_end(content: str, start_pos: int) -> int:
        """
        Find end of block delimited by brackets [ ].
        
        Handles strings and comments correctly.
        Used for Python list literals (e.g., urlpatterns = [...]).
        """
        pos = start_pos
        bracket_count = 0
        found_opening = False
        in_string = False
        string_char = None
        in_single_comment = False
        in_multi_comment = False
        
        while pos < len(content):
            char = content[pos]
            
            # Handle comments (Python style)
            if not in_string:
                if char == '#' and not in_multi_comment:
                    in_single_comment = True
                elif in_single_comment and char == '\n':
                    in_single_comment = False
            
            if in_single_comment or in_multi_comment:
                pos += 1
                continue
            
            # Handle strings
            if char in ('"', "'") and (pos == 0 or content[pos - 1] != "\\"):
                # Check for triple quotes
                if pos + 2 < len(content):
                    triple = content[pos : pos + 3]
                    if triple in ('"""', "'''"):
                        if not in_string:
                            in_string = True
                            string_char = triple
                            pos += 3
                            continue
                        elif triple == string_char:
                            in_string = False
                            string_char = None
                            pos += 3
                            continue
                
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
                    string_char = None
            
            if not in_string:
                if char == "[":
                    bracket_count += 1
                    found_opening = True
                elif char == "]":
                    bracket_count -= 1
                    if found_opening and bracket_count == 0:
                        return pos + 1
            
            pos += 1
        
        return len(content)

    @staticmethod
    def find_exported_class_after_decorator(
        content: str, decorator_pos: int
    ) -> Optional[Tuple[int, int]]:
        """
        Find exported class after decorator position.
        
        Used for TypeScript/JavaScript decorators like @Controller, @Injectable.
        
        Args:
            content: Full file content
            decorator_pos: Absolute position of decorator match
            
        Returns:
            (class_start, class_end) as absolute positions, or None if not found.
            class_end is the position after the closing brace (brace-balanced).
        """
        result = BlockSlicer._find_match_after(
            content, decorator_pos, r"^\s*export\s+class\s+(\w+)", re.MULTILINE
        )
        if not result:
            return None
        
        class_start, _ = result
        
        # Find the opening brace of the class
        # Look for the first '{' after 'class ClassName'
        brace_start = class_start
        while brace_start < len(content) and content[brace_start] != "{":
            brace_start += 1
        
        if brace_start >= len(content):
            return None
        
        # Use brace_find_block_end to find the matching closing brace
        class_end = BlockSlicer.brace_find_block_end(content, brace_start)
        
        return (class_start, class_end)

    @staticmethod
    def find_java_class_after_annotation(
        content: str, annotation_pos: int
    ) -> Optional[Tuple[int, int]]:
        """
        Find Java class after annotation position.
        
        Args:
            content: Full file content
            annotation_pos: Absolute position of annotation match
            
        Returns:
            (class_start, class_end) as absolute positions, or None if not found.
        """
        result = BlockSlicer._find_match_after(
            content, annotation_pos, r"^\s*(?:public|private|protected)?\s*class\s+(\w+)", re.MULTILINE
        )
        if not result:
            return None
        
        class_start, _ = result
        
        # Find the opening brace of the class
        brace_start = class_start
        while brace_start < len(content) and content[brace_start] != "{":
            brace_start += 1
        
        if brace_start >= len(content):
            return None
        
        # Use brace_find_block_end to find the matching closing brace
        class_end = BlockSlicer.brace_find_block_end(content, brace_start)
        
        return (class_start, class_end)
