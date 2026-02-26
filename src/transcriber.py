import os
import openai
from dotenv import load_dotenv

load_dotenv()

def transcribe_audio(audio_file_path, api_key=None):
    """
    Transcribes the given audio file using OpenAI Whisper API.
    
    Args:
        audio_file_path (str): Path to the audio file.
        api_key (str): OpenAI API key. If None, tries to load from env.
        
    Returns:
        str: Transcribed text.
    """
    if api_key:
        client = openai.OpenAI(api_key=api_key)
    else:
        client = openai.OpenAI() # expects OPENAI_API_KEY in env

    if not os.path.exists(audio_file_path):
        raise FileNotFoundError(f"Audio file not found: {audio_file_path}")

    try:
        with open(audio_file_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language="ja" # Force Japanese for better accuracy locally if needed, though auto-detect is good
            )
        return transcript.text
    except Exception as e:
        return f"Error during transcription: {str(e)}"
