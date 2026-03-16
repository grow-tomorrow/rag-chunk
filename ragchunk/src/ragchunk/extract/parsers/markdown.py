"""Markdown parser."""


def parse_markdown(content: str) -> str:
    """
    Parse markdown content (normalize for now).

    Args:
        content: Raw markdown content

    Returns:
        Normalized markdown content
    """
    # For now, just return as-is
    # Future: could normalize whitespace, extract frontmatter, etc.
    return content


def find_code_fences(content: str) -> list[tuple[int, int, str]]:
    """
    Find all code fence boundaries in markdown.

    Args:
        content: Markdown content

    Returns:
        List of (start, end, language) tuples for code fences
    """
    fences = []
    lines = content.split("\n")
    in_fence = False
    fence_start = 0
    fence_lang = ""

    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("```"):
            if in_fence:
                # End of fence
                end_pos = sum(len(l) + 1 for l in lines[:i])  # +1 for newline
                fences.append((fence_start, end_pos, fence_lang))
                in_fence = False
            else:
                # Start of fence
                fence_start = sum(len(l) + 1 for l in lines[:i])
                fence_lang = stripped[3:].strip()
                in_fence = True

    return fences

