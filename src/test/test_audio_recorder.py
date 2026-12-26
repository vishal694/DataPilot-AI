
from voice.audio_recorder import AudioRecorder


def main():

    recorder = AudioRecorder()

    print("=" * 50)
    print("DataPilot AI - Audio Recorder Test")
    print("=" * 50)

    # Step 1: List microphones
    devices = recorder.list_input_devices()

    print("\nAvailable microphone devices:")

    if not devices:
        print("No microphone input devices found.")
        return

    for device in devices:

        print(
            f"\nIndex: {device['index']}"
            f"\nName: {device['name']}"
            f"\nChannels: {device['channels']}"
            f"\nSample Rate: {device['default_sample_rate']}"
        )

    # Step 2: Record audio
    try:

        input("\nPress ENTER to start recording...")

        duration = 5

        audio_path = recorder.record_audio(
            duration=duration
        )

        print("\nAudio recorder test successful.")
        print(f"Generated file: {audio_path}")

    except Exception as exc:

        print(f"\nAudio recorder test failed: {exc}")


if __name__ == "__main__":
    main()
