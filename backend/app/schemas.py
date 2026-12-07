from datetime import datetime

from pydantic import BaseModel, ConfigDict


class JobCreated(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: str


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    status: str
    progress: int
    language: str | None = None
    duration_sec: float | None = None
    error: str | None = None
    created_at: datetime


class SegmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    start: float
    end: float
    text: str
    speaker: str | None = None


class TranscriptRead(BaseModel):
    job: JobRead
    segments: list[SegmentRead]
