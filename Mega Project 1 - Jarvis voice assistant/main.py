import speech_recognition as sr
import webbrowser
import pyttsx3
import musicLibrary
import requests
import pygame
import os
import re
import urllib.parse
import time
import sys
from rag_engine import JARVISRag

try:
    from gtts import gTTS
except ImportError:
    print("gtts library not found. Install it using: pip install gtts")
    gTTS = None

try:
    import pywhatkit
except ImportError:
    print("pywhatkit not found. Install it using: pip install pywhatkit")
    pywhatkit = None

try:
    from googlesearch import search
except ImportError:
    print("googlesearch-python not found. Install it using: pip install googlesearch-python")
    search = None

# Configuration
newsapi = "YOUR_NEWSAPI_KEY_HERE"  # Get from https://newsapi.org/
engine = pyttsx3.init()
engine.setProperty('rate', 180)

# Global logic variables
chat_history = []
last_search_results = {}
last_query = ""
search_mode = "none"
rag_manager = JARVISRag()

def speak(text):
    print(f"JARVIS: {text}")
    spoken_text = re.sub(r'[^\x00-\x7F]+', '', text)
    sentences = re.split(r'(?<=[.!?]) +', spoken_text)
    for sentence in sentences:
        if not sentence.strip(): continue
        try:
            tts = gTTS(sentence)
            filename = 'temp_chunk.mp3'
            tts.save(filename) 
            pygame.mixer.init()
            pygame.mixer.music.load(filename)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
            pygame.mixer.music.unload()
            os.remove(filename)
        except Exception:
            engine.say(sentence)
            engine.runAndWait()

def aiProcess(command, system_prompt="You are JARVIS, a helpful assistant. Provide informative but concise explanations."):
    global chat_history
    print("Thinking...")
    url = "http://localhost:11434/api/chat"
    chat_history.append({"role": "user", "content": command})
    if len(chat_history) > 10: chat_history = chat_history[-10:]
    payload = {
        "model": "gemma2:2b",
        "messages": [{"role": "system", "content": system_prompt}] + chat_history,
        "stream": False
    }
    try:
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            result = response.json()['message']['content'].strip()
            chat_history.append({"role": "assistant", "content": result})
            return result
    except Exception: return "System error."

