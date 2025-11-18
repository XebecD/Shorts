"""Streamlit app for YouTube Short Agent."""

import os
import sys
import tempfile
from pathlib import Path

# Add parent directory to path to import project modules
sys.path.insert(0, str(Path(__file__).parent.parent))

import streamlit as st

from agents import ShortGenerationAgent
from models import AssetRef
from services import AudioService, PlanningService, RenderService, STTService

# Page configuration
st.set_page_config(
    page_title="YouTube Short Generator",
    page_icon="🎬",
    layout="wide",
)

# Title
st.title("🎬 YouTube Short Generator")
st.markdown("Generate short-form vertical videos with AI-powered planning and rendering")


def save_uploaded_file(uploaded_file, temp_dir: Path, filename: str) -> Path:
    """Save uploaded file to temporary directory."""
    file_path = temp_dir / filename
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return file_path


def initialize_services():
    """Initialize all services with environment variables."""
    try:
        planning_service = PlanningService()
        audio_service = AudioService()
        render_service = RenderService()
        stt_service = STTService()
        return planning_service, audio_service, render_service, stt_service
    except ValueError as e:
        st.error(f"Service initialization error: {str(e)}")
        st.info("Please make sure all required API keys are set in your .env file")
        st.stop()


# Sidebar for file uploads
with st.sidebar:
    st.header("📤 Upload Files")
    
    # Script text upload
    st.subheader("1. Script Text")
    script_text = st.text_area(
        "Enter your script:",
        height=150,
        help="Enter the dialogue script. Speaker labels (A, B) will be detected.",
        placeholder="A: Hello, this is speaker A.\nB: Hi, I'm speaker B.",
    )
    
    # Audio file upload (voice track)
    st.subheader("2. Audio File")
    audio_file = st.file_uploader(
        "Upload audio file (for STT transcription):",
        type=["mp3", "wav", "m4a", "ogg", "flac"],
        help="Upload the voice recording to be transcribed and used as voice track.",
    )
    
    # Speaker images upload
    st.subheader("3. Speaker Images")
    speaker_a_image = st.file_uploader(
        "Speaker A Image:",
        type=["png", "jpg", "jpeg"],
        help="Upload image for speaker A.",
    )
    speaker_b_image = st.file_uploader(
        "Speaker B Image:",
        type=["png", "jpg", "jpeg"],
        help="Upload image for speaker B.",
    )
    
    # Audio assets upload
    st.subheader("4. Audio Assets")
    bgm_file = st.file_uploader(
        "Background Music (BGM):",
        type=["mp3", "wav", "m4a", "ogg"],
        help="Upload background music file.",
    )
    click_sfx_file = st.file_uploader(
        "Click SFX:",
        type=["mp3", "wav", "m4a", "ogg"],
        help="Upload click sound effect file.",
    )


