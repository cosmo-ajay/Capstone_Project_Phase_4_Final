from contextlib import asynccontextmanager
from datetime import datetime, timezone
import uuid

import structlog
from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import AlertRow, DeviceRow, UserRow, get_session, init_db
from app.logging_config import configure_logging
from app.schemas import DeviceCreate, DeviceOut, LoginRequest, TokenOut, UserOut
from app.security import create_access_token, get_current_user, require_admin, verify_password

configure_logging()
log = structlog.get_logger("netpulse")

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="NetPulse", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(request_id=request_id)
    started = datetime.now(timezone.utc)
    response = await call_next(request)
    elapsed_ms = round((datetime.now(timezone.utc) - started).total_seconds() * 1000, 2)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    log.info("request_completed", method=request.method, path=request.url.path,
             status_code=response.status_code, duration_ms=elapsed_ms)
    return response


@app.exception_handler(IntegrityError)
async def integrity_handler(_: Request, __: IntegrityError):
    return JSONResponse(status_code=409, content={"detail": "Device already exists"})


def _to_out(row: DeviceRow) -> DeviceOut:
    return DeviceOut(id=row.id, device_id=row.device_id, device_name=row.device_name,
                     device_type=row.device_type, ip_address=row.ip_address,
                     status=row.status, location=row.location)


@app.post("/auth/login", response_model=TokenOut)
def login(body: LoginRequest, session: Session = Depends(get_session)):
    user = session.scalar(select(UserRow).where(UserRow.username == body.username))
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        log.warning("login_failed", username=body.username)
        raise HTTPException(status_code=401, detail="Invalid credentials",
                            headers={"WWW-Authenticate": "Bearer"})
    log.info("login_succeeded", username=user.username, role=user.role)
    return TokenOut(access_token=create_access_token(user.username, user.role))


@app.get("/auth/me", response_model=UserOut)
def me(user: UserRow = Depends(get_current_user)):
    return UserOut(username=user.username, role=user.role)


@app.get("/devices", response_model=list[DeviceOut])
def list_devices(
    status_filter: str | None = Query(default=None, alias="status"),
    device_type: str | None = None,
    search: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=MAX_PAGE_SIZE),
    offset: int | None = Query(default=None, ge=0),
    session: Session = Depends(get_session),
    _: UserRow = Depends(get_current_user),
):
    stmt = select(DeviceRow)
    if status_filter:
        stmt = stmt.where(DeviceRow.status == status_filter.lower())
    if device_type:
        stmt = stmt.where(DeviceRow.device_type == device_type.lower())
    if search:
        term = f"%{search.lower()}%"
        stmt = stmt.where(func.lower(DeviceRow.device_name).like(term) | func.lower(DeviceRow.device_id).like(term))
    stmt = stmt.order_by(DeviceRow.device_id)
    if limit is not None or offset is not None:
        stmt = stmt.limit(limit or DEFAULT_PAGE_SIZE).offset(offset or 0)
    return [_to_out(r) for r in session.scalars(stmt)]


@app.post("/devices", response_model=DeviceOut, status_code=status.HTTP_201_CREATED)
def create_device(body: DeviceCreate, session: Session = Depends(get_session), _: UserRow = Depends(require_admin)):
    if session.scalar(select(DeviceRow).where(DeviceRow.device_id == body.device_id)):
        raise HTTPException(status_code=409, detail="Device already exists")
    row = DeviceRow(**body.model_dump())
    session.add(row)
    session.flush()
    log.info("device_created", device_id=row.device_id)
    return _to_out(row)


@app.get("/analytics/devices")
def device_analytics(session: Session = Depends(get_session), _: UserRow = Depends(get_current_user)):
    by_type = session.execute(
        select(DeviceRow.device_type, func.count(DeviceRow.id)).group_by(DeviceRow.device_type).order_by(DeviceRow.device_type)
    ).all()
    by_status = session.execute(
        select(DeviceRow.status, func.count(DeviceRow.id)).group_by(DeviceRow.status).order_by(DeviceRow.status)
    ).all()
    alert_counts = session.execute(
        select(DeviceRow.device_id, func.count(AlertRow.id).label("alerts"))
        .join(AlertRow, AlertRow.device_id == DeviceRow.id)
        .group_by(DeviceRow.device_id)
        .having(func.count(AlertRow.id) > 0)
        .order_by(DeviceRow.device_id)
    ).all()
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "by_type": [{"device_type": t, "count": c} for t, c in by_type],
        "by_status": [{"status": s, "count": c} for s, c in by_status],
        "devices_with_alerts": [{"device_id": d, "alerts": a} for d, a in alert_counts],
    }
