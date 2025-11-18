"""Timeline data models matching docs/timeline_format.md specification."""

from typing import Literal, Optional
from pydantic import BaseModel, Field


class TimelineMetadata(BaseModel):
    """Metadata for a Timeline containing video settings."""

    total_duration_sec: float = Field(..., description="Full video length")
    fps: float = Field(..., description="Frames per second")
    width_px: float = Field(..., description="Video width in pixels, e.g. 1080")
    height_px: float = Field(..., description="Video height in pixels, e.g. 1920")
    created_at: Optional[str] = Field(None, description="Timestamp")


class AssetRef(BaseModel):
    """Represents a file used by the timeline."""

    asset_id: str = Field(..., description="How other objects reference this asset")
    kind: Literal["image", "audio", "video"] = Field(..., description="Asset type")
    role: str = Field(
        ..., description="Semantic purpose (speaker_a_image, bgm, click_sfx, etc.)"
    )
    path: str = Field(..., description="Local path or URL")
    extra: Optional[dict] = Field(
        None, description='Additional metadata, e.g. {"speaker": "A"}'
    )


class Segment(BaseModel):
    """Represents one spoken segment and its matching visual."""

    segment_id: str = Field(..., description="Unique segment identifier")
    start_sec: float = Field(..., description="When segment starts")
    end_sec: float = Field(..., description="When segment ends")
    speaker: str = Field(..., description='Speaker identifier, e.g. "A", "B", "host"')
    text: str = Field(..., description="The sentence spoken")
    emotion: Optional[str] = Field(
        None, description='Emotion state, e.g. "neutral", "excited"'
    )
    visual_asset_id: str = Field(..., description="Which image to show")
    visual_effect: Optional[str] = Field(
        None, description='Visual effect, e.g. "none", "slow_zoom_in"'
    )
    is_punchline: Optional[bool] = Field(None, description="Marks punchline lines")


class AudioEvent(BaseModel):
    """Represents any audio playback over time."""

    event_id: str = Field(..., description="Unique ID")
    type: Literal["voice_track", "bgm", "sfx_click"] = Field(..., description="Category")
    asset_id: str = Field(..., description="Which audio file")
    start_sec: float = Field(..., description="Start time")
    end_sec: float = Field(..., description="End time")
    gain_db: float = Field(..., description="Volume adjustment in decibels")
    ducking_group: Optional[str] = Field(None, description="Group control")


class Timeline(BaseModel):
    """Represents a single generated Short timeline."""

    id: str = Field(..., description="Unique identifier for this timeline")
    metadata: TimelineMetadata = Field(..., description="Resolution, duration, fps")
    segments: list[Segment] = Field(..., description="Sequential speech + visual blocks")
    audio_events: list[AudioEvent] = Field(
        ..., description="Clicks, music, voice track, etc."
    )
    assets: list[AssetRef] = Field(..., description="Registry of all referenced assets")
    notes: Optional[str] = Field(None, description="Debugging field")

