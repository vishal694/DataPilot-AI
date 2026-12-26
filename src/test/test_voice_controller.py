
from voice.voice_controller import VoiceController


def main():

    controller = VoiceController()

    print("\n========== VOICE CONTROLLER TEST ==========")

    try:

        result = controller.capture_question(duration=7)

        if result["success"]:

            print("\nVoice input successful.")
            print("Recognized question:", result["text"])
            print("Detected language:", result["language"])
            print(
                "Language probability:",
                result["language_probability"]
            )

        else:
            print("\nVoice input failed:", result["message"])

    except Exception as error:
        print("\nTest failed:", str(error))

    print("\n===========================================")


if __name__ == "__main__":
    main()
