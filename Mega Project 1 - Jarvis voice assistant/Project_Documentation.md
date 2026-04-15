# Project Documentation: Jarvis Voice Assistant (Ollama)

## 1. Project Overview
This project is a Python-based **Virtual Voice Assistant** named "Jarvis." It leverages modern AI technologies to provide hands-free control over web browsing, music playback, and news updates. It uniquely integrates **Ollama** to run local Large Language Models (LLMs), ensuring privacy and offline-capable AI processing.

---

## 2. Core Features
- **Wake Word Activation:** Listens for the phrase *"Hare Krishna"* to wake up and start accepting commands.
- **Voice Synthesis:** Uses `gTTS` (Google Text-to-Speech) for high-quality, natural-sounding responses.
- **Local AI Integration:** Connects to a local Ollama server running the `tinyllama` model for intelligent, context-aware conversations.
- **Web Automation:** Automatically opens popular websites like Google, YouTube, Facebook, and LinkedIn.
- **Music Library:** A custom library (`musicLibrary.py`) mapping song names to URLs for quick playback.
- **Real-time News:** Fetches the latest Indian news headlines using the NewsAPI.

---

## 3. Technical Architecture

### Key Libraries Used:
- `speech_recognition`: For converting spoken words into text.
- `gtts` & `pygame`: For generating and playing back audio responses.
- `requests`: To communicate with the Ollama API and NewsAPI.
- `pyttsx3`: (Fallback) Offline text-to-speech engine.
- `webbrowser`: To interact with the default system browser.

### Components:
1. **`main.py`**: The central controller containing the recognition loop, command processing logic, and API integrations.
2. **`musicLibrary.py`**: A simple dictionary-based database for music links.
3. **`client.py`**: A utility script for testing or alternative interaction methods.

---

## 4. UI Integration Strategy
To transform this CLI-based script into a modern desktop application, the following strategy is recommended:

### Architecture: Threading
The UI (User Interface) and the Voice Engine must run on separate threads. 
- **Main Thread:** Handles the GUI (Tkinter/PyQt) to keep the window responsive.
- **Background Thread:** Runs the infinite "Listen-Process-Speak" loop.

### Suggested UI Components:
1. **Visual Status Indicator:** A glowing icon or wave animation that changes color when Jarvis is "Listening," "Processing," or "Speaking."
2. **Conversation Log:** A scrolled text area showing the transcript of the user's commands and Jarvis's replies.
3. **Control Panel:** Buttons to manually trigger commands or adjust settings (like volume or AI model).

---

## 5. Setup & Requirements
Ensure you have the following installed:
1. **Python 3.10+**
2. **Ollama:** Installed and running with the command `ollama run tinyllama`.
3. **Dependencies:** Install via `pip install -r requirements.txt`.
4. **API Key:** A valid `newsapi.org` key for the news feature.

---

## 6. Future Enhancements
- **System Control:** Adding capabilities to shut down, restart, or adjust system volume.
- **Email Integration:** Sending quick emails via voice.
- **Modern UI:** Upgrading from Tkinter to **CustomTkinter** for a dark-themed, "Iron Man" inspired aesthetic.
