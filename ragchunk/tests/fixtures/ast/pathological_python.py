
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

