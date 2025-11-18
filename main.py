"""Main entry point for YouTube Short Agent."""

from agents import ShortGenerationAgent
from models import AssetRef, Segment
from services import AudioService, PlanningService, RenderService, STTService


def main():
    """Generate a short video with dummy data."""
    
    # Create dummy STT segments
    # A speaks 0-2 sec
    segment_a = Segment(
        segment_id="seg_001",
        start_sec=0.0,
        end_sec=2.0,
        speaker="A",
        text="Hello, this is speaker A talking for two seconds.",
        visual_asset_id="placeholder",  # Will be replaced by planning_service
    )
    
    # B speaks 2-4 sec
    segment_b = Segment(
        segment_id="seg_002",
        start_sec=2.0,
        end_sec=4.0,
        speaker="B",
        text="Hello, this is speaker B talking for two seconds.",
        visual_asset_id="placeholder",  # Will be replaced by planning_service
    )
    
    stt_segments = [segment_a, segment_b]
    
    # Create dummy AssetRef for images
    speaker_a_image = AssetRef(
        asset_id="img_speaker_a",
        kind="image",
        role="speaker_a_image",
        path="assets/speaker_a.png",
    )
    
    speaker_b_image = AssetRef(
        asset_id="img_speaker_b",
        kind="image",
        role="speaker_b_image",
        path="assets/speaker_b.png",
    )
    
    # Create dummy AssetRef for audio
    voice_asset = AssetRef(
        asset_id="audio_voice",
        kind="audio",
        role="voice_track",
        path="assets/voice.mp3",
    )
    
    bgm_asset = AssetRef(
        asset_id="audio_bgm",
        kind="audio",
        role="bgm",
        path="assets/bgm.mp3",
    )
    
    click_sfx_asset = AssetRef(
        asset_id="audio_click",
        kind="audio",
        role="click_sfx",
        path="assets/click.mp3",
    )
    
    # Combine all assets
    assets = [speaker_a_image, speaker_b_image, voice_asset, bgm_asset, click_sfx_asset]
    
    # Create script text
    script_text = "A: Hello, this is speaker A talking for two seconds.\nB: Hello, this is speaker B talking for two seconds."
    
    # Initialize services
    planning_service = PlanningService()
    audio_service = AudioService()
    render_service = RenderService()
    stt_service = STTService()
    
    # Create agent
    agent = ShortGenerationAgent(
        planning_service=planning_service,
        audio_service=audio_service,
        render_service=render_service,
        stt_service=stt_service,
    )
    
    # Generate short
    output_path = agent.generate(
        script_text=script_text,
        stt_segments=stt_segments,
        assets=assets,
        voice_asset=voice_asset,
        bgm_asset=bgm_asset,
        click_sfx_asset=click_sfx_asset,
    )
    
    # Print result
    print(f"Generated timeline JSON saved to: {output_path}")


if __name__ == "__main__":
    main()

