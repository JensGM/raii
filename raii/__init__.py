import asyncio
import contextlib
import contextvars
import functools
import inspect
from typing import Any
from typing import AsyncContextManager
from typing import Callable
from typing import ContextManager
from typing import TypeVar


T = TypeVar('T')
_STACK = contextvars.ContextVar('stack')


def exit_stack() -> contextlib.ExitStack:
    return _STACK.get()


def enter_context(context_manager: ContextManager[T]) -> T:
    stack: contextlib.ExitStack = _STACK.get()
    return stack.enter_context(context_manager)


def exit_callback(
    callback: Callable[..., Any],
    *args: Any,
    **kwds: Any,
) -> Callable[..., Any]:
    stack: contextlib.ExitStack = _STACK.get()
    return stack.callback(callback, *args, **kwds)


async def enter_async_context(context_manager: AsyncContextManager[T]) -> T:
    stack: contextlib.AsyncExitStack = _STACK.get()
    return await stack.enter_async_context(context_manager)


def with_exit_stack(fn):
    """
    A decorator that wraps the functions context in an ExitStack.

    Functions in python can have four flavors:
    - Normal functions
    - Generator functions
    - Async functions
    - Async generator functions

    Examples
    >>> --------
    >>> from raii import with_exit_stack
    >>> from raii import enter_context
    >>> @with_exit_stack
    >>> def my_function(...):
    >>>     resource = enter_context(my_context_manager())
    >>>     ...
    >>>     return result
    """
    if inspect.isgeneratorfunction(fn):
        @functools.wraps(fn)
        def gen_wrapper(*args, **kwargs):
            ctx = contextvars.copy_context()
            with contextlib.ExitStack() as stack:
                ctx.run(_STACK.set, stack)
                gen = ctx.run(fn, *args, **kwargs)
                while True:
                    try:
                        yield ctx.run(next, gen)
                    except StopIteration as result:
                        return result.value
        return gen_wrapper

    if inspect.isasyncgenfunction(fn):
        @functools.wraps(fn)
        async def agen_wrapper(*args, **kwargs):
            ctx = contextvars.copy_context()
            async with contextlib.AsyncExitStack() as stack:
                ctx.run(_STACK.set, stack)
                agen = ctx.run(fn, *args, **kwargs)
                loop = asyncio.get_running_loop()
                while True:
                    try:
                        yield await loop.create_task(
                            anext(agen),
                            context=ctx,
                        )
                    except StopAsyncIteration:
                        break
        return agen_wrapper

    if inspect.iscoroutinefunction(fn):
        @functools.wraps(fn)
        async def async_wrapper(*args, **kwargs):
            ctx = contextvars.copy_context()
            def run_in_current_loop():
                loop = asyncio.get_running_loop()
                return loop.create_task(fn(*args, **kwargs), context=ctx)
            async with contextlib.AsyncExitStack() as stack:
                ctx.run(_STACK.set, stack)
                return await ctx.run(run_in_current_loop)
        return async_wrapper

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        ctx = contextvars.copy_context()
        with contextlib.ExitStack() as stack:
            ctx.run(_STACK.set, stack)
            return ctx.run(fn, *args, **kwargs)
    return wrapper


__all__ = [
    'exit_stack',
    'enter_context',
    'exit_callback',
    'enter_async_context',
    'with_exit_stack',
]
