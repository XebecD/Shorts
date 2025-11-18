# Streamlit App - YouTube Short Generator

## Running the App

```bash
# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run Streamlit app
streamlit run streamlit_app/app.py
```

## Usage

1. **Upload Script Text**: Enter your dialogue script in the text area
2. **Upload Audio File**: Upload the voice recording (MP3, WAV, M4A, OGG, FLAC)
3. **Upload Speaker Images**: Upload images for speaker A and speaker B
4. **Upload Audio Assets**: Upload background music and click sound effect
5. **Click "Generate Video"**: The app will process your files and generate the video

## Features

- 📝 **Script Input**: Text-based script entry with speaker labels
- 🎤 **Audio Transcription**: Automatic speech-to-text with Whisper
- 🖼️ **Image Upload**: Support for speaker images
- 🎵 **Audio Assets**: Background music and sound effects
- 📊 **Progress Tracking**: Real-time progress indicators
- 🎬 **Video Generation**: Full pipeline from script to video
- 📥 **Download**: Direct download of generated video

## Requirements

- OpenAI API key (set in `.env` file as `OPENAI_API_KEY`)
- Shotstack API key (set in `.env` file as `SHOTSTACK_API_KEY`)
- All uploaded files must be accessible via URLs for Shotstack rendering

## Note

For production use, uploaded files need to be uploaded to a CDN or cloud storage (e.g., S3, Cloudinary) first, as Shotstack requires publicly accessible URLs for assets.

