"""Tells connected pages that something changed. They refetch what they show."""

import asyncio

# ponytail: in-process, so one API worker only; Postgres LISTEN/NOTIFY if that ever changes
_subscribers: set[asyncio.Queue[None]] = set()


def subscribe() -> asyncio.Queue[None]:
    queue: asyncio.Queue[None] = asyncio.Queue(maxsize=1)
    _subscribers.add(queue)
    return queue


def unsubscribe(queue: asyncio.Queue[None]) -> None:
    _subscribers.discard(queue)


def publish() -> None:
    for queue in _subscribers:
        # Full means a page already has a refetch pending
        if not queue.full():
            queue.put_nowait(None)
