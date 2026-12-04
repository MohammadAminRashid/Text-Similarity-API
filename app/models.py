from datetime import datetime, timezone
from typing import Annotated, Self
from pydantic import AwareDatetime, BaseModel, BeforeValidator, Field
from pydantic import field_serializer, field_validator, model_validator
from app import config


def require_timestamp_string(value: object) -> str:
    
    if not isinstance(value, str):
        raise ValueError("Use a timestamp string with a timezone")
    return value


def clean_platform(value: str) -> str:
    
    platform = value.strip().lower()
    if not platform or "\x00" in platform:
        raise ValueError("Invalid platform")
    return platform


Timestamp = Annotated[AwareDatetime, BeforeValidator(require_timestamp_string)]
Platform = Annotated[str, Field(min_length=1)]


class PostBody(BaseModel):
    
    platform: Platform
    external_id: str
    text: str
    created_at: Timestamp

    @field_validator("platform")
    @classmethod
    def normalize_platform(cls, value: str) -> str:
        return clean_platform(value)

    @field_validator("external_id")
    @classmethod
    def normalize_external_id(cls, value: str) -> str:
        external_id = value.strip()
        if not external_id or "\x00" in external_id:
            raise ValueError("Invalid external ID")
        return external_id

    @field_validator("text")
    @classmethod
    def validate_text(cls, value: str) -> str:
        if not value.strip() or "\x00" in value:
            raise ValueError("Invalid text")
        return value


class BatchBody(BaseModel):
    
    records: list[PostBody] = Field(min_length=1)


class PostFilters(BaseModel):
    
    platform: Platform | None = None
    since: Timestamp | None = Field(default=None, alias="from")
    until: Timestamp | None = Field(default=None, alias="to")
    after_id: int = Field(default=0, ge=0, le=config.MAX_POST_ID)
    limit: int = Field(default=config.DEFAULT_PAGE_SIZE, ge=1, le=config.MAX_PAGE_SIZE)

    @field_validator("platform")
    @classmethod
    def normalize_platform(cls, value: str | None) -> str | None:
        return clean_platform(value) if value is not None else None

    @model_validator(mode="after")
    def validate_range(self) -> Self:
        if self.since is not None and self.until is not None and self.since > self.until:
            raise ValueError("'from' must be on or before 'to'")
        return self


class PostResponse(BaseModel):
    id: int
    platform: str
    external_id: str
    text: str
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


class PostPage(BaseModel):
    items: list[PostResponse]
    next_after_id: int | None
    
############    
        
class AnalysisInput(BaseModel):
    threshold: float = Field(strict=True, ge=config.MIN_THRESHOLD, le=config.MAX_THRESHOLD, allow_inf_nan=False)


class AnalysisCreated(BaseModel):
    id: int
    status: str


class AnalysisSummary(AnalysisCreated):
    threshold: float
    started_at: datetime
    finished_at: datetime | None = None


class AnalysisGroup(BaseModel):
    id: int
    member_ids: list[int]


class AnalysisDetails(AnalysisSummary):
    input_count: int | None = None
    unmatched_count: int | None = None
    groups: list[AnalysisGroup] | None = None
    error: str | None = None


class AnalysisPage(BaseModel):
    items: list[AnalysisSummary]
    next_after_id: int | None    