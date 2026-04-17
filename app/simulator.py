from __future__ import annotations

import asyncio
import math
import random
from datetime import datetime, timezone

from app.config import settings
from app.decorators import bounded
from app.models import SensorReadingIn, SensorType
from app.service import SensorMonitoringService


class SensorSimulator:
    def __init__(self, service: SensorMonitoringService) -> None:
        self.service = service
        self._task: asyncio.Task[None] | None = None
        self._running = False
        self._tick = 0

    async def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop(), name="sensor-simulator")

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
            self._task = None

    @bounded(-10.0, 55.0)
    def _temperature(self) -> float:
        base = 22.0 + 6.0 * math.sin(self._tick / 18)
        noise = random.uniform(-1.2, 1.2)
        spike = 0.0 if random.random() > 0.02 else random.uniform(8, 16)
        return base + noise + spike

    @bounded(0.0, 100.0)
    def _humidity(self) -> float:
        base = 48.0 + 18.0 * math.sin(self._tick / 25)
        noise = random.uniform(-3.0, 3.0)
        return base + noise

    @bounded(0.0, 1.0)
    def _motion(self) -> float:
        return 1.0 if random.random() < 0.18 else 0.0

    @bounded(0.0, 9000.0)
    def _energy(self) -> float:
        base = 850.0 + 260.0 * math.sin(self._tick / 12)
        noise = random.uniform(-50, 50)
        burst = 0.0 if random.random() > 0.03 else random.uniform(1200, 3200)
        return base + noise + burst

    async def _emit(self, sensor_id: str, sensor_type: SensorType, value: float) -> None:
        reading = SensorReadingIn(
            sensor_id=sensor_id,
            sensor_type=sensor_type,
            value=float(value),
            timestamp=datetime.now(timezone.utc),
            metadata={"source": "simulator"},
        )
        await self.service.ingest(reading)

    async def tick_once(self) -> None:
        self._tick += 1
        await asyncio.gather(
            self._emit("temp-01", SensorType.temperature, self._temperature()),
            self._emit("hum-01", SensorType.humidity, self._humidity()),
            self._emit("motion-01", SensorType.motion, self._motion()),
            self._emit("energy-01", SensorType.energy, self._energy()),
        )

    async def _loop(self) -> None:
        while self._running:
            await self.tick_once()
            await asyncio.sleep(settings.simulator_tick_seconds)
