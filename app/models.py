from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class SensorType(str, Enum):
    temperature = "temperature"
    humidity = "humidity"
    motion = "motion"
    energy = "energy"


class SensorReadingIn(BaseModel):
    sensor_id: str = Field(..., min_length=1)
    sensor_type: SensorType
    value: float
    timestamp: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class SensorReadingOut(BaseModel):
    sensor_id: str
    sensor_type: SensorType
    value: float
    timestamp: datetime
    normalized_value: float


class AlertLevel(str, Enum):
    info = "info"
    warning = "warning"
    critical = "critical"


class Alert(BaseModel):
    sensor_id: str
    sensor_type: SensorType
    level: AlertLevel
    message: str
    timestamp: datetime
    reading_value: float
    z_score: float | None = None


@dataclass(slots=True)
class SensorStats:
    count: int = 0
    min_value: float | None = None
    max_value: float | None = None
    moving_avg: float | None = None

    def update(self, value: float) -> None:
        self.count += 1
        self.min_value = value if self.min_value is None else min(self.min_value, value)
        self.max_value = value if self.max_value is None else max(self.max_value, value)

        if self.moving_avg is None:
            self.moving_avg = value
        else:
            alpha = 0.15
            self.moving_avg = alpha * value + (1 - alpha) * self.moving_avg


@dataclass(slots=True)
class RuntimeMetrics:
    total_processed: int = 0
    total_anomalies: int = 0
    queue_size: int = 0
    active_workers: int = 0
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