# Main content area
if script_text and audio_file and speaker_a_image and speaker_b_image and bgm_file and click_sfx_file:
    if st.button("🚀 Generate Video", type="primary", use_container_width=True):
        # Create temporary directory for uploaded files
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            
            # Save uploaded files
            progress_bar = st.progress(0, text="Saving uploaded files...")
            try:
                audio_path = save_uploaded_file(audio_file, temp_path, "audio.mp3")
                speaker_a_path = save_uploaded_file(speaker_a_image, temp_path, "speaker_a.png")
                speaker_b_path = save_uploaded_file(speaker_b_image, temp_path, "speaker_b.png")
                bgm_path = save_uploaded_file(bgm_file, temp_path, "bgm.mp3")
                click_sfx_path = save_uploaded_file(click_sfx_file, temp_path, "click_sfx.mp3")
                progress_bar.progress(0.1, text="Files saved")
            except Exception as e:
                st.error(f"Error saving files: {str(e)}")
                st.stop()
            
            # Initialize services
            progress_bar.progress(0.15, text="Initializing services...")
            try:
                planning_service, audio_service, render_service, stt_service = initialize_services()
                progress_bar.progress(0.2, text="Services initialized")
            except Exception as e:
                st.error(f"Error initializing services: {str(e)}")
                st.stop()
            
            # Step 1: STT Transcription
            progress_bar.progress(0.25, text="Transcribing audio with Whisper...")
            with st.spinner("Transcribing audio file..."):
                try:
                    stt_segments = stt_service.transcribe(str(audio_path), default_speaker="A")
                    progress_bar.progress(0.4, text=f"Transcribed {len(stt_segments)} segments")
                    st.success(f"✅ Transcribed {len(stt_segments)} segments")
                except Exception as e:
                    st.error(f"STT transcription error: {str(e)}")
                    st.stop()
            
            # Create asset references
            progress_bar.progress(0.45, text="Creating asset references...")
            try:
                # Note: Shotstack requires publicly accessible URLs for assets
                # In production, upload files to CDN/cloud storage (S3, Cloudinary, etc.) first
                # For local testing with file paths, Shotstack may not work - use URLs in production
                
                # Use local paths for now (for local testing/demo)
                # In production, replace with actual URLs after uploading to CDN
                speaker_a_asset = AssetRef(
                    asset_id="img_speaker_a",
                    kind="image",
                    role="speaker_a_image",
                    path=str(speaker_a_path),  # In production: upload URL
                )
                speaker_b_asset = AssetRef(
                    asset_id="img_speaker_b",
                    kind="image",
                    role="speaker_b_image",
                    path=str(speaker_b_path),  # In production: upload URL
                )
                voice_asset = AssetRef(
                    asset_id="audio_voice",
                    kind="audio",
                    role="voice_track",
                    path=str(audio_path),  # In production: upload URL
                )
                bgm_asset = AssetRef(
                    asset_id="audio_bgm",
                    kind="audio",
                    role="bgm",
                    path=str(bgm_path),  # In production: upload URL
                )
                click_sfx_asset = AssetRef(
                    asset_id="audio_click",
                    kind="audio",
                    role="click_sfx",
                    path=str(click_sfx_path),  # In production: upload URL
                )
                
                assets = [speaker_a_asset, speaker_b_asset, voice_asset, bgm_asset, click_sfx_asset]
                progress_bar.progress(0.5, text="Assets created")
            except Exception as e:
                st.error(f"Error creating assets: {str(e)}")
                st.stop()
            
            # Step 2: Create agent
            progress_bar.progress(0.55, text="Initializing generation agent...")
            try:
                agent = ShortGenerationAgent(
                    planning_service=planning_service,
                    audio_service=audio_service,
                    render_service=render_service,
                    stt_service=stt_service,
                )
                progress_bar.progress(0.6, text="Agent initialized")
            except Exception as e:
                st.error(f"Error creating agent: {str(e)}")
                st.stop()
            
            # Step 3: Generate video
            progress_bar.progress(0.65, text="Generating video...")
            with st.spinner("Generating your video (this may take a few minutes)..."):
                try:
                    # Display step-by-step progress
                    progress_text = st.empty()
                    
                    progress_text.text("📝 Step 1/3: Creating timeline with LLM...")
                    progress_bar.progress(0.7, text="Planning timeline with LLM...")
                    
                    progress_text.text("🎵 Step 2/3: Adding audio events...")
                    progress_bar.progress(0.8, text="Adding audio events...")
                    
                    progress_text.text("🎬 Step 3/3: Rendering video...")
                    progress_bar.progress(0.9, text="Rendering video with Shotstack...")
                    
                    # Call agent.generate() - this does all the work
                    output_url = agent.generate(
                        script_text=script_text,
                        stt_segments=stt_segments,
                        assets=assets,
                        voice_asset=voice_asset,
                        bgm_asset=bgm_asset,
                        click_sfx_asset=click_sfx_asset,
                    )
                    
                    progress_bar.progress(1.0, text="Complete!")
                    progress_text.text("✅ Video generated successfully!")
                    
                    # Display result
                    st.success("🎉 Video generated successfully!")
                    
                    # Display video or download link
                    st.subheader("📹 Your Video")
                    
                    # Check if output is a URL or file path
                    if output_url.startswith("http"):
                        # It's a URL from Shotstack
                        st.video(output_url)
                        st.markdown(f"**Video URL:** [{output_url}]({output_url})")
                        
                        # Provide download link
                        st.markdown(
                            f'<a href="{output_url}" download="generated_video.mp4" style="display: inline-block; padding: 0.5rem 1rem; background-color: #FF4B4B; color: white; text-decoration: none; border-radius: 0.25rem;">📥 Download Video</a>',
                            unsafe_allow_html=True,
                        )
                    else:
                        # It's a file path (fallback)
                        st.info(f"Video saved to: {output_url}")
                        if Path(output_url).exists():
                            video_data = Path(output_url).read_bytes()
                            st.video(video_data)
                            st.download_button(
                                label="📥 Download Video",
                                data=video_data,
                                file_name="generated_video.mp4",
                                mime="video/mp4",
                            )
                    
                except Exception as e:
                    st.error(f"Error generating video: {str(e)}")
                    import traceback
                    with st.expander("Error Details"):
                        st.code(traceback.format_exc())
                    st.stop()

else:
    # Show instructions when files are not uploaded
    st.info("👈 Please upload all required files in the sidebar to get started.")
    
    st.markdown("""
    ### 📋 Instructions:
    
    1. **Script Text**: Enter your dialogue script with speaker labels (A, B)
    2. **Audio File**: Upload the voice recording to be transcribed
    3. **Speaker Images**: Upload images for speaker A and speaker B
    4. **Audio Assets**: Upload background music and click sound effect
    
    ### 🎯 Features:
    - **AI-Powered Planning**: Uses OpenAI LLM to create timeline with emotions and punchlines
    - **Automatic Transcription**: Uses Whisper for speech-to-text with timestamps
    - **Professional Rendering**: Uses Shotstack API for video rendering
    - **Real-time Progress**: See each step of the generation process
    
    ### ⚙️ Requirements:
    - OpenAI API key (for LLM planning)
    - Shotstack API key (for video rendering)
    - All API keys should be set in `.env` file
    """)


# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #666;'>YouTube Short Agent - Powered by OpenAI, Whisper & Shotstack</div>",
    unsafe_allow_html=True,
)

