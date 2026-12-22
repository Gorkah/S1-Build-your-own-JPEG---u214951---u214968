"""Pydantic request and response models."""

from __future__ import annotations

import math
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator


class RGBRequest(BaseModel):
    rgb: list[Annotated[float, Field(ge=0, le=255, allow_inf_nan=False)]] = Field(
        ..., min_length=3, max_length=3
    )

    @field_validator("rgb", mode="before")
    @classmethod
    def finite_channels(cls, value):
        # Fail before Pydantic serializes NaN/inf in the 422 response body.
        if isinstance(value, list) and any(
            not isinstance(channel, (int, float)) or not math.isfinite(channel)
            for channel in value
        ):
            raise HTTPException(
                status_code=422,
                detail="RGB values must be finite numbers between 0 and 255",
            )
        return value


class RGBResponse(BaseModel):
    yuv: list[float]


class FFmpegHealthResponse(BaseModel):
    status: Literal["ok"]
    codecs: list[str] = Field(min_length=1)
