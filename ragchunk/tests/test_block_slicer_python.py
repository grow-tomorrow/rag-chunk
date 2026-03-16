"""Tests for BlockSlicer Python-specific functionality.

Per plan Step 2: TDD for block slicer with Python-specific tests.
"""

import pytest

from ragchunk.extractors.cst.block_slicer import BlockSlicer


class TestBlockSlicerPython:
    """Test Python-specific block slicing."""
    
    def test_find_line_start(self):
        """Test finding line start."""
        content = "line1\nline2\nline3"
        slicer = BlockSlicer()
        
        # Middle of line
        assert slicer.find_line_start(content, 8) == 6
        # Start of line
        assert slicer.find_line_start(content, 6) == 6
        # Beginning of content
        assert slicer.find_line_start(content, 0) == 0
    
    def test_find_line_end(self):
        """Test finding line end."""
        content = "line1\nline2\nline3"
        slicer = BlockSlicer()
        
        # Middle of line
        assert slicer.find_line_end(content, 2) == 5
        # End of line
        assert slicer.find_line_end(content, 5) == 5
        # Last line
        assert slicer.find_line_end(content, 12) == len(content)
    
    def test_line_indent(self):
        """Test indentation calculation."""
        content = "    def foo():\n        pass"
        slicer = BlockSlicer()
        
        assert slicer.line_indent(content, 0) == 4
        assert slicer.line_indent(content, 15) == 8
    
    def test_python_find_decorator_stack_start_single(self):
        """Test finding start of single decorator."""
        content = "@decorator\ndef foo():\n    pass"
        slicer = BlockSlicer()
        
        decorator_pos = content.find("@decorator")
        start = slicer.python_find_decorator_stack_start(content, decorator_pos)
        assert start == decorator_pos
    
    def test_python_find_decorator_stack_start_multiple(self):
        """Test finding start of decorator stack."""
        content = "@decorator1\n@decorator2\n@decorator3\ndef foo():\n    pass"
        slicer = BlockSlicer()
        
        decorator3_pos = content.find("@decorator3")
        start = slicer.python_find_decorator_stack_start(content, decorator3_pos)
        assert start == content.find("@decorator1")
    
    def test_python_find_decorator_stack_start_with_blank_lines(self):
        """Test decorator stack with blank lines between."""
        content = "@decorator1\n\n@decorator2\ndef foo():\n    pass"
        slicer = BlockSlicer()
        
        decorator2_pos = content.find("@decorator2")
        start = slicer.python_find_decorator_stack_start(content, decorator2_pos)
        # Should stop at blank line, so decorator2 is the start
        assert start == decorator2_pos
    
    def test_python_find_def_or_class_after(self):
        """Test finding def or class after position."""
        content = "some text\ndef foo():\n    pass"
        slicer = BlockSlicer()
        
        pos = content.find("some")
        result = slicer.python_find_def_or_class_after(content, pos)
        assert result is not None
        def_pos, def_type = result
        assert def_type == "def"
        assert content[def_pos:def_pos+3] == "def"
    
    def test_python_find_def_or_class_after_async(self):
        """Test finding async def."""
        content = "some text\nasync def foo():\n    pass"
        slicer = BlockSlicer()
        
        pos = content.find("some")
        result = slicer.python_find_def_or_class_after(content, pos)
        assert result is not None
        def_pos, def_type = result
        assert def_type == "def"
        assert "async def" in content[def_pos:def_pos+20]
    
    def test_python_find_def_or_class_after_class(self):
        """Test finding class."""
        content = "some text\nclass Foo:\n    pass"
        slicer = BlockSlicer()
        
        pos = content.find("some")
        result = slicer.python_find_def_or_class_after(content, pos)
        assert result is not None
        class_pos, class_type = result
        assert class_type == "class"
        assert content[class_pos:class_pos+5] == "class"
    
    def test_python_find_block_end_by_indent_simple(self):
        """Test finding block end by indentation."""
        content = "def foo():\n    pass\n    return\nnext_line"
        slicer = BlockSlicer()
        
        def_pos = content.find("def")
        block_end = slicer.python_find_block_end_by_indent(content, def_pos)
        assert block_end == content.find("next_line")
    
    def test_python_find_block_end_by_indent_nested(self):
        """Test finding block end with nested blocks."""
        content = "def foo():\n    if True:\n        pass\n    return\nnext_line"
        slicer = BlockSlicer()
        
        def_pos = content.find("def")
        block_end = slicer.python_find_block_end_by_indent(content, def_pos)
        assert block_end == content.find("next_line")
    
    def test_python_find_block_end_by_indent_triple_quotes(self):
        """Test block end with triple-quoted strings."""
        content = 'def foo():\n    """docstring"""\n    pass\nnext_line'
        slicer = BlockSlicer()
        
        def_pos = content.find("def")
        block_end = slicer.python_find_block_end_by_indent(content, def_pos)
        assert block_end == content.find("next_line")
    
    def test_python_find_block_end_by_indent_triple_quotes_multiline(self):
        """Test block end with multiline triple-quoted strings."""
        content = 'def foo():\n    """docstring\n    more text"""\n    pass\nnext_line'
        slicer = BlockSlicer()
        
        def_pos = content.find("def")
        block_end = slicer.python_find_block_end_by_indent(content, def_pos)
        assert block_end == content.find("next_line")
    
    def test_python_find_block_end_by_indent_escaped_quotes(self):
        """Test block end with escaped quotes."""
        content = 'def foo():\n    text = "escaped \\"quote\\""\n    pass\nnext_line'
        slicer = BlockSlicer()
        
        def_pos = content.find("def")
        block_end = slicer.python_find_block_end_by_indent(content, def_pos)
        assert block_end == content.find("next_line")
    
    def test_python_find_block_end_by_indent_multiline_string_fake_dedent(self):
        """Test block end with multiline string that appears to dedent."""
        content = 'def foo():\n    text = """\n    This looks dedented\n    but is still in string\n    """\n    pass\nnext_line'
        slicer = BlockSlicer()
        
        def_pos = content.find("def")
        block_end = slicer.python_find_block_end_by_indent(content, def_pos)
        # Should correctly identify block end despite fake dedent in string
        assert block_end == content.find("next_line")
    
    def test_python_find_block_end_by_indent_blank_lines(self):
        """Test block end with blank lines."""
        content = "def foo():\n    pass\n\n    return\nnext_line"
        slicer = BlockSlicer()
        
        def_pos = content.find("def")
        block_end = slicer.python_find_block_end_by_indent(content, def_pos)
        assert block_end == content.find("next_line")
    
    def test_python_find_block_end_by_indent_docstring(self):
        """Test block end with docstring."""
        content = 'def foo():\n    """This is a docstring."""\n    pass\nnext_line'
        slicer = BlockSlicer()
        
        def_pos = content.find("def")
        block_end = slicer.python_find_block_end_by_indent(content, def_pos)
        assert block_end == content.find("next_line")
    
    def test_python_find_block_end_by_indent_nested_defs(self):
        """Test block end with nested defs/classes."""
        content = "def outer():\n    def inner():\n        pass\n    return\nnext_line"
        slicer = BlockSlicer()
        
        outer_pos = content.find("def outer")
        block_end = slicer.python_find_block_end_by_indent(content, outer_pos)
        assert block_end == content.find("next_line")
        
        inner_pos = content.find("def inner")
        inner_block_end = slicer.python_find_block_end_by_indent(content, inner_pos)
        assert inner_block_end == content.find("    return")

