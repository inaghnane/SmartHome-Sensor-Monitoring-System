from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from app.config import settings
from app.decorators import timed_async
from app.models import Alert, AlertLevel, SensorReadingIn, SensorReadingOut
from app.processing import AnomalyDetector, build_detector, normalize_value
from app.store import InMemoryStore


class SensorMonitoringService:
    def __init__(self, store: InMemoryStore) -> None:
        self.store = store
        self.queue: asyncio.Queue[SensorReadingIn] = asyncio.Queue(maxsize=settings.queue_max_size)
        self.detector: AnomalyDetector = build_detector()
        self._workers: list[asyncio.Task[None]] = []
        self._stop_event = asyncio.Event()

    async def start(self) -> None:
        self._stop_event.clear()
        self._workers = [
            asyncio.create_task(self._worker_loop(worker_id=i), name=f"sensor-worker-{i}")
            for i in range(settings.worker_count)
        ]

    async def stop(self) -> None:
        self._stop_event.set()
        for task in self._workers:
            task.cancel()
        if self._workers:
            await asyncio.gather(*self._workers, return_exceptions=True)
        self._workers.clear()

    async def ingest(self, reading: SensorReadingIn) -> None:
        await self.queue.put(reading)
        await self.store.set_runtime(queue_size=self.queue.qsize(), active_workers=len(self._workers))

    @timed_async
    async def _process_one(self, reading: SensorReadingIn) -> None:
        timestamp = reading.timestamp or datetime.now(timezone.utc)
        normalized = normalize_value(reading.sensor_type, reading.value)

        out = SensorReadingOut(
            sensor_id=reading.sensor_id,
            sensor_type=reading.sensor_type,
            value=reading.value,
            timestamp=timestamp,
            normalized_value=normalized,
        )
        await self.store.add_reading(out)

        anomaly = self.detector.update_and_detect(reading.sensor_id, reading.value)
        if anomaly.is_anomaly:
            level = AlertLevel.critical if (anomaly.z_score and abs(anomaly.z_score) > 4.0) else AlertLevel.warning
            alert = Alert(
                sensor_id=reading.sensor_id,
                sensor_type=reading.sensor_type,
                level=level,
                message="Anomaly detected based on rolling z-score.",
                timestamp=timestamp,
                reading_value=reading.value,
                z_score=anomaly.z_score,
            )
            await self.store.add_alert(alert)

    async def _worker_loop(self, worker_id: int) -> None:
        while not self._stop_event.is_set():
            try:
                reading = await asyncio.wait_for(self.queue.get(), timeout=0.5)
            except TimeoutError:
                await self.store.set_runtime(queue_size=self.queue.qsize(), active_workers=len(self._workers))
                continue

            try:
                await self._process_one(reading)
            finally:
                self.queue.task_done()
                await self.store.set_runtime(queue_size=self.queue.qsize(), active_workers=len(self._workers))
