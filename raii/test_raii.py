from raii import enter_context
from raii import exit_callback
from raii import exit_stack
from raii import with_exit_stack
import asyncio
import contextlib
import pytest


@contextlib.contextmanager
def context_manager():
    obj = {'value': 0}
    yield obj
    obj['value'] = 1


def test_with_exit_stack_get_stack():
    found_stack = None
    returned_stack = None

    @with_exit_stack
    def test():
        from raii import _STACK
        nonlocal found_stack
        nonlocal returned_stack
        found_stack = _STACK.get()
        returned_stack = exit_stack()
        return True
    assert test()
    assert found_stack is not None
    assert returned_stack is not None
    assert found_stack is returned_stack


def test_with_exit_stack_plain():
    value = None
    @with_exit_stack
    def test():
        nonlocal value
        value = enter_context(context_manager())  # type: ignore
        assert value['value'] == 0
        return True
    assert test()
    assert value['value'] == 1  # type: ignore


def test_with_exit_stack_exit_callback():
    value = None

    def set_value(val):
        nonlocal value
        value = val

    @with_exit_stack
    def test():
        exit_callback(set_value, 1)
        assert value is None
        return True

    assert test()
    assert value == 1  # type: ignore


def test_with_exit_stack_generator():
    value = None
    @with_exit_stack
    def test():
        nonlocal value
        value = enter_context(context_manager())  # type: ignore
        assert value['value'] == 0
        yield True
    assert list(test())[0]
    assert value['value'] == 1  # type: ignore


def test_with_exit_stack_async():
    value = None
    @with_exit_stack
    async def test():
        nonlocal value
        value = enter_context(context_manager())  # type: ignore
        assert value['value'] == 0
        return True
    assert asyncio.run(test())
    assert value['value'] == 1  # type: ignore


@pytest.mark.skip("Not implemented yet")
def test_with_exit_stack_async_generator():
    value = None
    @with_exit_stack
    async def test():
        nonlocal value
        value = enter_context(context_manager())  # type: ignore
        assert value['value'] == 0
        yield True

    async def gather():
        return [i async for i in test()]
    assert list(asyncio.run(gather()))[0]
    assert value['value'] == 1  # type: ignore
