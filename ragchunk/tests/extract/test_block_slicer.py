"""Tests for shared block slicer."""

import pytest

from ragchunk.extract.cst.block_slicer import BlockSlicer


def test_python_find_block_end_by_indent():
    """Test Python block end detection by indentation."""
    slicer = BlockSlicer()
    
    content = """def my_function():
    x = 1
    y = 2
    return x + y

next_function()
"""
    start_pos = content.find("def my_function")
    base_indent = slicer.line_indent(content, slicer.find_line_start(content, start_pos))
    end_pos = slicer.python_find_block_end_by_indent(content, start_pos, base_indent)
    
    # Should end after the return statement, before next_function
    assert "return x + y" in content[start_pos:end_pos]
    assert "next_function" not in content[start_pos:end_pos]


def test_python_triple_quoted_strings():
    """Test that triple-quoted strings don't break block detection."""
    slicer = BlockSlicer()
    
    content = '''def my_function():
    """This is a docstring
    with multiple lines"""
    x = 1
    return x

next_function()
'''
    start_pos = content.find("def my_function")
    base_indent = slicer.line_indent(content, slicer.find_line_start(content, start_pos))
    end_pos = slicer.python_find_block_end_by_indent(content, start_pos, base_indent)
    
    # Should include the docstring and return, but not next_function
    assert '"""This is a docstring' in content[start_pos:end_pos]
    assert "return x" in content[start_pos:end_pos]
    assert "next_function" not in content[start_pos:end_pos]


def test_python_decorator_stack():
    """Test decorator stack detection."""
    slicer = BlockSlicer()
    
    content = """@decorator1
@decorator2
def my_function():
    return True
"""
    decorator_pos = content.find("@decorator2")
    stack_start = slicer.python_find_decorator_stack_start(content, decorator_pos)
    
    # Should find start of first decorator
    assert stack_start == content.find("@decorator1")


def test_brace_find_block_end():
    """Test brace-based block detection."""
    slicer = BlockSlicer()
    
    content = """class MyClass {
    public void method() {
        int x = 1;
    }
}

next_class {
"""
    start_pos = content.find("class MyClass")
    end_pos = slicer.brace_find_block_end(content, start_pos)
    
    # Should end after closing brace of class
    assert "class MyClass" in content[start_pos:end_pos]
    assert "next_class" not in content[start_pos:end_pos]


def test_brace_find_block_end_with_strings():
    """Test brace detection handles strings correctly."""
    slicer = BlockSlicer()
    
    content = '''class MyClass {
    String text = "This { is not a brace }";
    int x = 1;
}

next_class {
'''
    start_pos = content.find("class MyClass")
    end_pos = slicer.brace_find_block_end(content, start_pos)
    
    # Should include the string with braces, but end before next_class
    assert '"This { is not a brace }"' in content[start_pos:end_pos]
    assert "next_class" not in content[start_pos:end_pos]


def test_paren_block_end():
    """Test parenthesis block detection."""
    slicer = BlockSlicer()
    
    content = """function call(
    arg1,
    arg2
) {
    return true;
}
"""
    start_pos = content.find("function call")
    end_pos = slicer.find_paren_block_end(content, start_pos)
    
    # Should find end of paren block
    assert end_pos > start_pos
    assert content[end_pos - 1] == ")"

