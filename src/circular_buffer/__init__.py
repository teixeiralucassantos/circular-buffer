"""A fixed-size ring buffer with configurable overwrite-on-full behavior."""

from .buffer import BufferFullError, CircularBuffer

__version__ = "0.1.0"

__all__ = ["BufferFullError", "CircularBuffer"]
