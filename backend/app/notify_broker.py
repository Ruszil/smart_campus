"""
Tiny in-process pub/sub. Per-user bounded queues.

Multi-worker note: replace _SUBSCRIBERS with a Redis pub/sub channel
(e.g. redis-py) and keep the same publish() signature.
"""
import queue
import threading
from collections import defaultdict

_LOCK = threading.Lock()
_SUBSCRIBERS: dict[int, list[queue.Queue]] = defaultdict(list)


def subscribe(user_id: int) -> queue.Queue:
    q: queue.Queue = queue.Queue(maxsize=50)
    with _LOCK:
        _SUBSCRIBERS[user_id].append(q)
    return q


def unsubscribe(user_id: int, q: queue.Queue) -> None:
    with _LOCK:
        if q in _SUBSCRIBERS[user_id]:
            _SUBSCRIBERS[user_id].remove(q)
        if not _SUBSCRIBERS[user_id]:
            _SUBSCRIBERS.pop(user_id, None)


def publish(user_id: int, payload: dict) -> None:
    """Non-blocking: drop if a subscriber's queue is full."""
    with _LOCK:
        queues = list(_SUBSCRIBERS.get(user_id, ()))
    for q in queues:
        try:
            q.put_nowait(payload)
        except queue.Full:
            pass  # slow client — skip this message, don't block the request