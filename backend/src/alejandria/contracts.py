from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .templates import ExportTemplate

Engine = Literal["tesseract", "paddle", "docling"]
Severity = Literal["critical", "high", "medium", "low", "informational"]
RevisionId = Annotated[str, Field(pattern=r"^[0-9a-f]{32}$")]


class RequestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Processing(RequestModel):
    first: int = Field(default=1, ge=1)
    last: int = Field(default=1, ge=1)
    chapter: RevisionId | None = None
    engine: Engine = "tesseract"
    lang: str = Field(default="spa", pattern=r"^(spa|eng|fra|deu|ita|por)(\+(spa|eng|fra|deu|ita|por))*$",
                      max_length=31)
    dpi: int = Field(default=250, ge=72, le=400)
    psm: int = Field(default=3, ge=3, le=13)
    contrast: bool = True
    denoise: bool = False
    rotation: Literal[0, 90, 180, 270] = 0
    region: tuple[float, float, float, float] | None = None

    @model_validator(mode="after")
    def region_bounds(self):
        if self.region:
            left, top, width, height = self.region
            if not (0 <= left < 1 and 0 <= top < 1 and 0 < width <= 1 - left and 0 < height <= 1 - top):
                raise ValueError("La región debe quedar dentro de la página")
        return self


class Chapter(RequestModel):
    title: str = Field(min_length=1, max_length=200)
    first: int = Field(ge=1)
    last: int = Field(ge=1)


class Manuscript(RequestModel):
    markdown: str = Field(max_length=8_000_000)
    expected: RevisionId | None


class Reconstruction(RequestModel):
    run: RevisionId
    expected: RevisionId | None
    chapter: RevisionId | None = None


class ApprovalRequest(RequestModel):
    revision: RevisionId
    reviewer: str = Field(min_length=1, max_length=100)


class Figure(RequestModel):
    page: int = Field(ge=1)
    region: tuple[float, float, float, float]
    caption: str = Field(default="", max_length=500)

    @model_validator(mode="after")
    def validate_region(self):
        Processing(region=self.region)
        return self


class Review(RequestModel):
    page: int = Field(ge=1)
    severity: Severity = "medium"
    kind: str = Field(min_length=1, max_length=100)
    recognized: str = Field(default="", max_length=10000)
    proposed: str = Field(default="", max_length=10000)
    reason: str = Field(min_length=1, max_length=10000)
    author: str = Field(default="Editor local", min_length=1, max_length=100)


class Decision(RequestModel):
    state: Literal["accepted", "rejected", "resolved"]
    actor: str = Field(default="Editor local", min_length=1, max_length=100)
    proposed: str | None = Field(default=None, max_length=10000)


class ExportRequest(RequestModel):
    format: Literal["md", "epub", "pdf", "searchable"]
    template: ExportTemplate | None = None
    final: bool = False
