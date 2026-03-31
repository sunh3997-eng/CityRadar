"""
Whisper transcription service.

In production mode (USE_MOCK_TRANSCRIPTION=False) this calls openai-whisper
(the local library, not the API) to transcribe an audio buffer.

In mock mode it simply returns the pre-built transcript string from the simulator.
"""

from ..config import settings

# Lazy-load Whisper so the app still starts without the heavy dependency
_whisper_model = None


def _get_whisper():
    global _whisper_model
    if _whisper_model is None:
        import whisper  # type: ignore
        _whisper_model = whisper.load_model(settings.WHISPER_MODEL)
    return _whisper_model


def transcribe_audio(audio_path: str) -> str:
    """
    Transcribe a WAV/MP3 file and return the plain-text transcript.

    Parameters
    ----------
    audio_path : str
        Path to the audio file produced by rtl_fm → sox pipeline.

    Returns
    -------
    str
        The transcribed text.
    """
    if settings.USE_MOCK_TRANSCRIPTION:
        raise RuntimeError(
            "transcribe_audio called in mock mode — use the SDR simulator instead."
        )
    model = _get_whisper()
    result = model.transcribe(audio_path, fp16=False, language="en")
    return result["text"].strip()


def transcribe_mock(pre_built_text: str) -> str:
    """Pass-through used when SDR simulator already provides transcript text."""
    return pre_built_text
