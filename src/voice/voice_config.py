
from pathlib import Path


# ==========================================
# PROJECT CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]


# ==========================================
# AUDIO RECORDING CONFIGURATION
# ==========================================

AUDIO_DIR = PROJECT_ROOT / "data" / "audio"

AUDIO_SAMPLE_RATE = 16000

AUDIO_CHANNELS = 1

AUDIO_DTYPE = "int16"

AUDIO_FORMAT = "WAV"

DEFAULT_RECORDING_DURATION = 5

MAX_RECORDING_DURATION = 60


# ==========================================
# SPEECH-TO-TEXT CONFIGURATION
# ==========================================

STT_MODEL_SIZE = "base.en"
STT_DEVICE = "cpu"
STT_COMPUTE_TYPE = "int8"
STT_LANGUAGE = "en"
STT_TASK = "transcribe"

STT_BEAM_SIZE = 5
STT_VAD_FILTER = True
STT_CPU_THREADS = 4


# ==========================================
# DIRECTORY MANAGEMENT
# ==========================================

def create_audio_directory():
    """Create audio storage directory if missing."""

    AUDIO_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    return AUDIO_DIR
