# circular-buffer

A fixed-size ring buffer over a pre-allocated list, with two
configurable behaviors for what happens when it's full: silently
overwrite the oldest item, or raise and apply backpressure.

## Decisions worth knowing

- **An explicit `_count` field, not just comparing head and tail
  indices**, is what tells empty and full apart. With only head/tail
  indices, `head == tail` is genuinely ambiguous - it happens both when
  the buffer is completely empty and when it's completely full,
  depending on history the indices alone don't capture. Tracking the
  count directly removes the ambiguity, and this is checked directly
  by a test that drives the buffer through several full push/pop
  cycles (so head and tail definitely coincide with their own earlier
  positions) and confirms empty vs. full are still reported correctly
  afterward.
- **Overwrite mode explicitly advances `head` before adding the new
  item**, not just overwriting the oldest slot's value in place - the
  "oldest" logical element genuinely changes (the one being dropped is
  no longer the oldest; the next one back now is), and failing to move
  head would leave the buffer reporting the just-dropped slot as still
  logically present.
- **Correctness at scale is checked two ways**: a 1000-operation test
  against Python's own `collections.deque(maxlen=...)` as a reference
  (which has its own, independently-implemented ring-buffer-like
  behavior), and a 50,000-push demo run purely to exercise index
  wraparound thousands of times over on a small (7-slot) buffer -
  correctness bugs in modular index arithmetic tend to be the kind
  that only show up after enough wraps, not on the first few pushes.

## Usage

```python
from circular_buffer import CircularBuffer, BufferFullError

readings = CircularBuffer(capacity=5, overwrite=True)
for value in sensor_stream:
    readings.push(value)  # always keeps only the 5 most recent

outbox = CircularBuffer(capacity=3, overwrite=False)
try:
    outbox.push(message)
except BufferFullError:
    ...  # apply backpressure instead of silently dropping data
```

## Tests

`pytest` (21 tests) plus an end-to-end demo: a rolling sensor-reading
log in overwrite mode, a backpressure-driven message outbox in strict
mode, and a 50,000-push wraparound stress test checked against a plain
Python list.

- `test_head_and_tail_distinguish_empty_from_full_after_wraparound` is
  the direct regression coverage for the empty-vs-full ambiguity the
  explicit count field resolves.
- `test_repeated_overwrites_track_the_correct_oldest_each_time` is the
  direct regression coverage for the head-advancement decision in
  overwrite mode.
- `test_random_operations_match_a_reference_deque` fuzzes 500 random
  push/pop operations against `collections.deque` as ground truth.

## Known limitations

- Fixed capacity set at construction - no resizing.
- Not thread-safe: concurrent pushes/pops from multiple threads need
  external locking, which this project does not provide.
- `push`/`pop`/`peek` are the only operations; there's no random
  access by index into the buffer's current contents (convert with
  `to_list()` first if that's needed).
