from __future__ import annotations

import asyncio
from collections import defaultdict, deque

from app.config import settings
from app.models import Alert, RuntimeMetrics, SensorReadingOut, SensorStats


class InMemoryStore:
    def __init__(self) -> None:
        self._history: dict[str, deque[SensorReadingOut]] = defaultdict(
            lambda: deque(maxlen=settings.history_limit_per_sensor)
        )
        self._stats: dict[str, SensorStats] = defaultdict(SensorStats)
        self._alerts: deque[Alert] = deque(maxlen=2000)
        self._metrics = RuntimeMetrics()
        self._lock = asyncio.Lock()

    async def add_reading(self, reading: SensorReadingOut) -> None:
        async with self._lock:
            self._history[reading.sensor_id].append(reading)
            self._stats[reading.sensor_id].update(reading.value)
            self._metrics.total_processed += 1

    async def add_alert(self, alert: Alert) -> None:
        async with self._lock:
            self._alerts.append(alert)
            self._metrics.total_anomalies += 1

    async def set_runtime(self, *, queue_size: int, active_workers: int) -> None:
        async with self._lock:
            self._metrics.queue_size = queue_size
            self._metrics.active_workers = active_workers

    async def get_recent(self, sensor_id: str, limit: int = 50) -> list[SensorReadingOut]:
        async with self._lock:
            return list(self._history[sensor_id])[-limit:]

    async def get_stats(self) -> dict[str, SensorStats]:
        async with self._lock:
            return {key: value for key, value in self._stats.items()}

    async def get_alerts(self, limit: int = 100) -> list[Alert]:
        async with self._lock:
            return list(self._alerts)[-limit:]

    async def get_metrics(self) -> RuntimeMetrics:
        async with self._lock:
            return self._metrics
