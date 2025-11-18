"""STT (Speech-to-Text) service for audio segmentation."""

# All future code MUST use the Pydantic Timeline models defined in models/timeline.py
# DO NOT invent new model fields
# Timeline format must ALWAYS match docs/timeline_format.md

import uuid
from pathlib import Path

import whisper

from models import Segment


class STTService:
    def __init__(self, model_name: str = "base"):
        """
        Initialize STT service with Whisper model.
        
        Args:
            model_name: Whisper model name (tiny, base, small, medium, large)
        """
        self.model = whisper.load_model(model_name)

    def transcribe(self, audio_file_path: str, default_speaker: str = "A") -> list[Segment]:
        """
        Transcribe audio file and return list of segments with timestamps.
        
        Args:
            audio_file_path: Path to audio file
            default_speaker: Default speaker label (manual labeling for now)
            
        Returns:
            List of Segment objects with timestamps from Whisper
        """
        # Verify file exists
        audio_path = Path(audio_file_path)
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_file_path}")
        
        # Transcribe with Whisper (includes timestamps)
        result = self.model.transcribe(
            str(audio_path),
            word_timestamps=False,  # We use segment-level timestamps
        )
        
        # Convert Whisper segments to our Segment model
        segments = []
        for idx, whisper_segment in enumerate(result.get("segments", [])):
            segment = Segment(
                segment_id=f"stt_{uuid.uuid4().hex[:8]}_{idx:04d}",
                start_sec=float(whisper_segment["start"]),
                end_sec=float(whisper_segment["end"]),
                speaker=default_speaker,  # Manual labeling for now
                text=whisper_segment["text"].strip(),
                visual_asset_id="placeholder",  # Will be set by planning_service
            )
            segments.append(segment)
        
        return segments

