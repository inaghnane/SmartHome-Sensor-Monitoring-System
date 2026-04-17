from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.models import SensorReadingIn
from app.service import SensorMonitoringService
from app.simulator import SensorSimulator
from app.store import InMemoryStore

store = InMemoryStore()
service = SensorMonitoringService(store=store)
simulator = SensorSimulator(service=service)


@asynccontextmanager
async def lifespan(_: FastAPI):
    await service.start()
    if os.getenv("ENABLE_SIMULATOR", "true").lower() == "true":
        await simulator.start()
    try:
        yield
    finally:
        await simulator.stop()
        await service.stop()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)

static_dir = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/")
async def root() -> dict[str, str]:
    return {
        "app": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
        "dashboard": "/dashboard",
    }


@app.get("/dashboard")
async def dashboard() -> FileResponse:
    return FileResponse(static_dir / "index.html")


@app.post("/ingest")
async def ingest(reading: SensorReadingIn) -> dict[str, str]:
    await service.ingest(reading)
    return {"status": "queued"}


@app.get("/sensors/{sensor_id}/readings")
async def sensor_readings(sensor_id: str, limit: int = Query(default=50, ge=1, le=500)):
    return await store.get_recent(sensor_id=sensor_id, limit=limit)


@app.get("/monitoring/stats")
async def monitoring_stats():
    stats = await store.get_stats()
    metrics = await store.get_metrics()
    return {
        "runtime_metrics": metrics,
        "sensor_stats": stats,
    }


@app.get("/alerts")
async def alerts(limit: int = Query(default=100, ge=1, le=500)):
    return await store.get_alerts(limit=limit)


@app.get("/health")
async def health():
    metrics = await store.get_metrics()
    status = "ok" if metrics.active_workers > 0 else "degraded"
    return {
        "status": status,
        "queue_size": metrics.queue_size,
        "active_workers": metrics.active_workers,
        "processed": metrics.total_processed,
        "anomalies": metrics.total_anomalies,
    }


@app.post("/simulator/start")
async def start_simulator():
    await simulator.start()
    return {"status": "simulator_started"}


@app.post("/simulator/stop")
async def stop_simulator():
    await simulator.stop()
    return {"status": "simulator_stopped"}


@app.post("/simulator/tick")
async def simulator_tick_once():
    if simulator._running:
        raise HTTPException(status_code=400, detail="Simulator is already running")
    await simulator.tick_once()
    return {"status": "one_tick_completed"}
