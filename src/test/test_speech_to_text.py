
from voice.audio_recorder import AudioRecorder
from voice.speech_to_text import SpeechToTextEngine


def main():

    print("=" * 55)
    print("DataPilot AI - Speech-to-Text Test")
    print("=" * 55)

    recorder = AudioRecorder()

    stt_engine = SpeechToTextEngine()

    try:

        # Step 1: Record audio
        input("\nPress ENTER and speak your question...")

        audio_path = recorder.record_audio(duration=7)

        # Step 2: Transcribe audio
        result = stt_engine.transcribe(audio_path)

        # Step 3: Display result
        print("\n" + "=" * 55)
        print("TRANSCRIPTION RESULT")
        print("=" * 55)

        print(f"\nSuccess: {result['success']}")
        print(f"Language: {result['language']}")
        print(
            f"Language probability: "
            f"{result['language_probability']:.2f}"
        )
        print(f"Duration: {result['duration']:.2f} seconds")

        print("\nRecognized Text:")
        print(result["text"] or "No speech detected.")

        if not result["success"]:
            print(f"\nMessage: {result['message']}")

        print("\nSpeech-to-Text test completed.")

    except Exception as exc:

        print(f"\nTest failed: {exc}")


if __name__ == "__main__":
    main()
