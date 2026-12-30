"""Pembatas laju sederhana berbasis memori untuk percobaan login gagal."""
from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from fastapi import HTTPException, status


class SlidingWindowLimiter:
    def __init__(self, max_attempts: int = 5, window_seconds: int = 60):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _prune(self, key: str, now: float) -> deque[float]:
        attempts = self._attempts[key]
        batas = now - self.window_seconds
        while attempts and attempts[0] <= batas:
            attempts.popleft()
        return attempts

    def check(self, key: str) -> None:
        with self._lock:
            attempts = self._prune(key, monotonic())
            if len(attempts) >= self.max_attempts:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Terlalu banyak percobaan masuk. Coba lagi beberapa saat.",
                )

    def hit(self, key: str) -> None:
        with self._lock:
            now = monotonic()
            attempts = self._prune(key, now)
            attempts.append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._attempts.pop(key, None)

    def reset_all(self) -> None:
        with self._lock:
            self._attempts.clear()


login_limiter = SlidingWindowLimiter(max_attempts=5, window_seconds=60)
