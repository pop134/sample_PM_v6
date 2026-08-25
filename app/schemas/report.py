"""Schemas for abuse reports."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ReportCreate(BaseModel):
    reason: str = Field(min_length=1, max_length=500)


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    review_id: int
    reporter_id: int
    reason: str
    status: str
    created_at: datetime


class ReportPage(BaseModel):
    items: list[ReportRead]
    total: int
    page: int
    size: int


class ReportResolve(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: str = Field(pattern="^(hide|dismiss)$")
    note: str | None = Field(default=None, max_length=500)
