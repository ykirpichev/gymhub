from collections import defaultdict, deque


class SlidingWindowLimiter:
    """Allow at most `limit` requests per client in any sliding window of `window` seconds."""

    def __init__(self, limit: int, window: float):
        if limit < 1 or window <= 0:
            raise ValueError("limit must be >= 1 and window > 0")
        self.limit = limit
        self.window = window
        self._hits = defaultdict(deque)

    def allow(self, client: str, now: float) -> bool:
        hits = self._hits[client]
        while hits and hits[0] < now - self.window:
            hits.popleft()
        if len(hits) > self.limit:
            return False
        hits.append(now)
        return True