def processCommand(c):
    global last_search_results, last_query, search_mode, rag_manager
    c_lower = c.lower().strip()
    
    def open_url(url):
        print(f"[Action: Opening {url}]")
        try:
            webbrowser.open(url, new=2)
        except Exception:
            os.system(f"start {url}")

    # 1. HARD EXIT LOGIC
    if any(k in c_lower for k in ["goodbye", "thank you", "good night", "abort"]):
        speak("Okay Master, Goodbye. Have a wonderful time.")
        sys.exit()

    # 2. RAG LOGIC (PRIORITY #1) - Detect Link or PDF
    # Check for Link
    if "http" in c_lower or "www." in c_lower or "learn from link" in c_lower:
        urls = re.findall(r'(https?://[^\s]+|www\.[^\s]+)', c_lower)
        if urls:
            url = urls[0]
            if not url.startswith("http"): url = "https://" + url
            speak(f"Understood Master. I am reading and analyzing the content from {url}.")
            success, msg = rag_manager.load_link(url)
            speak(msg)
            return "continue"

    # Check for PDF
    if "pdf" in c_lower or "document" in c_lower or "analyze" in c_lower:
        # Get the directory where main.py is located
        script_dir = os.path.dirname(os.path.abspath(__file__))
        
        # Try to find a filename in the command
        clean_command = re.sub(r'read the|analyze the|read|analyze', '', c, flags=re.IGNORECASE).strip()
        pdf_match = re.search(r'([a-zA-Z0-9_\- ]+\.pdf)', clean_command, re.IGNORECASE)
        
        target_file = None
        if pdf_match:
            potential_file = pdf_match.group(1).strip()
            # Check in script dir first
            full_path = os.path.join(script_dir, potential_file)
            if os.path.exists(full_path):
                target_file = full_path

        # Fallback: Search for ANY pdf in the script directory
        if not target_file:
            all_pdfs = [f for f in os.listdir(script_dir) if f.lower().endswith('.pdf')]
            if all_pdfs:
                target_file = os.path.join(script_dir, all_pdfs[0])

        if target_file and os.path.exists(target_file):
            filename = os.path.basename(target_file)
            speak(f"Analyzing {filename} from {script_dir}. One moment.")
            success, msg = rag_manager.load_pdf(target_file)
            speak(msg)
            return "continue"
        else:
            speak(f"Master, I checked in {script_dir} but couldn't find any PDF file.")
            return "continue"

    if "forget knowledge" in c_lower or "clear brain" in c_lower:
        rag_manager.reset()
        speak("Knowledge base cleared.")
        return "continue"

    # 3. INTERACTIVE SEARCH CHOICES
    if any(word in c_lower for word in ["first", "second", "third", "wikipedia", "britannica"]):
        if search_mode == "youtube" and last_query:
            speak(f"Playing the video for {last_query}.")
            pywhatkit.playonyt(last_query)
            search_mode = "none"
            return "continue"
        elif search_mode == "google" and last_search_results:
            site_choice = next((site for site in last_search_results if site in c_lower), None)
            if site_choice:
                open_url(last_search_results[site_choice]); speak(f"Opening {site_choice}.")
            elif "first" in c_lower:
                open_url(next(iter(last_search_results.values()))); speak("Opening the first result.")
            search_mode = "none"
            return "continue"

    # 4. CORE FEATURES (Email, News, Search)
    if any(k in c_lower for k in ["email", "letter", "gmail"]):
        speak("Drafting sick leave email.")
        email_content = aiProcess("Draft a professional sick leave email.")
        open_url(f"https://mail.google.com/mail/?view=cm&fs=1&su={urllib.parse.quote('Sick Leave')}&body={urllib.parse.quote(email_content)}")
        return "continue"

    if "play" in c_lower:
        query = c_lower.replace("play", "").replace("on youtube", "").strip()
        last_query = query; search_mode = "youtube"
        open_url(f"https://www.youtube.com/results?search_query={query}")
        speak(f"Finding videos for {query}. Which one to play?")
        return "continue"

    if "search" in c_lower or "what is" in c_lower or "tell me about" in c_lower:
        query = c_lower.replace("search for", "").replace("search", "").replace("tell me about", "").replace("what is", "").strip()
        last_query = query; search_mode = "google"
        open_url(f"https://www.google.com/search?q={query}")
        summary = aiProcess(f"Summarize in 3 sentences: {query}")
        speak(summary)
        return "continue"

    if "news" in c_lower or "headlines" in c_lower:
        try:
            r = requests.get(f"https://newsapi.org/v2/top-headlines?country=in&apiKey={newsapi}")
            articles = r.json().get('articles', [])
            if articles:
                speak("Top headlines:")
                for article in articles[:3]: speak(article['title'])
        except Exception: speak("News service unavailable.")
        return "continue"

    # 5. SITE OPENER
    sites = {"wikipedia": "https://en.wikipedia.org/wiki/", "google": "https://google.com/search?q=", "youtube": "https://youtube.com/results?search_query=", "github": "https://github.com"}
    for site, base_url in sites.items():
        if f"open {site}" in c_lower or (site in c_lower and "open" in c_lower):
            query = c_lower.replace(f"open {site}", "").replace("open", "").replace(site, "").strip()
            open_url(base_url + urllib.parse.quote(query)) if query and "=" in base_url else open_url(base_url)
            speak(f"Opening {site}")
            return "continue"

    # 6. FINAL AI CHECK (RAG vs Standard)
    if "stop" in c_lower or "sleep" in c_lower:
        speak("Going to sleep mode."); return "break"
    else:
        # HIGH ACCURACY RAG CHECK - This is the retrieval logic
        if rag_manager.vector_store:
            print(f"\n[JARVIS Logic: Fetching relevant facts from {rag_manager.active_source or 'PDF'}...]")
            rag_res = rag_manager.ask(c)
            
            # If the RAG found an answer in the PDF
            if rag_res and "don't have" not in rag_res['answer'].lower():
                speak(f"(Source: {rag_res['source']}) " + rag_res['answer'])
                return "continue"
            else:
                print("[JARVIS Logic: Fact not found in PDF. Switching to General AI...]")
        
        # Standard AI if no RAG or fact not in document
        res = aiProcess(c)
        speak(res)
    return "continue"

if __name__ == "__main__":
    speak("Haare Krishna Prabhuji...") 
    r = sr.Recognizer()
    with sr.Microphone() as source: r.adjust_for_ambient_noise(source, duration=1.0)
    is_sleeping = True
    while True:
        if is_sleeping: print("\n[Status: Waiting for Wake Word 'Hare Krishna']")
        try:
            with sr.Microphone() as source:
                audio = r.listen(source, timeout=5, phrase_time_limit=3)
            word = r.recognize_google(audio).lower()
            if "hare krishna" in word:
                is_sleeping = False; speak("Yes Master")
                last_interaction_time = time.time()
                while True:
                    if time.time() - last_interaction_time > 600:
                        speak("Going to sleep."); is_sleeping = True; break
                    print(f"\n[Status: Active - {int(600 - (time.time() - last_interaction_time))}s left]")
                    with sr.Microphone() as source:
                        try:
                            audio = r.listen(source, timeout=5, phrase_time_limit=10)
                            command = r.recognize_google(audio)
                            print(f"YOU: {command}")
                            last_interaction_time = time.time()
                            if processCommand(command) == "break":
                                is_sleeping = True; break
                        except Exception: continue
        except Exception: continue
