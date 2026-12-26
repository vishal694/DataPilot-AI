# use faster-whisper for speech-to-text transcription
# useful for transcribing audio files into text using the Whisper model
from voice.audio_recorder import AudioRecorder
from voice.speech_to_text import SpeechToTextEngine


class VoiceController:

    def __init__(self):
        self.audio_recorder = AudioRecorder()
        self.stt_engine = SpeechToTextEngine()

    def capture_question(self, duration=7):
        """
        Record microphone input and convert it into text.
        """

        print("\nListening... Please speak your database question.")

        audio_path = self.audio_recorder.record_audio(
            duration=duration
        )

        if not audio_path:
            raise RuntimeError("Audio recording failed.")

        transcription = self.stt_engine.transcribe(audio_path)

        if not isinstance(transcription, dict):
            raise RuntimeError(
                "Invalid response from Speech-to-Text engine."
            )

        if not transcription.get("success"):
            return {
                "success": False,
                "text": "",
                "message": transcription.get(
                    "message",
                    "No clear speech detected."
                )
            }

        recognized_text = transcription.get("text", "").strip()

        if not recognized_text:
            return {
                "success": False,
                "text": "",
                "message": "No speech was recognized."
            }

        return {
            "success": True,
            "text": recognized_text,
            "audio_file": str(audio_path),
            "language": transcription.get("language"),
            "language_probability": transcription.get(
                "language_probability"
            )
        }
