
import streamlit as st
import speech_recognition as sr
from google import genai
import gtts
from io import BytesIO
import uuid
import os
from pathlib import Path
from dotenv import load_dotenv

# -----------------------------
# Load .env file
# -----------------------------

env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path)

# Get API key from environment
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    st.error("Gemini API key not found. Check your .env file.")
    st.stop()

# Configure Gemini API (New SDK)
client = genai.Client(api_key=api_key)

# Supported languages
LANGUAGES = {
    'en': 'English', 'hi': 'Hindi', 'bn': 'Bengali',
    'te': 'Telugu', 'mr': 'Marathi', 'ta': 'Tamil',
    'ur': 'Urdu', 'gu': 'Gujarati', 'ml': 'Malayalam',
    'kn': 'Kannada', 'pa': 'Punjabi',
    'es': 'Spanish', 'fr': 'French', 'de': 'German',
    'zh-CN': 'Chinese (Simplified)', 'ja': 'Japanese',
    'ko': 'Korean', 'ru': 'Russian', 'pt': 'Portuguese',
    'ar': 'Arabic', 'it': 'Italian', 'nl': 'Dutch',
    'tr': 'Turkish'
}

# Speech recognition language codes
SPEECH_CODES = {
    'en': 'en-IN', 'hi': 'hi-IN', 'bn': 'bn-IN',
    'te': 'te-IN', 'mr': 'mr-IN', 'ta': 'ta-IN',
    'ur': 'ur-PK', 'gu': 'gu-IN', 'ml': 'ml-IN',
    'kn': 'kn-IN', 'pa': 'pa-IN',
    'es': 'es-ES', 'fr': 'fr-FR', 'de': 'de-DE',
    'zh-CN': 'zh-CN', 'ja': 'ja-JP', 'ko': 'ko-KR',
    'ru': 'ru-RU', 'pt': 'pt-PT', 'ar': 'ar-SA',
    'it': 'it-IT', 'nl': 'nl-NL', 'tr': 'tr-TR'
}

# Speech recognizer setup
recognizer = sr.Recognizer()


# -----------------------------
# Translate text using Gemini
# -----------------------------

def translate_text(text, source_lang, target_lang):
    """Translate text using Gemini with strict control."""

    try:
        prompt = (
            f"Translate the following {LANGUAGES[source_lang]} "
            f"sentence to {LANGUAGES[target_lang]}.\n\n"
            f"Only return the translated text without any "
            f"explanations or additional words.\n\n"
            f"Sentence: {text}"
        )

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        translated_text = response.text.strip()

        # Ensure no extra words are included
        if ":" in translated_text:
            translated_text = translated_text.split(":", 1)[-1].strip()

        return translated_text

    except Exception as e:
        st.error(f"Translation Error: {str(e)}")
        return None


# -----------------------------
# Text to Speech
# -----------------------------

def text_to_speech(text, lang):
    """Generate audio from translated text."""

    try:
        tts = gtts.gTTS(text, lang=lang)

        audio_buffer = BytesIO()
        tts.write_to_fp(audio_buffer)
        audio_buffer.seek(0)

        return audio_buffer

    except Exception as e:
        st.error(f"TTS Error: {str(e)}")
        return None


# -----------------------------
# Record Audio
# -----------------------------

def record_audio():
    """Records audio until speech pauses."""

    try:
        with sr.Microphone() as source:

            st.info("Recording... Speak now!")

            recognizer.adjust_for_ambient_noise(
                source, duration=0.5
            )

            audio_data = recognizer.listen(
                source,
                timeout=10,
                phrase_time_limit=30
            )

        return audio_data

    except sr.WaitTimeoutError:
        st.error("No speech detected. Please try again.")
        return None

    except Exception as e:
        st.error(f"Recording Error: {str(e)}")
        return None


# -----------------------------
# Main Streamlit Application
# -----------------------------

def main():

    st.title("🎙 Live Speech Translator")

    # Language selection
    col1, col2 = st.columns(2)

    with col1:
        source_lang = st.selectbox(
            "Input Language",
            options=list(LANGUAGES.keys()),
            format_func=lambda x: LANGUAGES[x]
        )

    with col2:
        target_lang = st.selectbox(
            "Target Language",
            options=list(LANGUAGES.keys()),
            format_func=lambda x: LANGUAGES[x]
        )

    # Initialize session state variables
    if 'recording' not in st.session_state:
        st.session_state.recording = False
        st.session_state.audio_data = None
        st.session_state.translation = ""
        st.session_state.original_text = ""
        st.session_state.audio_file = None

    # Recording controls
    if not st.session_state.recording:

        if st.button("🎤 Start Recording"):

            st.session_state.recording = True
            st.session_state.audio_data = None
            st.session_state.translation = ""
            st.session_state.original_text = ""
            st.session_state.audio_file = None

            st.rerun()

    # Record audio
    if st.session_state.recording:

        st.session_state.audio_data = record_audio()
        st.session_state.recording = False

        if st.session_state.audio_data is not None:
            st.success("Recording completed!")

        st.rerun()

    # Stop Recording button and process audio
    if st.session_state.audio_data is not None:

        if st.button("⏹ Stop Recording"):

            try:
                # Speech to Text
                text = recognizer.recognize_google(
                    st.session_state.audio_data,
                    language=SPEECH_CODES[source_lang]
                )

                st.session_state.original_text = text

                # Translate text
                translated = translate_text(
                    text,
                    source_lang,
                    target_lang
                )

                if translated:

                    st.session_state.translation = translated

                    # Convert translation to speech
                    st.session_state.audio_file = text_to_speech(
                        translated,
                        target_lang
                    )

            except sr.UnknownValueError:
                st.error("Could not understand audio")

            except sr.RequestError as e:
                st.error(f"Speech recognition error: {str(e)}")

            except Exception as e:
                st.error(f"Error: {str(e)}")

    # Display Original Text
    if st.session_state.original_text:

        st.subheader("Original Text")

        st.write(
            f"({LANGUAGES[source_lang]}) "
            f"{st.session_state.original_text}"
        )

    # Display Translated Text
    if st.session_state.translation:

        st.subheader("Translated Text")

        st.write(
            f"({LANGUAGES[target_lang]}) "
            f"{st.session_state.translation}"
        )

        # Play translation audio
        if st.session_state.audio_file:

            st.audio(
                st.session_state.audio_file,
                format='audio/mp3'
            )

            # Download button
            st.download_button(
                label="Download Translation Audio",
                data=st.session_state.audio_file,
                file_name=f"translation_{uuid.uuid4().hex}.mp3",
                mime="audio/mp3"
            )


if __name__ == "__main__":
    main()