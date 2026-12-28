"""Small CPU-only logistic inference service. One immutable artifact per startup."""

import hashlib
import json
import logging
import math
import os
import secrets
import time
from collections import deque
from pathlib import Path
from typing import Annotated, Any
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Histogram,
    generate_latest,
)
from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, model_validator
from starlette.types import ASGIApp, Message, Receive, Scope, Send

log = logging.getLogger("churnops.api")


MAX_BYTES = 64 * 1024


class BodyLimit:
    """Count actual ASGI bytes even when the sender omits Content-Length."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return
        request = Request(scope)
        size = request.headers.get("content-length")
        if size is not None:
            if not size.isdecimal() or len(size) > 10:
                await JSONResponse({"detail": "Invalid length"}, status_code=400)(
                    scope, receive, send
                )
                return
            if int(size) > MAX_BYTES:
                await JSONResponse({"detail": "Payload too large"}, status_code=413)(
                    scope, receive, send
                )
                return
        total = 0

        async def bounded() -> Message:
            nonlocal total
            message = await receive()
            total += len(message.get("body", b""))
            if total > MAX_BYTES:
                raise HTTPException(413, "Payload too large")
            return message

        await self.app(scope, bounded, send)


class Customer(BaseModel):
    """Nine-month aggregates. Upper limits bound the benchmark input domain."""

    model_config = ConfigDict(extra="forbid", strict=True)
    call_failure: int = Field(ge=0, le=36)
    complains: int = Field(ge=0, le=1)
    subscription_length: int = Field(ge=3, le=47)
    charge_amount: int = Field(ge=0, le=10)
    seconds_of_use: int = Field(ge=0, le=17090)
    frequency_of_use: int = Field(ge=0, le=255)
    frequency_of_sms: int = Field(ge=0, le=522)
    distinct_called_numbers: int = Field(ge=0, le=97)
    tariff_plan: int = Field(ge=1, le=2)


class Artifact(BaseModel):
    features: list[str]
    coef: list[Annotated[FiniteFloat, Field(ge=-1e6, le=1e6)]]
    intercept: FiniteFloat = Field(ge=-1e6, le=1e6)
    threshold: FiniteFloat = Field(gt=0, lt=1)
    version: str = Field(min_length=1, max_length=128)

    @model_validator(mode="after")
    def check_schema(self):
        if self.features != list(Customer.model_fields) or len(self.coef) != len(
            self.features
        ):
            raise ValueError("Incompatible model")
        return self


class Prediction(BaseModel):
    probability: float
    threshold: float
    risk: str
    version: str


class Explanation(Prediction):
    intercept: float
    contributions: dict[str, float]


def score(row: dict, model: dict) -> dict:
    """Explain a validated row in additive log-odds space."""
    terms = {
        k: row[k] * w for k, w in zip(model["features"], model["coef"], strict=True)
    }
    z = model["intercept"] + math.fsum(terms.values())
    exp = math.exp(-abs(z))
    p = (1 if z >= 0 else exp) / (1 + exp)
    return {
        "probability": p,
        "threshold": model["threshold"],
        "risk": "high" if p >= model["threshold"] else "low",
        "version": model["version"],
        "intercept": model["intercept"],
        "contributions": terms,
    }


def read_model(path: Path) -> dict | None:
    try:
        raw = path.read_bytes()
        expected = os.getenv("CHURNOPS_SHA256")
        if expected and hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError("Checksum mismatch")
        model = Artifact.model_validate_json(raw)
        if override := os.getenv("CHURNOPS_THRESHOLD"):
            model = Artifact.model_validate(
                {**model.model_dump(), "threshold": float(override)}
            )
        return model.model_dump()
    except (OSError, ValueError):
        log.warning("artifact unavailable or incompatible")
        return None


def create_app() -> FastAPI:
    mode = os.getenv("CHURNOPS_MODE", "local")
    key = os.getenv("CHURNOPS_API_KEY")
    if mode not in {"local", "protected"}:
        raise ValueError("Invalid CHURNOPS_MODE")
    if mode == "protected" and (
        len((key or "").strip()) < 32
        or not os.getenv("CHURNOPS_SHA256")
        or os.getenv("CHURNOPS_THRESHOLD")
    ):
        raise ValueError(
            "Protected mode requires an API key, pinned digest and original threshold"
        )
    app = FastAPI(
        title="ChurnOps",
        version="0.2.0",
        openapi_url="/openapi.json" if mode == "local" else None,
        redirect_slashes=False,
    )
    app.add_middleware(BodyLimit)
    model = read_model(Path(os.getenv("CHURNOPS_MODEL", "artifacts/model.json")))
    limit = int(os.getenv("CHURNOPS_RPM", "120"))
    if not 1 <= limit <= 100000:
        raise ValueError("CHURNOPS_RPM outside 1–100000")
    window: deque[float] = deque()
    registry = CollectorRegistry()
    calls = Counter(
        "churnops_requests", "HTTP responses", ["route", "status"], registry=registry
    )
    timer = Histogram(
        "churnops_latency_seconds", "Server latency", ["route"], registry=registry
    )
    scores = Histogram(
        "churnops_probability",
        "Predicted churn risk",
        buckets=[i / 10 for i in range(11)],
        registry=registry,
    )

    @app.middleware("http")
    async def observe(request: Request, call_next: Any):
        start = time.monotonic()
        rid = uuid4().hex
        try:
            response = await call_next(request)
        except Exception as exc:  # noqa: BLE001 - redact all uncaught request errors at the HTTP boundary
            # Never log exceptions containing a request body or model arguments.
            log.error(
                json.dumps(
                    {
                        "event": "internal_error",
                        "error_type": type(exc).__name__,
                        "request_id": rid,
                    }
                )
            )
            response = JSONResponse(
                {"detail": "Internal service error"}, status_code=500
            )
        route = getattr(request.scope.get("route"), "path", "unknown")
        elapsed = time.monotonic() - start
        calls.labels(route, response.status_code).inc()
        timer.labels(route).observe(elapsed)
        response.headers["X-Request-ID"] = rid
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        log.info(
            json.dumps(
                {
                    "request_id": rid,
                    "route": route,
                    "status": response.status_code,
                    "seconds": round(elapsed, 6),
                }
            )
        )
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Invalid request. Check /docs for fields, bounds and batch size."
            },
        )

    async def authorize(
        request: Request,
        token: str | None = Depends(APIKeyHeader(name="X-API-Key", auto_error=False)),
    ):
        if key and (
            len(request.headers.getlist("x-api-key")) != 1
            or not secrets.compare_digest(key.encode(), (token or "").encode())
        ):
            raise HTTPException(401, "Invalid API key")

    async def guard(_: None = Depends(authorize)):
        now = time.monotonic()
        while window and now - window[0] >= 60:
            window.popleft()
        if len(window) >= limit:
            raise HTTPException(
                429,
                "Rate limit reached",
                headers={"Retry-After": str(max(1, math.ceil(60 - now + window[0])))},
            )
        window.append(now)

    def available() -> dict:
        if model is None:
            raise HTTPException(503, "Model unavailable")
        return model

    def predict_one(row: Customer) -> dict:
        result = score(row.model_dump(), available())
        scores.observe(result["probability"])
        return result

    @app.get("/")
    async def index():
        return {
            "service": "ChurnOps",
            "docs": app.docs_url if app.openapi_url else None,
        }

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.get("/ready")
    async def ready():
        available()
        return {"status": "ready"}

    @app.get("/version")
    async def version():
        return {
            "api": app.version,
            "model": available()["version"],
            "threshold": available()["threshold"],
        }

    @app.get("/metrics", dependencies=[Depends(authorize)])
    async def metrics():
        return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)

    @app.post("/predict", response_model=Prediction, dependencies=[Depends(guard)])
    async def predict(row: Customer):
        return predict_one(row)

    @app.post(
        "/predict/batch", response_model=list[Prediction], dependencies=[Depends(guard)]
    )
    async def batch(
        rows: Annotated[list[Customer], Field(min_length=1, max_length=100)],
    ):
        return [predict_one(row) for row in rows]

    @app.post("/explain", response_model=Explanation, dependencies=[Depends(guard)])
    async def explain(row: Customer):
        return predict_one(row)

    return app


app = create_app()
