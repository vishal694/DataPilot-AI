# use faster-whisper for speech-to-text transcription
# useful for transcribing audio files into text using the Whisper model
from pathlib import Path

from faster_whisper import WhisperModel

from voice.voice_config import (
    STT_MODEL_SIZE,
    STT_DEVICE,
    STT_COMPUTE_TYPE,
    STT_LANGUAGE,
    STT_TASK,
    STT_BEAM_SIZE,
    STT_VAD_FILTER,
    STT_CPU_THREADS
)


class SpeechToTextEngine:

    def __init__(self):

        self.model = None

        self.model_size = STT_MODEL_SIZE

        self.device = STT_DEVICE

        self.compute_type = STT_COMPUTE_TYPE

    def load_model(self):
        """Load Whisper model only when required."""

        if self.model is not None:
            return self.model

        try:

            print("\nLoading Speech-to-Text model...")
            print(f"Model: {self.model_size}")
            print(f"Device: {self.device}")

            self.model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
                cpu_threads=STT_CPU_THREADS,
                num_workers=1
            )

            print("Speech-to-Text model loaded successfully.")

            return self.model

        except Exception as exc:

            raise RuntimeError(
                f"Unable to load Whisper model: {exc}"
            ) from exc

    def transcribe(self, audio_path):
        """Convert WAV audio into English text."""

        if not audio_path:
            raise ValueError("Audio file path is required.")

        file_path = Path(audio_path)

        if not file_path.exists():
            raise FileNotFoundError(
                f"Audio file not found: {file_path}"
            )

        if file_path.suffix.lower() != ".wav":
            raise ValueError("Only WAV audio files are supported.")

        try:

            model = self.load_model()

            print("\nTranscribing audio...")

            segments, info = model.transcribe(
                str(file_path),
                language=STT_LANGUAGE,
                task=STT_TASK,
                beam_size=STT_BEAM_SIZE,
                vad_filter=STT_VAD_FILTER,
                condition_on_previous_text=False,
                temperature=0.0,
                initial_prompt=(
                    "DataPilot AI, SQL, MySQL, database, tables, columns, "
                    "SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, DROP, "
                    "orders, customers, transactions, pending orders."
                )
            )

            transcription_segments = []

            for segment in segments:

                transcription_segments.append({
                    "start": round(segment.start, 2),
                    "end": round(segment.end, 2),
                    "text": segment.text.strip(),
                    "avg_logprob": segment.avg_logprob,
                    "no_speech_prob": segment.no_speech_prob
                })

            recognized_text = " ".join(
                segment["text"]
                for segment in transcription_segments
                if segment["text"]
            ).strip()

            result = {
                "success": bool(recognized_text),
                "text": recognized_text,
                "language": info.language,
                "language_probability": info.language_probability,
                "duration": info.duration,
                "segments": transcription_segments,
                "audio_file": str(file_path)
            }

            if not recognized_text:

                result["message"] = (
                    "No clear speech detected in the audio."
                )

            print("\nTranscription completed.")
            print(f"Recognized text: {recognized_text}")

            return result

        except (ValueError, FileNotFoundError):
            raise

        except Exception as exc:

            raise RuntimeError(
                f"Speech transcription failed: {exc}"
            ) from exc
