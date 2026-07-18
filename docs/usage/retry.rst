Using ``Retry``
==============

The :class:`~pyasynckit.retry.Retry` policy re-runs an async callable when it
raises a retryable exception, with a configurable backoff between attempts.
This page walks through the common usage patterns.

Basic policy
------------

``times`` is the **total** number of attempts, including the first call.
A policy with ``times=4`` runs the operation at most four times.

.. code-block:: python

   from pyasynckit import Retry

   retry = Retry(times=4, delay=0.25, backoff="linear")
   result = await retry(operation, arg1, keyword="value")

Backoff strategies
------------------

``backoff`` accepts ``"constant"``, ``"linear"``, or ``"exponential"``
(default). The first delay is always ``delay``; subsequent delays grow
according to the chosen strategy.

For exponential policies, use ``max_delay`` to cap the calculated delay:

.. code-block:: python

   retry = Retry(times=5, delay=1.0, backoff="exponential", max_delay=10.0)

Jitter
------

When many workers retry the same dependency, identical delays cause a
retry spike. Enable jitter to spread retries over time:

.. code-block:: python

   # Full jitter: a random value from 0 to the calculated delay.
   retry = Retry(times=3, delay=1.0, jitter=True)

   # Proportional jitter: vary the calculated delay by at most +/-20%.
   retry = Retry(times=3, delay=1.0, jitter=0.2)

Narrow the retry set
--------------------

By default, ``Retry`` catches subclasses of ``Exception``. Narrow the
tuple to limit retries to specific transient failures:

.. code-block:: python

   from pyasynckit import Retry

   retry = Retry(
       times=3,
       delay=0.2,
       exceptions=(ConnectionError, TimeoutError),
   )

Cancellation always propagates
------------------------------

``asyncio.CancelledError`` always escapes immediately, even when a
broad exception tuple is configured. This preserves task cancellation,
graceful shutdown, and timeout ownership.

Async context manager
---------------------

The same policy can be used as an async context manager for symmetry
with other pyasynckit primitives:

.. code-block:: python

   async with Retry(times=3, backoff="exponential", jitter=True) as retry:
       response = await retry(fetch, "https://example.com")