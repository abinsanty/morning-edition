import os
from contextlib import asynccontextmanager
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI

from .pipeline import RunManager

manager = RunManager()
scheduler = BackgroundScheduler(timezone=ZoneInfo(os.getenv("TIMEZONE", "America/New_York")))


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.add_job(
        manager.run,
        "cron",
        hour=int(os.getenv("SCHEDULE_HOUR", "6")),
        minute=int(os.getenv("SCHEDULE_MINUTE", "0")),
        timezone=ZoneInfo(os.getenv("TIMEZONE", "America/New_York")),
        id="morning-edition-daily",
        replace_existing=True,
        coalesce=True,
        max_instances=1,
    )
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title="Morning Edition", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "scheduler_running": scheduler.running}


@app.get("/status")
def status():
    return {"active": manager.active, "latest_run": manager.latest}


@app.post("/run", status_code=202)
def run_now():
    import threading
    threading.Thread(target=manager.run, daemon=True).start()
    return {"status": "accepted", "message": "Run started; poll /status for the result."}
