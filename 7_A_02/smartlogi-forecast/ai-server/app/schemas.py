"""2회차: 요청·응답 형식을 먼저 정한다 (Pydantic)."""
from datetime import date
from typing import List, Optional

from pydantic import BaseModel, Field


class PredictRequest(BaseModel):
    sku_code: str = Field(..., min_length=1, max_length=30, examples=["A-102"])
    base_date: date
    horizon: int = Field(7, ge=1, le=30)


class PredictPoint(BaseModel):
    target_date: date
    predicted_qty: float


class PredictResponse(BaseModel):
    sku_code: str
    model_version: str
    predictions: List[PredictPoint]


class BatchResult(BaseModel):
    saved: int
    skipped_sku: int
    versions: List[str]


class MetricPoint(BaseModel):
    metric_date: date
    model_version: str
    horizon_days: int
    scope: str
    mae: Optional[float] = None
    mape: Optional[float] = None
    wape: Optional[float] = None
    bias: Optional[float] = None
    sample_count: Optional[int] = None


class ApproveRequest(BaseModel):
    base_date: date
    sku_code: str
    final_qty: int = Field(..., gt=0)
    reason: Optional[str] = None
    user: str = "trainee"


class SimulateRequest(BaseModel):
    sku_code: str
    days: int = Field(180, ge=30, le=1000)
    service_level: float = Field(0.95, gt=0.5, lt=0.999)
    lead_days: Optional[int] = None
