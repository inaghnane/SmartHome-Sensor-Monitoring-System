from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "Smart Home Sensor Monitoring System"
    app_version: str = "1.0.0"
    queue_max_size: int = 10000
    worker_count: int = 4
    history_limit_per_sensor: int = 300
    anomaly_window_size: int = 30
    anomaly_z_threshold: float = 2.8
    simulator_tick_seconds: float = 1.0


settings = Settings()
