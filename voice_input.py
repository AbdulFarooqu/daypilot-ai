import os
import tempfile
import whisper

_model = None

# Scheduling domain vocabulary primes Whisper to expect these words,
# dramatically improving accuracy for times, days, and action words.
SCHEDULING_PROMPT = (
    "Add task, show tasks, delete task, complete task, move task, find task, search. "
    "Today, tomorrow, Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday. "
    "Next week, this weekend, every day, daily, every weekday. "
    "7am, 8am, 9am, 10am, 11am, 12pm, 1pm, 2pm, 3pm, 4pm, 5pm, 6pm, 7pm, 8pm, 9pm, 10pm. "
    "from 7pm to 8pm, for one hour, for two hours, for 30 minutes. "
    "Pending, completed, high priority, medium priority, low priority. "
    "Work, study, job hunt, health, personal, routine, general. "
    "Remind me, schedule, reschedule, cancel, remove, mark as completed."
)


def load_whisper_model(model_size="small"):
    """
    Loads the Whisper model once and caches it in memory.
    Using 'small' — much better accuracy than 'base' while still fast on CPU.
    """
    global _model

    if _model is None:
        _model = whisper.load_model(model_size)

    return _model


def transcribe_audio(audio_bytes):
    """
    Transcribes raw audio bytes captured from st.audio_input().

    Returns:
    - (transcribed_text, None) on success
    - (None, error_message) on failure
    """
    if not audio_bytes:
        return None, "No audio received."

    try:
        model = load_whisper_model()

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp_file:
            tmp_file.write(audio_bytes)
            tmp_path = tmp_file.name

        result = model.transcribe(
            tmp_path,
            language="en",
            fp16=False,
            initial_prompt=SCHEDULING_PROMPT,
            beam_size=5,
            best_of=5,
            temperature=0,
            condition_on_previous_text=False,
            no_speech_threshold=0.6,
            compression_ratio_threshold=2.4,
        )

        os.remove(tmp_path)

        text = result.get("text", "").strip()

        # Ignore if Whisper detected no real speech
        no_speech_prob = result.get("segments", [{}])[0].get("no_speech_prob", 0) if result.get("segments") else 0
        if no_speech_prob > 0.8:
            return None, "I could not detect any speech. Please speak clearly and try again."

        if not text:
            return None, "I could not hear anything clearly. Please try again."

        return text, None

    except Exception as error:
        return None, f"Transcription failed: {error}"
