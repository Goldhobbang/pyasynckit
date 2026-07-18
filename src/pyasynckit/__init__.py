"""Zero-dependency async and concurrency utilities for Python 3.8+.

Licensed under the MIT License. See the project ``LICENSE`` file for the
full text.
"""

# SPDX-License-Identifier: MIT

from .retry import Retry

__all__ = ["Retry"]

__version__ = "0.1.1"
