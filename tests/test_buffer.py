import random
from collections import deque

import pytest

from circular_buffer.buffer import BufferFullError, CircularBuffer


class TestBasics:
    def test_push_and_pop_single_item(self):
        buf = CircularBuffer(3)
        buf.push("a")
        assert buf.pop() == "a"

    def test_fifo_order(self):
        buf = CircularBuffer(5)
        for item in ["a", "b", "c"]:
            buf.push(item)
        assert [buf.pop(), buf.pop(), buf.pop()] == ["a", "b", "c"]

    def test_zero_or_negative_capacity_refused(self):
        with pytest.raises(ValueError):
            CircularBuffer(0)
        with pytest.raises(ValueError):
            CircularBuffer(-1)

    def test_len_tracks_count(self):
        buf = CircularBuffer(5)
        buf.push(1)
        buf.push(2)
        assert len(buf) == 2

    def test_is_empty_and_is_full(self):
        buf = CircularBuffer(2)
        assert buf.is_empty()
        buf.push(1)
        assert not buf.is_empty() and not buf.is_full()
        buf.push(2)
        assert buf.is_full()

    def test_peek_does_not_remove(self):
        buf = CircularBuffer(3)
        buf.push("a")
        assert buf.peek() == "a"
        assert len(buf) == 1

    def test_pop_from_empty_raises(self):
        buf = CircularBuffer(3)
        with pytest.raises(IndexError):
            buf.pop()

    def test_peek_from_empty_raises(self):
        buf = CircularBuffer(3)
        with pytest.raises(IndexError):
            buf.peek()

    def test_clear(self):
        buf = CircularBuffer(3)
        buf.push(1)
        buf.push(2)
        buf.clear()
        assert len(buf) == 0 and buf.is_empty()

    def test_iteration_order_is_oldest_to_newest(self):
        buf = CircularBuffer(5)
        for item in [1, 2, 3]:
            buf.push(item)
        assert list(buf) == [1, 2, 3]


class TestOverwriteMode:
    def test_overwrite_drops_the_oldest_item(self):
        buf = CircularBuffer(3, overwrite=True)
        buf.push(1)
        buf.push(2)
        buf.push(3)
        buf.push(4)  # buffer full, overwrites 1
        assert list(buf) == [2, 3, 4]

    def test_overwrite_keeps_length_at_capacity(self):
        buf = CircularBuffer(3, overwrite=True)
        for i in range(10):
            buf.push(i)
        assert len(buf) == 3

    def test_repeated_overwrites_track_the_correct_oldest_each_time(self):
        buf = CircularBuffer(3, overwrite=True)
        for i in range(10):
            buf.push(i)
        # Only the 3 most recent pushes should remain.
        assert list(buf) == [7, 8, 9]


class TestStrictMode:
    def test_push_on_full_strict_buffer_raises(self):
        buf = CircularBuffer(2, overwrite=False)
        buf.push(1)
        buf.push(2)
        with pytest.raises(BufferFullError):
            buf.push(3)

    def test_rejected_push_does_not_change_the_buffer(self):
        buf = CircularBuffer(2, overwrite=False)
        buf.push(1)
        buf.push(2)
        try:
            buf.push(3)
        except BufferFullError:
            pass
        assert list(buf) == [1, 2]

    def test_popping_then_pushing_works_normally_in_strict_mode(self):
        buf = CircularBuffer(2, overwrite=False)
        buf.push(1)
        buf.push(2)
        buf.pop()
        buf.push(3)  # room freed up by the pop
        assert list(buf) == [2, 3]


class TestCapacityOneEdgeCase:
    def test_push_and_pop_with_capacity_one(self):
        buf = CircularBuffer(1)
        buf.push("a")
        assert list(buf) == ["a"]
        assert buf.pop() == "a"
        assert buf.is_empty()

    def test_overwrite_with_capacity_one_replaces_the_single_slot(self):
        buf = CircularBuffer(1, overwrite=True)
        buf.push("a")
        buf.push("b")
        assert list(buf) == ["b"]


class TestWraparound:
    def test_many_push_pop_cycles_exercise_index_wraparound(self):
        """Pushing and popping far more times than the capacity, in a
        pattern that keeps the buffer near-full, forces the internal
        head/tail indices to wrap around the underlying array many
        times over - exactly the scenario where an off-by-one in the
        modulo arithmetic would eventually show up."""
        buf = CircularBuffer(4)
        reference = deque(maxlen=4)
        for i in range(1000):
            buf.push(i)
            reference.append(i)
            if i % 3 == 0:
                popped = buf.pop()
                expected = reference.popleft()
                assert popped == expected
        assert list(buf) == list(reference)

    def test_head_and_tail_distinguish_empty_from_full_after_wraparound(self):
        """The classic ring-buffer ambiguity this project's explicit
        count field exists to resolve: after enough operations that
        head could coincide with where tail started, the buffer must
        still correctly report empty vs. full rather than confusing
        the two."""
        buf = CircularBuffer(3)
        for _ in range(7):
            buf.push("x")
            buf.pop()
        assert buf.is_empty()
        buf.push("a")
        buf.push("b")
        buf.push("c")
        assert buf.is_full()


class TestFuzzAgainstDeque:
    def test_random_operations_match_a_reference_deque(self):
        rng = random.Random(2026)
        buf = CircularBuffer(5, overwrite=True)
        reference: deque = deque(maxlen=5)
        for _ in range(500):
            if reference and rng.random() < 0.3:
                assert buf.pop() == reference.popleft()
            else:
                value = rng.randint(0, 1000)
                buf.push(value)
                reference.append(value)
            assert list(buf) == list(reference)
            assert len(buf) == len(reference)
