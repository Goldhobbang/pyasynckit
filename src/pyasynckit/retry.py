# SPDX-License-Identifier: MIT
"""Retry failed asynchronous operations with configurable backoff.

The module deliberately relies only on the Python standard library.  A
``Retry`` instance is immutable after construction, so it may safely be shared
by independent coroutines.  It does not catch task cancellation: cancellation
must always be allowed to reach the coroutine that owns the task.
"""

import asyncio
import inspect
import math
import random
import time
from typing import Any, Awaitable, Callable, Optional, Tuple, Type, TypeVar, Union


T = TypeVar("T")
BackoffName = str
ExceptionTypes = Tuple[Type[BaseException], ...]
SleepCallable = Callable[[float], Awaitable[Any]]


class Retry:
    """Execute an async callable again when it raises a retryable exception.

    ``times`` is the maximum number of attempts, including the initial call.
    The final retryable exception is re-raised unchanged, preserving its
    traceback and allowing callers to handle the original failure type.

    Args:
        times: Maximum total attempts. Must be at least one.
        delay: Delay before the second attempt, in seconds. Must be non-negative.
        backoff: ``"constant"``, ``"linear"``, or ``"exponential"``.
        max_delay: Optional upper bound for every calculated delay, in seconds.
        jitter: If ``True``, choose a random delay between zero and the calculated
            delay. A float between zero and one applies symmetric proportional
            jitter instead (for example, ``0.2`` varies a delay by ±20%).
        exceptions: Exception classes that may trigger a retry.
        sleep: Awaitable sleep function, primarily useful for integration tests
            and alternative event-loop integrations.
        random_fn: Function returning a float in the inclusive range [0, 1].
            It is injectable to make jitter deterministic in tests.

    Example:
        .. code-block:: python

            async with Retry(times=3, backoff="exponential", jitter=True) as retry:
                response = await retry(fetch, "https://example.com")

    """

    _BACKOFFS = frozenset(("constant", "linear", "exponential"))

    def __init__(
        self,
        *,
        times: int = 3,
        delay: float = 0.0,
        backoff: BackoffName = "exponential",
        max_delay: Optional[float] = None,
        jitter: Union[bool, float] = False,
        exceptions: ExceptionTypes = (Exception,),
        sleep: SleepCallable = asyncio.sleep,
        random_fn: Callable[[], float] = random.random,
    ) -> None:
        self._validate_options(times, delay, backoff, max_delay, jitter, exceptions, sleep, random_fn)
        self._times = times
        self._delay = float(delay)
        self._backoff = backoff
        self._max_delay = None if max_delay is None else float(max_delay)
        self._jitter = jitter
        self._exceptions = exceptions
        self._sleep = sleep
        self._random_fn = random_fn

    async def __aenter__(self) -> "Retry":
        """Return this retry policy for use in an ``async with`` statement."""
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, traceback: Any) -> bool:
        """Do not suppress exceptions raised by the context body."""
        return False

    async def __call__(self, func: Callable[..., Awaitable[T]], *args: Any, **kwargs: Any) -> T:
        """Run ``func`` according to this retry policy.

        Args:
            func: An async callable. Its return value must be awaitable.
            *args: Positional arguments supplied to ``func``.
            **kwargs: Keyword arguments supplied to ``func``.

        Returns:
            The successful result returned by ``func``.

        Raises:
            TypeError: If ``func`` is not callable or does not return an awaitable.
            BaseException: The original final failure, or a non-retryable failure.
        """
        if not callable(func):
            raise TypeError("func must be an async callable")

        for attempt in range(1, self._times + 1):
            try:
                awaitable = func(*args, **kwargs)
            except asyncio.CancelledError:
                raise
            except self._exceptions:
                if attempt == self._times:
                    raise
                await self._wait(attempt)
                continue

            if not inspect.isawaitable(awaitable):
                raise TypeError("func must return an awaitable")

            try:
                return await awaitable
            except asyncio.CancelledError:
                raise
            except self._exceptions:
                if attempt == self._times:
                    raise
                await self._wait(attempt)

        # The loop either returns or raises. This protects type checkers and
        # guards against accidental changes to the loop above.
        raise RuntimeError("retry loop ended unexpectedly")  # pragma: no cover

    async def _wait(self, failed_attempt: int) -> None:
        delay = self._delay_for(failed_attempt)
        if delay > 0:
            await self._sleep(delay)

    def _delay_for(self, failed_attempt: int) -> float:
        """Calculate a delay after attempt *failed_attempt* (one-based)."""
        if self._backoff == "constant":
            delay = self._delay
        elif self._backoff == "linear":
            delay = self._delay * failed_attempt
        else:
            delay = self._delay * (2 ** (failed_attempt - 1))

        if self._max_delay is not None:
            delay = min(delay, self._max_delay)

        if self._jitter is True:
            delay *= self._random_value()
        elif isinstance(self._jitter, float) and self._jitter > 0:
            # Map [0, 1] to [-1, 1], then apply proportional jitter.
            delay *= 1 + ((self._random_value() * 2 - 1) * self._jitter)
        return max(0.0, delay)

    def _random_value(self) -> float:
        value = self._random_fn()
        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not math.isfinite(value)
            or not 0 <= value <= 1
        ):
            raise ValueError("random_fn must return a number between 0 and 1")
        return float(value)

    @classmethod
    def _validate_options(
        cls,
        times: int,
        delay: float,
        backoff: BackoffName,
        max_delay: Optional[float],
        jitter: Union[bool, float],
        exceptions: ExceptionTypes,
        sleep: SleepCallable,
        random_fn: Callable[[], float],
    ) -> None:
        if isinstance(times, bool) or not isinstance(times, int) or times < 1:
            raise ValueError("times must be an integer greater than or equal to 1")
        if (
            isinstance(delay, bool)
            or not isinstance(delay, (int, float))
            or not math.isfinite(delay)
            or delay < 0
        ):
            raise ValueError("delay must be a non-negative number")
        if not isinstance(backoff, str) or backoff not in cls._BACKOFFS:
            raise ValueError("backoff must be 'constant', 'linear', or 'exponential'")
        if max_delay is not None and (
            isinstance(max_delay, bool)
            or not isinstance(max_delay, (int, float))
            or not math.isfinite(max_delay)
            or max_delay < 0
        ):
            raise ValueError("max_delay must be None or a non-negative number")
        if isinstance(jitter, bool):
            pass
        elif not isinstance(jitter, float) or not 0 <= jitter <= 1:
            raise ValueError("jitter must be a bool or a float between 0 and 1")
        if not isinstance(exceptions, tuple) or not exceptions:
            raise ValueError("exceptions must be a non-empty tuple of exception classes")
        if any(not isinstance(item, type) or not issubclass(item, BaseException) for item in exceptions):
            raise ValueError("exceptions must contain only exception classes")
        if not callable(sleep):
            raise TypeError("sleep must be callable")
        if not callable(random_fn):
            raise TypeError("random_fn must be callable")
