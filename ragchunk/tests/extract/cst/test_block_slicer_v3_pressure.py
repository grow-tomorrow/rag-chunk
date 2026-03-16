"""Pressure tests for BlockSlicer (Spec v3).

This file contains pathological test cases requested during V3 implementation
to ensure robustness of slicing logic, particularly for:
- Stacked decorators
- Async defs
- Triple-quoted strings with misleading indentation
"""

import unittest
from ragchunk.extractors.cst.block_slicer import BlockSlicer

class TestBlockSlicerPressure(unittest.TestCase):
    
    def test_python_pathological_stack_async_dedent(self):
        """
        Test the "perfect storm" scenario:
        - Stacked decorators with arguments
        - async def
        - Triple-quoted docstring containing misleading indentation
        """
        content = '''
# Some preamble
import something

@foo
@bar(arg="value")
@baz(
    complex_arg={
        "key": "value"
    }
)
async def my_complex_function(arg1, arg2):
    """
    This is a docstring that tries to confuse the slicer.
    
    def fake_nested_function():
        return "This looks like code but is not"
        
    class FakeClass:
        pass
        
    """
    # Actual code starts here
    result = await some_async_call()
    
    if result:
        return True
        
    return False

# Next function starts here
def next_function():
    pass
'''
        slicer = BlockSlicer()
        
        # 1. Simulate finding the @foo decorator
        # In Spec v3, we often match on a decorator.
        match_pos = content.find("@foo")
        
        # 2. Expand to next def/class
        # This tests `python_expand_to_def_or_class_from`
        res = slicer.python_expand_to_def_or_class_from(content, match_pos)
        self.assertIsNotNone(res)
        
        stack_start, def_start, def_end = res
        
        # Verify stack start
        self.assertEqual(stack_start, match_pos)
        
        # Verify def start (should be 'async def ...')
        def_line_start = slicer.find_line_start(content, def_start)
        def_line = content[def_line_start:content.find("\n", def_line_start)].strip()
        self.assertTrue(def_line.startswith("async def my_complex_function"))
        
        # Verify def end
        # The block should end before 'def next_function()'
        # 'return False' is the last line of the block.
        # The block should definitely contain 'return False'
        block_content = content[stack_start:def_end]
        self.assertIn('return False', block_content)
        
        # And it should NOT contain the next function definition
        self.assertNotIn('def next_function', block_content)
        
        # Also verify that the docstring was included in the block
        self.assertIn('def fake_nested_function():', block_content)
        self.assertIn('class FakeClass:', block_content)

    def test_python_comments_in_decorator_stack(self):
        """Test decorator stack with comments interspersed."""
        content = '''
@first
# comment between
@second
def func():
    pass
'''
        slicer = BlockSlicer()
        match_pos = content.find("@second")
        
        # Should find @first as the start
        stack_start = slicer.python_find_decorator_stack_start(content, match_pos, allow_comments_between=True)
        self.assertEqual(stack_start, content.find("@first"))
        
        # Test disabling comments (should only go back to @second)
        stack_start_strict = slicer.python_find_decorator_stack_start(content, match_pos, allow_comments_between=False)
        self.assertEqual(stack_start_strict, content.find("@second"))

if __name__ == '__main__':
    unittest.main()

