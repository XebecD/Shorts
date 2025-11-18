"""Audio service for click sound insertion and BGM layering."""

# All future code MUST use the Pydantic Timeline models defined in models/timeline.py
# DO NOT invent new model fields
# Timeline format must ALWAYS match docs/timeline_format.md

import uuid
from models import AssetRef, AudioEvent, Timeline


class AudioService:
    def add_audio_events(
        self,
        timeline: Timeline,
        voice_asset: AssetRef,
        bgm_asset: AssetRef,
        click_sfx_asset: AssetRef,
    ) -> Timeline:
        """
        Add audio events (voice track, BGM, and click SFX) to timeline.
        
        Args:
            timeline: Timeline to add audio events to
            voice_asset: Asset reference for voice track
            bgm_asset: Asset reference for background music
            click_sfx_asset: Asset reference for click sound effect
            
        Returns:
            Timeline with audio events added
        """
        # Start with existing audio_events (append to them)
        audio_events = list(timeline.audio_events)
        
        # 1. Add voice track AudioEvent
        voice_event = AudioEvent(
            event_id=str(uuid.uuid4()),
            type="voice_track",
            asset_id=voice_asset.asset_id,
            start_sec=0.0,
            end_sec=timeline.metadata.total_duration_sec,
            gain_db=0.0,  # Default gain for voice
        )
        audio_events.append(voice_event)
        
        # 2. Add BGM AudioEvent
        bgm_event = AudioEvent(
            event_id=str(uuid.uuid4()),
            type="bgm",
            asset_id=bgm_asset.asset_id,
            start_sec=0.0,
            end_sec=timeline.metadata.total_duration_sec,
            gain_db=-15.0,
        )
        audio_events.append(bgm_event)
        
        # 3. Add click SFX for speaker changes
        if timeline.segments:
            previous_speaker = None
            for segment in timeline.segments:
                # Check if speaker changed from previous segment
                if previous_speaker is not None and segment.speaker != previous_speaker:
                    click_event = AudioEvent(
                        event_id=str(uuid.uuid4()),
                        type="sfx_click",
                        asset_id=click_sfx_asset.asset_id,
                        start_sec=segment.start_sec,
                        end_sec=segment.start_sec + 0.1,
                        gain_db=-3.0,
                    )
                    audio_events.append(click_event)
                
                previous_speaker = segment.speaker
        
        # Create new Timeline with updated audio_events
        updated_timeline = Timeline(
            id=timeline.id,
            metadata=timeline.metadata,
            segments=timeline.segments,
            audio_events=audio_events,
            assets=timeline.assets,
            notes=timeline.notes,
        )
        
        return updated_timeline

