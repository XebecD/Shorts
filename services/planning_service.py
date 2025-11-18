"""Planning service for LLM-based timeline creation."""

# All future code MUST use the Pydantic Timeline models defined in models/timeline.py
# DO NOT invent new model fields
# Timeline format must ALWAYS match docs/timeline_format.md

import json
import os
import uuid

from openai import OpenAI

from models import AssetRef, Segment, Timeline, TimelineMetadata


class PlanningService:
    def __init__(self, api_key: str | None = None, model: str | None = None):
        """
        Initialize PlanningService with OpenAI client.
        
        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
            model: OpenAI model to use (defaults to OPENAI_MODEL env var or "gpt-4o-mini")
        """
        api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OpenAI API key required. Set OPENAI_API_KEY environment variable or pass api_key parameter."
            )
        self.client = OpenAI(api_key=api_key)
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    def generate_timeline(
        self,
        script_text: str,
        stt_segments: list[Segment],
        assets: list[AssetRef],
    ) -> Timeline:
        """
        Generate a Timeline from script text, STT segments, and assets using OpenAI LLM.
        
        Args:
            script_text: The script text
            stt_segments: Segments from STT service with timing and speaker info
            assets: Available assets (images, audio, etc.)
            
        Returns:
            Timeline object with segments and visuals assigned by LLM
        """
        # Prepare prompt for LLM
        prompt = self._build_prompt(script_text, stt_segments, assets)
        
        # Call OpenAI LLM
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": "You are a video timeline planning assistant. Generate a timeline JSON matching the exact Timeline format specification. Include visual_asset_id, emotion, and is_punchline for each segment.",
                },
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.7,
        )
        
        # Extract JSON from response
        timeline_json = response.choices[0].message.content
        timeline_dict = json.loads(timeline_json)
        
        # Validate and build Timeline object from LLM output
        timeline = self._build_timeline_from_dict(timeline_dict, stt_segments, assets)
        
        return timeline

    def _build_prompt(
        self, script_text: str, stt_segments: list[Segment], assets: list[AssetRef]
    ) -> str:
        """Build the prompt for OpenAI LLM."""
        # Format STT segments
        segments_text = "STT Segments (with timestamps):\n"
        for seg in stt_segments:
            segments_text += f"- [{seg.start_sec:.2f}s - {seg.end_sec:.2f}s] {seg.speaker}: {seg.text}\n"
        
        # Format available assets
        image_assets = [a for a in assets if a.kind == "image"]
        assets_text = "Available Image Assets:\n"
        for asset in image_assets:
            assets_text += f"- asset_id: {asset.asset_id}, role: {asset.role}, path: {asset.path}\n"
        
        # Build prompt
        prompt = f"""Create a timeline JSON for a YouTube Short video.

Script:
{script_text}

{segments_text}

{assets_text}

Requirements:
1. Create segments for each STT segment, preserving segment_id, start_sec, end_sec, speaker, and text
2. Assign visual_asset_id to each segment:
   - For speaker "A": use asset_id with role="speaker_a_image"
   - For speaker "B": use asset_id with role="speaker_b_image"
   - For other speakers: choose appropriate image asset
3. Add emotion field to each segment (e.g., "neutral", "excited", "serious", "happy")
4. Mark is_punchline=true for funny/joke lines
5. Add visual_effect if appropriate (e.g., "slow_zoom_in", "none")
6. Calculate total_duration_sec as the maximum end_sec from segments
7. Set fps=30, width_px=1080, height_px=1920

Output JSON format:
{{
  "id": "unique-timeline-id",
  "metadata": {{
    "total_duration_sec": <float>,
    "fps": 30.0,
    "width_px": 1080.0,
    "height_px": 1920.0,
    "created_at": "<ISO timestamp>"
  }},
  "segments": [
    {{
      "segment_id": "<preserved from STT>",
      "start_sec": <preserved from STT>,
      "end_sec": <preserved from STT>,
      "speaker": "<preserved from STT>",
      "text": "<preserved from STT>",
      "emotion": "<string>",
      "visual_asset_id": "<asset_id from available assets>",
      "visual_effect": "<string or null>",
      "is_punchline": <boolean or null>
    }}
  ],
  "audio_events": [],
  "assets": [],
  "notes": null
}}

Generate the timeline JSON now:"""
        
        return prompt

    def _build_timeline_from_dict(
        self, timeline_dict: dict, stt_segments: list[Segment], assets: list[AssetRef]
    ) -> Timeline:
        """Build Timeline object from LLM JSON output, preserving STT segment IDs and times."""
        # Extract metadata
        metadata_dict = timeline_dict.get("metadata", {})
        metadata = TimelineMetadata(
            total_duration_sec=metadata_dict.get("total_duration_sec", 0.0),
            fps=metadata_dict.get("fps", 30.0),
            width_px=metadata_dict.get("width_px", 1080.0),
            height_px=metadata_dict.get("height_px", 1920.0),
            created_at=metadata_dict.get("created_at"),
        )
        
        # Build segments from LLM output, but ensure segment_ids match STT segments
        timeline_segments = []
        llm_segments = timeline_dict.get("segments", [])
        
        # Create a map of STT segments by their IDs for validation
        stt_segment_map = {seg.segment_id: seg for seg in stt_segments}
        
        for llm_seg in llm_segments:
            segment_id = llm_seg.get("segment_id")
            
            # Use STT segment data as base if available
            if segment_id in stt_segment_map:
                stt_seg = stt_segment_map[segment_id]
                segment = Segment(
                    segment_id=stt_seg.segment_id,
                    start_sec=stt_seg.start_sec,  # Preserve STT timestamps
                    end_sec=stt_seg.end_sec,
                    speaker=stt_seg.speaker,
                    text=stt_seg.text,
                    emotion=llm_seg.get("emotion"),
                    visual_asset_id=llm_seg.get("visual_asset_id", ""),
                    visual_effect=llm_seg.get("visual_effect"),
                    is_punchline=llm_seg.get("is_punchline"),
                )
            else:
                # Fallback: use LLM data directly
                segment = Segment(
                    segment_id=segment_id,
                    start_sec=llm_seg.get("start_sec", 0.0),
                    end_sec=llm_seg.get("end_sec", 0.0),
                    speaker=llm_seg.get("speaker", "A"),
                    text=llm_seg.get("text", ""),
                    emotion=llm_seg.get("emotion"),
                    visual_asset_id=llm_seg.get("visual_asset_id", ""),
                    visual_effect=llm_seg.get("visual_effect"),
                    is_punchline=llm_seg.get("is_punchline"),
                )
            
            timeline_segments.append(segment)
        
        # Ensure total_duration_sec matches actual segment end times
        if timeline_segments:
            actual_duration = max(seg.end_sec for seg in timeline_segments)
            metadata.total_duration_sec = actual_duration
        
        # Build Timeline
        timeline = Timeline(
            id=timeline_dict.get("id", str(uuid.uuid4())),
            metadata=metadata,
            segments=timeline_segments,
            audio_events=[],  # Leave empty - audio_service will add these
            assets=assets,
            notes=timeline_dict.get("notes"),
        )
        
        return timeline

