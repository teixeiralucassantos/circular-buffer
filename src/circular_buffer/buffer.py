"""A fixed-size ring buffer over a pre-allocated list, with an
explicit ``_count`` field tracking how many slots are actually in use.

That explicit count, not just comparing head and tail indices, is
what resolves the classic ring-buffer ambiguity: when ``head == tail``,
is the buffer empty or completely full? Both are possible with the
same pair of indices, so without a separate counter there is no way to
tell them apart at all.
"""

from __future__ import annotations

from typing import Any, Iterator

__all__ = ["BufferFullError", "CircularBuffer"]


class BufferFullError(RuntimeError):
    pass


class CircularBuffer:
    def __init__(self, capacity: int, overwrite: bool = True) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity = capacity
        self._overwrite = overwrite
        self._data: list[Any] = [None] * capacity
        self._head = 0  # index of the oldest element
        self._count = 0

    def __len__(self) -> int:
        return self._count

    @property
    def capacity(self) -> int:
        return self._capacity

    def is_empty(self) -> bool:
        return self._count == 0

    def is_full(self) -> bool:
        return self._count == self._capacity

    def push(self, value: Any) -> None:
        if self.is_full():
            if not self._overwrite:
                raise BufferFullError(
                    f"buffer is full (capacity {self._capacity}) and overwrite is disabled"
                )
            # Dropping the oldest element and advancing head is what
            # "overwrite" actually means - without moving head forward
            # here, the dropped slot would still be treated as the
            # logical oldest element on the next read.
            self._head = (self._head + 1) % self._capacity
            self._count -= 1

        tail = (self._head + self._count) % self._capacity
        self._data[tail] = value
        self._count += 1

    def pop(self) -> Any:
        if self.is_empty():
            raise IndexError("pop from an empty buffer")
        value = self._data[self._head]
        self._data[self._head] = None  # drop the reference, not strictly required for correctness
        self._head = (self._head + 1) % self._capacity
        self._count -= 1
        return value

    def peek(self) -> Any:
        if self.is_empty():
            raise IndexError("peek from an empty buffer")
        return self._data[self._head]

    def clear(self) -> None:
        self._data = [None] * self._capacity
        self._head = 0
        self._count = 0

    def __iter__(self) -> Iterator[Any]:
        # Oldest to newest, regardless of where in the underlying list
        # the data physically wrapped around to.
        for offset in range(self._count):
            yield self._data[(self._head + offset) % self._capacity]

    def to_list(self) -> list[Any]:
        return list(self)

    def __repr__(self) -> str:
        return f"CircularBuffer({self.to_list()!r}, capacity={self._capacity})"
