from __future__ import annotations

import functools
import time
from collections.abc import Awaitable, Callable
from typing import Any


def timed_async(func: Callable[..., Awaitable[Any]]) -> Callable[..., Awaitable[Any]]:
    @functools.wraps(func)
    async def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        result = await func(*args, **kwargs)
        elapsed_ms = (time.perf_counter() - start) * 1000
        setattr(wrapper, "last_elapsed_ms", elapsed_ms)
        return result

    return wrapper


def bounded(min_value: float, max_value: float) -> Callable[[Callable[..., float]], Callable[..., float]]:
    def decorator(func: Callable[..., float]) -> Callable[..., float]:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> float:
            value = func(*args, **kwargs)
            return max(min_value, min(max_value, value))

        return wrapper

    return decorator
