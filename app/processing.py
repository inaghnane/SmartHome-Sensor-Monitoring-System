from __future__ import annotations

from collections import defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np

from app.config import settings
from app.models import SensorType


@dataclass(slots=True)
class AnomalyResult:
    is_anomaly: bool
    z_score: float | None


class AnomalyDetector:
    def __init__(self, window_size: int, z_threshold: float) -> None:
        self.window_size = window_size
        self.z_threshold = z_threshold
        self.windows: dict[str, deque[float]] = defaultdict(lambda: deque(maxlen=window_size))

    def update_and_detect(self, sensor_id: str, value: float) -> AnomalyResult:
        values = self.windows[sensor_id]
        values.append(value)

        if len(values) < 5:
            return AnomalyResult(is_anomaly=False, z_score=None)

        array = np.array(values, dtype=np.float64)
        mean = float(array.mean())
        std = float(array.std())

        if std == 0.0:
            return AnomalyResult(is_anomaly=False, z_score=0.0)

        z_score = (value - mean) / std
        return AnomalyResult(is_anomaly=abs(z_score) >= self.z_threshold, z_score=float(z_score))


def normalize_value(sensor_type: SensorType, value: float) -> float:
    normalizers = {
        SensorType.temperature: lambda v: (v + 20.0) / 60.0,
        SensorType.humidity: lambda v: v / 100.0,
        SensorType.motion: lambda v: 1.0 if v > 0 else 0.0,
        SensorType.energy: lambda v: min(v / 5000.0, 1.0),
    }
    return float(max(0.0, min(1.0, normalizers[sensor_type](value))))


def aggregate_mean(values: Iterable[float]) -> float:
    vals = list(values)
    return float(np.mean(vals)) if vals else 0.0


def build_detector() -> AnomalyDetector:
    return AnomalyDetector(
        window_size=settings.anomaly_window_size,
        z_threshold=settings.anomaly_z_threshold,
    )
