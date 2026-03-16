"""Pathological tests for BlockSlicer.

These tests intentionally try to break the slicer with edge cases:
- Python triple-quote docstrings with misleading indentation
- Brace slicer ignoring braces in comments and strings
"""

import pytest

from ragchunk.extractors.cst.block_slicer import BlockSlicer


class TestBlockSlicerPathological:
    """Test pathological edge cases for block slicing."""
    
    def test_python_triple_quote_with_fake_dedent(self):
        """Test that triple-quoted docstrings with fake dedented code don't break block detection."""
        content = '''def my_function():
    """
    This docstring contains fake code that looks dedented:
    
    def fake_function():
        class FakeClass:
            pass
    
    But it's all inside the docstring.
    """
    # Real code here
    return True

next_function()
'''
        slicer = BlockSlicer()
        def_pos = content.find("def my_function")
        block_end = slicer.python_find_block_end_by_indent(content, def_pos)
        
        # Should correctly identify block end despite fake dedent in docstring
        assert block_end == content.find("next_function")
    
    def test_python_triple_quote_nested_quotes(self):
        """Test triple-quoted strings with nested quotes."""
        content = '''def my_function():
    """Docstring with nested triple quotes:
    """
    Inner triple quote
    """
    """
    return True

next_function()
'''
        slicer = BlockSlicer()
        def_pos = content.find("def my_function")
        block_end = slicer.python_find_block_end_by_indent(content, def_pos)
        
        # Should correctly handle nested triple quotes
        assert block_end == content.find("next_function")
    
    def test_python_triple_quote_with_string_literal_def(self):
        """Test triple-quoted docstring containing string literal with 'def'."""
        content = '''def my_function():
    """Docstring with string literal: "def example(): pass"
    """
    return True

next_function()
'''
        slicer = BlockSlicer()
        def_pos = content.find("def my_function")
        block_end = slicer.python_find_block_end_by_indent(content, def_pos)
        
        # Should not be confused by 'def' inside string literal
        assert block_end == content.find("next_function")
    
    def test_brace_slicer_ignores_block_comment_braces(self):
        """Test that brace slicer ignores braces inside block comments."""
        content = '''export class MyClass {
  /* This comment has { braces } inside */
  method() {
    return {};
  }
}

next_class()
'''
        slicer = BlockSlicer()
        class_pos = content.find("export class")
        # Find the opening brace
        brace_pos = content.find("{", class_pos)
        block_end = slicer.brace_find_block_end(content, brace_pos)
        
        # Should correctly find the closing brace, ignoring braces in comments
        # Verify that the content between block_end and next_class is just whitespace
        assert content[block_end:content.find("next_class")].strip() == ""
    
    def test_brace_slicer_ignores_line_comment_braces(self):
        """Test that brace slicer ignores braces inside line comments."""
        content = '''export class MyClass {
  // This comment has { braces } inside
  method() {
    return {};
  }
}

next_class()
'''
        slicer = BlockSlicer()
        class_pos = content.find("export class")
        brace_pos = content.find("{", class_pos)
        block_end = slicer.brace_find_block_end(content, brace_pos)
        
        # Should correctly find the closing brace, ignoring braces in comments
        assert content[block_end:content.find("next_class")].strip() == ""
    
    def test_brace_slicer_ignores_template_string_braces(self):
        """Test that brace slicer ignores braces inside template strings."""
        content = '''export class MyClass {
  method() {
    const msg = `Template with ${JSON.stringify({ nested: { value: 1 } })}`;
    return {};
  }
}

next_class()
'''
        slicer = BlockSlicer()
        class_pos = content.find("export class")
        brace_pos = content.find("{", class_pos)
        block_end = slicer.brace_find_block_end(content, brace_pos)
        
        # Should correctly find the closing brace, ignoring braces in template strings
        assert content[block_end:content.find("next_class")].strip() == ""
    
    def test_brace_slicer_ignores_string_literal_braces(self):
        """Test that brace slicer ignores braces inside string literals."""
        content = '''export class MyClass {
  method() {
    const code = "function test() { return { value: 1 }; }";
    return {};
  }
}

next_class()
'''
        slicer = BlockSlicer()
        class_pos = content.find("export class")
        brace_pos = content.find("{", class_pos)
        block_end = slicer.brace_find_block_end(content, brace_pos)
        
        # Should correctly find the closing brace, ignoring braces in strings
        assert content[block_end:content.find("next_class")].strip() == ""
    
    def test_brace_slicer_complex_nested_comments_and_strings(self):
        """Test brace slicer with complex nested comments and strings."""
        content = '''export class MyClass {
  /* Block comment with { braces } */
  method() {
    // Line comment with { braces }
    const template = `Template ${JSON.stringify({ nested: { value: 1 } })}`;
    const string = "String with { braces }";
    return {};
  }
  /* Another comment */
}

next_class()
'''
        slicer = BlockSlicer()
        class_pos = content.find("export class")
        brace_pos = content.find("{", class_pos)
        block_end = slicer.brace_find_block_end(content, brace_pos)
        
        # Should correctly handle all nested cases
        assert content[block_end:content.find("next_class")].strip() == ""
    
    def test_find_exported_class_after_decorator_with_comments(self):
        """Test finding exported class after decorator when comments are present."""
        content = '''// Some comment
@Controller('users')
// Another comment
export class UserController {
  method() {}
}

next_class()
'''
        slicer = BlockSlicer()
        decorator_pos = content.find("@Controller")
        result = slicer.find_exported_class_after_decorator(content, decorator_pos)
        
        assert result is not None
        class_start, class_end = result
        # class_start may include leading whitespace, so check for "export" in the content
        assert "export" in content[class_start:class_start+20]
        assert content[class_end:content.find("next_class")].strip() == ""
    
    def test_find_exported_class_after_decorator_multiple_decorators(self):
        """Test finding exported class after multiple decorators."""
        content = '''@Injectable()
@Controller('users')
export class UserController {
  method() {}
}

next_class()
'''
        slicer = BlockSlicer()
        decorator_pos = content.find("@Injectable")
        result = slicer.find_exported_class_after_decorator(content, decorator_pos)
        
        assert result is not None
        class_start, class_end = result
        # class_start may include leading whitespace, so check for "export" in the content
        assert "export" in content[class_start:class_start+20]
        assert content[class_end:content.find("next_class")].strip() == ""

    def test_find_exported_class_after_decorator_with_decorator_in_string(self):
        """Test finding exported class when a 'decorator' appears in a string above."""
        content = '''const str = "@Controller inside string";
@Controller('users')
export class UserController {
  method() {}
}

next_class()
'''
        slicer = BlockSlicer()
        # Find the REAL decorator, which is the second occurrence
        # In a real scenario, the regex in SpecRunner finds the match positions.
        # Here we simulate that by finding the second occurrence.
        first_occurrence = content.find("@Controller")
        real_decorator_pos = content.find("@Controller", first_occurrence + 1)
        
        result = slicer.find_exported_class_after_decorator(content, real_decorator_pos)
        
        assert result is not None
        class_start, class_end = result
        assert "export" in content[class_start:class_start+20]
        assert content[class_end:content.find("next_class")].strip() == ""
