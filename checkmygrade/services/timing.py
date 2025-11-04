from __future__ import annotations
from contextlib import contextmanager
from time import perf_counter
from typing import Callable, Generator, Tuple, TypeVar
T = TypeVar('T')

@contextmanager
def timeit(label: str) -> Generator[None, None, None]:
    start = perf_counter()
    try:
        yield
    finally:
        elapsed = (perf_counter() - start) * 1000
        print(f'{label} took {elapsed:.2f} ms')

def timed_call(label: str, func: Callable[..., T], *args, **kwargs) -> Tuple[T, float]:
    start = perf_counter()
    result = func(*args, **kwargs)
    elapsed = (perf_counter() - start) * 1000
    return (result, elapsed)
