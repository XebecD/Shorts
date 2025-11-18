"""Main agent for short generation orchestration."""

# All future code MUST use the Pydantic Timeline models defined in models/timeline.py
# DO NOT invent new model fields
# Timeline format must ALWAYS match docs/timeline_format.md

from models import AssetRef, Segment
from services import AudioService, PlanningService, RenderService, STTService


class ShortGenerationAgent:
    def __init__(
        self,
        planning_service: PlanningService,
        audio_service: AudioService,
        render_service: RenderService,
        stt_service: STTService,
    ):
        """
        Initialize the short generation agent with required services.
        
        Args:
            planning_service: Service for timeline planning
            audio_service: Service for audio event addition
            render_service: Service for timeline rendering
            stt_service: Service for speech-to-text (for future use)
        """
        self.planning_service = planning_service
        self.audio_service = audio_service
        self.render_service = render_service
        self.stt_service = stt_service

    def generate(
        self,
        script_text: str,
        stt_segments: list[Segment],
        assets: list[AssetRef],
        voice_asset: AssetRef,
        bgm_asset: AssetRef,
        click_sfx_asset: AssetRef,
    ) -> str:
        """
        Generate a short video from script, segments, and assets.
        
        Args:
            script_text: The script text
            stt_segments: Segments from STT service
            assets: Available assets (images, audio, etc.)
            voice_asset: Asset reference for voice track
            bgm_asset: Asset reference for background music
            click_sfx_asset: Asset reference for click sound effect
            
        Returns:
            Path to the generated output file
        """
        # 1. Generate timeline with segments and visuals
        timeline = self.planning_service.generate_timeline(
            script_text=script_text,
            stt_segments=stt_segments,
            assets=assets,
        )
        
        # 2. Add audio events (voice, BGM, click SFX)
        timeline = self.audio_service.add_audio_events(
            timeline=timeline,
            voice_asset=voice_asset,
            bgm_asset=bgm_asset,
            click_sfx_asset=click_sfx_asset,
        )
        
        # 3. Render timeline to output file
        output_path = self.render_service.render(timeline)
        
        # 4. Return output path
        return output_path

