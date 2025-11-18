"""Render service for final MP4 video generation using Shotstack API."""

# All future code MUST use the Pydantic Timeline models defined in models/timeline.py
# DO NOT invent new model fields
# Timeline format must ALWAYS match docs/timeline_format.md

import os
import time

import shotstack_sdk as shotstack
from shotstack_sdk.api import edit_api
from shotstack_sdk.model.edit import Edit
from shotstack_sdk.model.output import Output
from shotstack_sdk.model.timeline import Timeline as ShotstackTimeline
from shotstack_sdk.model.track import Track
from shotstack_sdk.model.clip import Clip
from shotstack_sdk.model.image_asset import ImageAsset
from shotstack_sdk.model.audio_asset import AudioAsset
from shotstack_sdk.model.transition import Transition
from shotstack_sdk.model.crop import Crop

from models import AudioEvent, AssetRef, Segment, Timeline


class RenderService:
    def __init__(self, api_key: str | None = None):
        """
        Initialize RenderService with Shotstack API client.
        
        Args:
            api_key: Shotstack API key (defaults to SHOTSTACK_API_KEY env var)
        """
        api_key = api_key or os.getenv("SHOTSTACK_API_KEY")
        if not api_key:
            raise ValueError(
                "Shotstack API key required. Set SHOTSTACK_API_KEY environment variable or pass api_key parameter."
            )
        
        # Configure Shotstack SDK (v0.2.x API)
        configuration = shotstack.Configuration(host="https://api.shotstack.io/stage")
        configuration.api_key['DeveloperKey'] = api_key
        
        self.configuration = configuration
        self.api_key = api_key

    def render(self, timeline: Timeline) -> str:
        """
        Render timeline to MP4 using Shotstack API.
        
        Args:
            timeline: Timeline to render
            
        Returns:
            URL to the generated MP4 file
        """
        # Convert our Timeline to Shotstack format
        shotstack_timeline = self._convert_to_shotstack_timeline(timeline)
        
        # Create output settings
        output = Output(
            format="mp4",
            resolution="hd" if timeline.metadata.height_px >= 1080 else "sd",
            fps=int(timeline.metadata.fps),
        )
        
        # Create edit request
        edit = Edit(timeline=shotstack_timeline, output=output)
        
        # Submit render job and poll for completion
        # Note: We keep the API client open during polling
        try:
            with shotstack.ApiClient(self.configuration) as api_client:
                api_instance = edit_api.EditApi(api_client)
                
                # Submit render job
                api_response = api_instance.post_render(edit)
                render_id = api_response['response']['id']
                
                # Poll for render completion (within same context)
                return self._poll_render_status(render_id, api_client)
        except Exception as e:
            raise RuntimeError(f"Failed to render video: {str(e)}") from e

    def _convert_to_shotstack_timeline(self, timeline: Timeline) -> ShotstackTimeline:
        """Convert our Timeline model to Shotstack Timeline format."""
        # Create asset map for quick lookup
        asset_map = {asset.asset_id: asset for asset in timeline.assets}
        
        # Create video track with image clips from segments
        video_clips = []
        for segment in timeline.segments:
            # Find the image asset
            asset = asset_map.get(segment.visual_asset_id)
            if not asset or asset.kind != "image":
                continue
            
            # Calculate clip length
            clip_start = segment.start_sec
            clip_length = segment.end_sec - segment.start_sec
            
            # Create image asset
            image_asset = ImageAsset(
                src=asset.path,
                trim=0.0,  # No trimming, use full image
            )
            
            # Apply visual effects (e.g., zoom)
            crop = None
            if segment.visual_effect == "slow_zoom_in":
                # For zoom effect, we can use crop or scale
                # This is a simplified implementation
                crop = Crop(scale=1.2)  # Zoom in effect
            
            # Create clip
            clip = Clip(
                asset=image_asset,
                start=clip_start,
                length=clip_length,
                crop=crop,
            )
            
            # Add transition if not first clip
            if video_clips and segment.visual_effect not in [None, "none"]:
                # Note: Transition API may vary by SDK version
                # Using string values that should work with v0.2.x
                try:
                    clip.transition = Transition(
                        _in="fade",
                        out="fade",
                    )
                except (AttributeError, TypeError):
                    # Fallback: try enum-based if string doesn't work
                    try:
                        clip.transition = Transition(
                            _in=Transition._InEnum.FADE if hasattr(Transition, '_InEnum') else "fade",
                            out=Transition.OutEnum.FADE if hasattr(Transition, 'OutEnum') else "fade",
                        )
                    except:
                        # Skip transition if not supported
                        pass
            
            video_clips.append(clip)
        
        # Create video track
        video_track = Track(clips=video_clips)
        
        # Create audio tracks from audio_events
        audio_tracks = []
        for audio_event in timeline.audio_events:
            # Find the audio asset
            asset = asset_map.get(audio_event.asset_id)
            if not asset or asset.kind != "audio":
                continue
            
            # Create audio asset
            audio_asset = AudioAsset(
                src=asset.path,
                trim=0.0,  # Start from beginning
                volume=self._db_to_volume(audio_event.gain_db),
            )
            
            # Calculate clip length
            clip_length = audio_event.end_sec - audio_event.start_sec
            
            # Create clip
            clip = Clip(
                asset=audio_asset,
                start=audio_event.start_sec,
                length=clip_length,
            )
            
            # Create audio track with single clip
            audio_track = Track(clips=[clip])
            audio_tracks.append(audio_track)
        
        # Create Shotstack timeline
        return ShotstackTimeline(
            background="#000000",  # Black background
            soundtracks=[],  # We use audio tracks instead
            tracks=[video_track] + audio_tracks,
        )

    def _db_to_volume(self, gain_db: float) -> float:
        """
        Convert decibel gain to Shotstack volume (0.0 to 1.0).
        
        Shotstack volume: 0.0 = silent, 1.0 = full volume
        Formula: volume = 10^(gain_db / 20)
        """
        if gain_db <= -60:  # Very quiet, treat as silent
            return 0.0
        volume = 10 ** (gain_db / 20.0)
        # Clamp between 0.0 and 1.0
        return max(0.0, min(1.0, volume))

    def _poll_render_status(self, render_id: str, api_client, max_wait_seconds: int = 300) -> str:
        """
        Poll Shotstack API for render status until completion.
        
        Args:
            render_id: Render job ID
            max_wait_seconds: Maximum time to wait in seconds (default: 5 minutes)
            
        Returns:
            URL to the rendered MP4 file
            
        Raises:
            RuntimeError: If render fails or times out
        """
        start_time = time.time()
        poll_interval = 3  # Poll every 3 seconds
        
        api_instance = edit_api.EditApi(api_client)
        
        while time.time() - start_time < max_wait_seconds:
            try:
                status_response = api_instance.get_render(render_id)
                status = status_response['response']['status']
                
                if status == 'done':
                    return status_response['response']['url']
                elif status in ['failed', 'error']:
                    error = status_response['response'].get('error', 'Unknown error')
                    raise RuntimeError(f"Render failed: {error}")
                
                # Still rendering, wait and poll again
                time.sleep(poll_interval)
            except Exception as e:
                if "not found" in str(e).lower():
                    raise RuntimeError(f"Render job {render_id} not found") from e
                raise RuntimeError(f"Error checking render status: {str(e)}") from e
        
        raise RuntimeError(f"Render timed out after {max_wait_seconds} seconds")

