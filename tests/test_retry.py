"""Tests for :mod:`pyasynckit.retry`."""

import asyncio
from typing import Any, List

import pytest

from pyasynckit import Retry


async def test_returns_successful_result_without_retry() -> None:
    async def operation(value: int) -> int:
        return value * 2

    assert await Retry()(operation, 21) == 42


async def test_retries_until_success_and_uses_exponential_delays() -> None:
    attempts = 0
    delays = []

    async def operation() -> str:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise OSError("temporary failure")
        return "ok"

    async def record_sleep(delay: float) -> None:
        delays.append(delay)

    retry = Retry(times=3, delay=0.5, sleep=record_sleep)
    assert await retry(operation) == "ok"
    assert attempts == 3
    assert delays == [0.5, 1.0]


@pytest.mark.parametrize(
    ("backoff", "expected"),
    [("constant", [2.0, 2.0]), ("linear", [2.0, 4.0])],
)
async def test_supports_other_backoff_strategies(backoff: str, expected: List[float]) -> None:
    delays = []
    attempts = 0

    async def operation() -> None:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise RuntimeError("retry")

    async def record_sleep(delay: float) -> None:
        delays.append(delay)

    await Retry(times=3, delay=2, backoff=backoff, sleep=record_sleep)(operation)
    assert delays == expected


async def test_caps_delay_and_applies_deterministic_jitter() -> None:
    delays = []
    attempts = 0

    async def operation() -> None:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise RuntimeError("retry")

    async def record_sleep(delay: float) -> None:
        delays.append(delay)

    await Retry(
        times=3, delay=2, max_delay=3, jitter=True, random_fn=lambda: 0.5, sleep=record_sleep
    )(operation)
    assert delays == [1.0, 1.5]


async def test_proportional_jitter_and_zero_delay_do_not_sleep() -> None:
    delays = []
    attempts = 0

    async def operation() -> None:
        nonlocal attempts
        attempts += 1
        if attempts < 2:
            raise RuntimeError("retry")

    async def record_sleep(delay: float) -> None:
        delays.append(delay)

    await Retry(times=2, delay=10, jitter=0.2, random_fn=lambda: 1.0, sleep=record_sleep)(operation)
    assert delays == [12.0]

    await Retry(times=2, sleep=record_sleep)(operation)
    assert delays == [12.0]


async def test_reraises_final_and_non_retryable_exceptions() -> None:
    async def always_fails() -> None:
        raise ValueError("final")

    with pytest.raises(ValueError, match="final"):
        await Retry(times=2)(always_fails)

    with pytest.raises(ValueError, match="final"):
        await Retry(times=2, exceptions=(OSError,))(always_fails)


async def test_does_not_retry_cancellation() -> None:
    calls = 0

    async def cancelled() -> None:
        nonlocal calls
        calls += 1
        raise asyncio.CancelledError()

    with pytest.raises(asyncio.CancelledError):
        await Retry(times=3)(cancelled)
    assert calls == 1


async def test_retries_synchronous_callable_failure() -> None:
    calls = 0

    def operation() -> object:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise OSError("before coroutine")

        async def result() -> str:
            return "ok"

        return result()

    assert await Retry(times=2)(operation) == "ok"  # type: ignore[arg-type]


async def test_reraises_final_synchronous_failure_and_propagates_cancellation() -> None:
    def final_failure() -> None:
        raise ValueError("final synchronous failure")

    with pytest.raises(ValueError, match="final synchronous failure"):
        await Retry(times=1)(final_failure)  # type: ignore[arg-type]

    def cancelled() -> None:
        raise asyncio.CancelledError()

    with pytest.raises(asyncio.CancelledError):
        await Retry(times=3)(cancelled)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "kwargs",
    [
        {"times": 0},
        {"times": True},
        {"delay": -1},
        {"delay": True},
        {"delay": float("inf")},
        {"backoff": "unknown"},
        {"backoff": []},
        {"max_delay": -1},
        {"max_delay": float("nan")},
        {"jitter": 2.0},
        {"jitter": 1},
        {"exceptions": ()},
        {"exceptions": (ValueError, "not a type")},
    ],
)
def test_rejects_invalid_configuration(kwargs: Any) -> None:
    with pytest.raises(ValueError):
        Retry(**kwargs)


def test_rejects_non_callable_injected_dependencies() -> None:
    with pytest.raises(TypeError, match="sleep"):
        Retry(sleep=None)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="random_fn"):
        Retry(random_fn=None)  # type: ignore[arg-type]


async def test_rejects_invalid_callable_and_random_value() -> None:
    with pytest.raises(TypeError, match="async callable"):
        await Retry()(None)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="awaitable"):
        await Retry()(lambda: "not async")  # type: ignore[arg-type]

    async def fails_once() -> None:
        raise ValueError()

    with pytest.raises(ValueError, match="random_fn"):
        await Retry(times=2, delay=1, jitter=True, random_fn=lambda: 2)(fails_once)


async def test_async_context_manager_returns_policy_and_never_suppresses() -> None:
    async with Retry(times=1) as retry:
        assert isinstance(retry, Retry)

    with pytest.raises(RuntimeError, match="body"):
        async with Retry():
            raise RuntimeError("body")
