import logging
import time
import uuid
from contextlib import asynccontextmanager
from ipaddress import ip_address
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.analytics import device_analytics
from app.database import Base, engine, get_db
from app.models import Device

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("netpulse")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="NetPulse API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def trace_request(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    start = time.perf_counter()
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    logger.info("%s %s %s %.1fms request_id=%s", request.method, request.url.path, response.status_code, (time.perf_counter() - start) * 1000, request_id)
    return response


class DeviceCreate(BaseModel):
    name: str
    ip_address: str
    device_type: Literal["router", "switch", "server"]
    status: Literal["online", "offline"] = "online"

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value or len(value) > 100:
            raise ValueError("Name must be between 1 and 100 characters")
        return value

    @field_validator("ip_address")
    @classmethod
    def validate_ip(cls, value: str) -> str:
        return str(ip_address(value.strip()))


@app.get("/devices")
def list_devices(db: Session = Depends(get_db)):
    return [{"id": device.id, "name": device.name, "ip_address": device.ip_address, "device_type": device.device_type, "status": device.status} for device in db.scalars(select(Device).order_by(Device.name))]


@app.post("/devices", status_code=201)
def create_device(payload: DeviceCreate, db: Session = Depends(get_db)):
    device = Device(**payload.model_dump())
    db.add(device)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A device with this name or IP address already exists")
    db.refresh(device)
    return {"id": device.id, "name": device.name, "ip_address": device.ip_address, "device_type": device.device_type, "status": device.status}


@app.get("/analytics/devices")
def analytics(db: Session = Depends(get_db)):
    return device_analytics(db)