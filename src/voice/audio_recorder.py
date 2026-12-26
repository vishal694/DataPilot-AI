
from datetime import datetime

import sounddevice as sd
import soundfile as sf

from voice.voice_config import (
    AUDIO_SAMPLE_RATE,
    AUDIO_CHANNELS,
    AUDIO_DTYPE,
    DEFAULT_RECORDING_DURATION,
    MAX_RECORDING_DURATION,
    create_audio_directory
)


class AudioRecorder:

    def __init__(self):
        self.sample_rate = AUDIO_SAMPLE_RATE
        self.channels = AUDIO_CHANNELS

        self.audio_directory = create_audio_directory()

    def list_input_devices(self):
        """Return available microphone devices."""

        devices = sd.query_devices()

        input_devices = []

        for index, device in enumerate(devices):

            if device["max_input_channels"] > 0:

                input_devices.append({
                    "index": index,
                    "name": device["name"],
                    "channels": device["max_input_channels"],
                    "default_sample_rate": device["default_samplerate"]
                })

        return input_devices

    def record_audio(self, duration=DEFAULT_RECORDING_DURATION):
        """Record microphone audio and save it as WAV."""

        if not isinstance(duration, (int, float)):
            raise ValueError("Recording duration must be numeric.")

        if duration <= 0 or duration > MAX_RECORDING_DURATION:
            raise ValueError(
                f"Duration must be between 1 and "
                f"{MAX_RECORDING_DURATION} seconds."
            )

        try:

            print("\nRecording started...")
            print(f"Duration: {duration} seconds")

            audio = sd.rec(
                int(duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype=AUDIO_DTYPE
            )

            sd.wait()

            timestamp = datetime.now().strftime(
                "%Y%m%d_%H%M%S"
            )

            file_path = (
                self.audio_directory /
                f"recording_{timestamp}.wav"
            )

            sf.write(
                str(file_path),
                audio,
                self.sample_rate,
                subtype="PCM_16"
            )

            print("\nRecording completed.")
            print(f"Audio saved: {file_path}")

            return str(file_path)

        except sd.PortAudioError as exc:

            raise RuntimeError(
                f"Microphone recording failed: {exc}"
            ) from exc

        except Exception as exc:

            raise RuntimeError(
                f"Audio recording error: {exc}"
            ) from exc
