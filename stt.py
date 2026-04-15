import time
import streamlit as st
from faster_whisper import WhisperModel

@st.cache_resource(show_spinner="Loading Whisper model...")
def load_whisper_model():
    """Load and cache the faster-whisper model."""
    return WhisperModel("small", device="cpu", compute_type="int8")

def transcribe_audio(file_path: str) -> dict:
    """
    Transcribe audio and return text + benchmarking info.
    Returns dict with keys: text, duration_seconds, language, language_probability
    """
    model = load_whisper_model()
    try:
        start = time.time()
        segments, info = model.transcribe(file_path, beam_size=5)
        text = " ".join([seg.text for seg in segments]).strip()
        elapsed = round(time.time() - start, 2)

        if not text:
            return {
                "text": "",
                "error": "Could not transcribe — audio may be unintelligible or silent.",
                "duration_seconds": elapsed,
                "language": info.language if info else "unknown",
                "language_probability": round(info.language_probability, 2) if info else 0,
            }

        return {
            "text": text,
            "error": None,
            "duration_seconds": elapsed,
            "language": info.language,
            "language_probability": round(info.language_probability, 2),
        }
    except Exception as e:
        return {
            "text": "",
            "error": f"Transcription failed: {e}",
            "duration_seconds": 0,
            "language": "unknown",
            "language_probability": 0,
        }
