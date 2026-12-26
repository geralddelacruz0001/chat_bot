# testing_gui.py
# Neon Cyberpunk GUI Test Tool para sa Groq API (with Voice)

import os
import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox
from dotenv import load_dotenv
from groq import Groq
from PIL import Image, ImageTk, ImageEnhance
import subprocess
import sys
from pathlib import Path

# Voice libraries
import speech_recognition as sr
import pyttsx3

load_dotenv()
MODEL = "openai/gpt-oss-120b"
BG_IMAGE = "bg.png"

# --- PATH CONFIG ---
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
AI_ASSIST_DIR = PROJECT_ROOT / "ai_assit"
AI_PROMPT_SCRIPT = AI_ASSIST_DIR / "ai_prompt.py"

# --- CYBERPUNK THEME COLORS ---
BG_COLOR = "#0a0a1a"
NEON_CYAN = "#00f3ff"
NEON_PINK = "#ff00e4"
TEXT_COLOR = "#e0e0e0"
PANEL_BG = "#12122b"


class ChatbotGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("auto-D")
        self.root.geometry("900x850")
        self.root.configure(bg=BG_COLOR)

        # --- Groq / Chat State ---
        self.client = None
        self.messages = []

        # --- Voice State ---
        self.tts_enabled = True
        self.tts_engine = None
        self.recognizer = None
        self.mic = None

        # --- AI Prompt Subprocess State ---
        self.ai_process = None
        self.ai_reader_thread = None

        # --- Delete Workflow State ---
        self.delete_state = None
        self.delete_count = 0
        self.delete_files = []

        # --- Init Sequence ---
        self._init_voice_engine()
        self._setup_background()
        self._build_ui()
        self._init_client()

    # ------------------------------------------------------------------
    # VOICE INIT
    # ------------------------------------------------------------------
    def _init_voice_engine(self):
        try:
            self.tts_engine = pyttsx3.init()
            print("TTS Engine initialized.")
        except Exception as e:
            print(f"TTS Init Error: {e}")
            self.tts_engine = None

        try:
            self.recognizer = sr.Recognizer()
            self.recognizer.energy_threshold = 300
            self.recognizer.dynamic_energy_threshold = True
            self.recognizer.pause_threshold = 1.0
            print("Speech Recognizer initialized.")
        except Exception as e:
            print(f"Recognizer Init Error: {e}")
            self.recognizer = None

    # ------------------------------------------------------------------
    # DELETE WORKFLOW
    # ------------------------------------------------------------------
    def start_delete_workflow(self):
        self.delete_state = "count"
        self.delete_count = 0
        self.delete_files = []
        self._append("AI", "Ilang files ang gusto mong burahin?")

    def handle_delete_workflow(self, text):
        answer = text.strip()

        # STEP 1: Bilang ng files
        if self.delete_state == "count":
            if not answer.isdigit():
                self._append("AI", "Pakilagay ang bilang gamit ang numero.")
                return True
            count = int(answer)
            if count < 1 or count > 50:
                self._append("AI", "Pumili ng bilang mula 1 hanggang 50.")
                return True
            self.delete_count = count
            self.delete_state = "filenames"
            self._append(
                "AI",
                f"Anong pangalan ng {count} files ang gusto mong burahin? "
                "Paghiwalayin gamit ang comma."
            )
            return True

        # STEP 2: Filenames
        if self.delete_state == "filenames":
            filenames = [name.strip() for name in answer.split(",") if name.strip()]
            if len(filenames) != self.delete_count:
                self._append("AI", f"Kailangan eksaktong {self.delete_count} filenames.")
                return True
            if len(set(filenames)) != len(filenames):
                self._append("AI", "May duplicate na filename. Ulitin natin.")
                return True

            protected = {
                "ai_runner.py",
                "file_deleter.py",
                "file_deleter1.py",
                "ai_prompt.py",
            }
            for filename in filenames:
                if (
                    filename in protected
                    or os.path.basename(filename) != filename
                    or filename in {".", ".."}
                ):
                    self._append(
                        "AI",
                        f"Invalid o protected filename: {filename}. Ibigay muli ang filenames."
                    )
                    return True
                filepath = AI_ASSIST_DIR / filename
                if not filepath.is_file() or filepath.is_symlink():
                    self._append(
                        "AI",
                        f"File not found o hindi valid: {filename}. Ibigay muli ang filenames."
                    )
                    return True

            self.delete_files = filenames
            self.delete_state = "confirm"
            preview = "\n".join(f"{i}. {name}" for i, name in enumerate(filenames, 1))
            self._append(
                "AI",
                f"Mga file na buburahin:\n\n{preview}\n\n"
                "Sigurado ka bang itutuloy? Type YES para magpatuloy o NO para kanselahin."
            )
            return True

        # STEP 3: Confirm
        if self.delete_state == "confirm":
            if answer.upper() == "NO":
                self.delete_state = None
                self.delete_files = []
                self._append("AI", "Deletion cancelled.")
                return True
            if answer.upper() != "YES":
                self._append("AI", "Type YES or NO.")
                return True
            self.delete_state = None
            self._execute_file_deletion()
            return True

        return False

    def _execute_file_deletion(self):
        script = AI_ASSIST_DIR / "file_deleter.py"
        if not script.is_file():
            self._append("ERROR", "file_deleter.py not found.")
            self.delete_files = []
            return

        protected = {
            "ai_runner.py",
            "file_deleter.py",
            "file_deleter1.py",
            "ai_prompt.py",
        }
        for filename in self.delete_files:
            filepath = AI_ASSIST_DIR / filename
            if (
                filename in protected
                or filepath.is_symlink()
                or not filepath.is_file()
                or filepath.resolve().parent != AI_ASSIST_DIR.resolve()
            ):
                self._append("ERROR", f"File validation failed: {filename}")
                self.delete_files = []
                return

        command = [sys.executable, str(script), "--confirmed", *self.delete_files]
        try:
            result = subprocess.run(
                command, cwd=str(AI_ASSIST_DIR),
                capture_output=True, text=True, timeout=30
            )
            self._append(
                "SYSTEM",
                f"Exit code: {result.returncode}\n\n"
                f"STDOUT:\n{result.stdout or '(empty)'}\n\n"
                f"STDERR:\n{result.stderr or '(empty)'}"
            )
            if result.returncode == 0:
                self._append("AI", "File deletion completed successfully.")
            else:
                self._append("AI", "May error habang nagde-delete ng files.")
        except subprocess.TimeoutExpired:
            self._append("ERROR", "Deletion process timed out.")
        except Exception as error:
            self._append("ERROR", str(error))
        finally:
            self.delete_files = []

    # ------------------------------------------------------------------
    # BACKGROUND
    # ------------------------------------------------------------------
    def _setup_background(self):
        self.bg_photo = None
        if os.path.exists(BG_IMAGE):
            try:
                img = Image.open(BG_IMAGE)
                img = img.resize((900, 850), Image.Resampling.LANCZOS)
                enhancer = ImageEnhance.Brightness(img)
                img = enhancer.enhance(0.3)
                self.bg_photo = ImageTk.PhotoImage(img)
                bg_label = tk.Label(self.root, image=self.bg_photo)
                bg_label.place(x=0, y=0, relwidth=1, relheight=1)
            except Exception as e:
                print(f"Error loading background: {e}")
                self.root.configure(bg=BG_COLOR)
        else:
            print(f"Info: Walang nahanap na {BG_IMAGE}. Gumagamit ng default dark theme.")

    # ------------------------------------------------------------------
    # UI BUILD
    # ------------------------------------------------------------------
    def _build_ui(self):
        # Status Bar
        self.status_var = tk.StringVar(value="Initializing...")
        self.status_label = tk.Label(
            self.root, textvariable=self.status_var, anchor="w",
            bg=PANEL_BG, fg=NEON_CYAN, relief="flat",
            font=("Consolas", 10, "bold"), padx=10, pady=5
        )
        self.status_label.pack(fill="x", side="top")

        # Chat Display
        display_frame = tk.Frame(self.root, bg=PANEL_BG, bd=2, relief="solid")
        display_frame.pack(fill="both", expand=True, padx=15, pady=15)
        self.chat_display = scrolledtext.ScrolledText(
            display_frame, wrap=tk.WORD, state="disabled",
            font=("Consolas", 11), bg="#0d0d1a", fg=TEXT_COLOR,
            insertbackground=NEON_CYAN, selectbackground=NEON_PINK
        )
        self.chat_display.pack(fill="both", expand=True, padx=5, pady=5)
        self.chat_display.tag_config("YOU", foreground=NEON_PINK, font=("Consolas", 11, "bold"))
        self.chat_display.tag_config("AI", foreground=NEON_CYAN, font=("Consolas", 11, "bold"))
        self.chat_display.tag_config("SYSTEM", foreground="#888888", font=("Consolas", 9, "italic"))
        self.chat_display.tag_config("ERROR", foreground="#ff4444", font=("Consolas", 10, "bold"))

        # Input Area
        input_frame = tk.Frame(self.root, bg=BG_COLOR)
        input_frame.pack(fill="x", padx=15, pady=(0, 10))
        self.entry = tk.Entry(
            input_frame, font=("Consolas", 12), bg=PANEL_BG, fg=TEXT_COLOR,
            insertbackground=NEON_CYAN, relief="solid", bd=2
        )
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 10), ipady=5)
        self.entry.bind("<Return>", lambda e: self.send_message())
        send_btn = tk.Button(
            input_frame, text="SEND", command=self.send_message,
            bg=NEON_PINK, fg="white", font=("Consolas", 10, "bold"),
            relief="flat", padx=20, pady=5, activebackground="#cc00b6"
        )
        send_btn.pack(side="right")

        # Voice Row
        voice_frame = tk.Frame(self.root, bg=BG_COLOR)
        voice_frame.pack(fill="x", padx=15, pady=(0, 10))
        self.voice_btn = tk.Button(
            voice_frame, text="🎤 VOICE INPUT", command=self.start_voice_input,
            bg="#2a2a4a", fg=NEON_CYAN, font=("Consolas", 10, "bold"),
            relief="solid", bd=1, padx=15, pady=5, activebackground="#3a3a5a"
        )
        self.voice_btn.pack(side="left", padx=(0, 10))
        self.tts_btn = tk.Button(
            voice_frame, text="🔊 TTS: ON", command=self.toggle_tts,
            bg="#2a2a4a", fg="#00ff88", font=("Consolas", 10, "bold"),
            relief="solid", bd=1, padx=15, pady=5, activebackground="#3a3a5a"
        )
        self.tts_btn.pack(side="left")

        # Button Row
        btn_frame = tk.Frame(self.root, bg=BG_COLOR)
        btn_frame.pack(fill="x", padx=15, pady=(0, 10))
        test_btn = tk.Button(
            btn_frame, text="⚡ RUN 5-TEST SUITE", command=self.run_tests,
            bg=NEON_CYAN, fg="black", font=("Consolas", 10, "bold"),
            relief="flat", padx=15, pady=5, activebackground="#00c2cc"
        )
        test_btn.pack(side="left", padx=(0, 10))
        clear_btn = tk.Button(
            btn_frame, text="🗑 CLEAR CHAT", command=self.clear_chat,
            bg=PANEL_BG, fg=NEON_PINK, font=("Consolas", 10, "bold"),
            relief="solid", bd=1, padx=15, pady=5, activebackground="#1a1a3a"
        )
        clear_btn.pack(side="left", padx=(0, 10))
        self.ai_btn = tk.Button(
            btn_frame, text="🤖 START ai_prompt.py", command=self.start_ai_prompt,
            bg="#ff8800", fg="black", font=("Consolas", 10, "bold"),
            relief="flat", padx=15, pady=5, activebackground="#cc6d00"
        )
        self.ai_btn.pack(side="left", padx=(0, 10))
        self.ai_stop_btn = tk.Button(
            btn_frame, text="⏹ STOP ai_prompt", command=self.stop_ai_prompt,
            bg="#550000", fg="white", font=("Consolas", 10, "bold"),
            relief="flat", padx=15, pady=5, activebackground="#880000",
            state="disabled"
        )
        self.ai_stop_btn.pack(side="left")

        # AI Prompt Console Row
        ai_console_frame = tk.Frame(self.root, bg=BG_COLOR)
        ai_console_frame.pack(fill="x", padx=15, pady=(0, 15))
        ai_label = tk.Label(
            ai_console_frame, text="ai_prompt>",
            bg=BG_COLOR, fg="#ff8800", font=("Consolas", 11, "bold")
        )
        ai_label.pack(side="left", padx=(0, 8))
        self.ai_entry = tk.Entry(
            ai_console_frame, font=("Consolas", 11), bg="#1a1a0a", fg="#ffcc66",
            insertbackground="#ff8800", relief="solid", bd=2
        )
        self.ai_entry.pack(side="left", fill="x", expand=True, padx=(0, 10), ipady=4)
        self.ai_entry.bind("<Return>", lambda e: self.send_to_ai_prompt())
        ai_send_btn = tk.Button(
            ai_console_frame, text="SEND TO AI", command=self.send_to_ai_prompt,
            bg="#ff8800", fg="black", font=("Consolas", 10, "bold"),
            relief="flat", padx=15, pady=4, activebackground="#cc6d00"
        )
        ai_send_btn.pack(side="right")

    # ------------------------------------------------------------------
    # CLIENT INIT
    # ------------------------------------------------------------------
    def _list_ai_assist_files(self):
        if not AI_ASSIST_DIR.exists():
            self._append("SYSTEM", f"⚠️ Folder not found: {AI_ASSIST_DIR}")
            return
        files = sorted(f.name for f in AI_ASSIST_DIR.glob("*.py"))
        files_str = ", ".join(files)
        self._append("SYSTEM", f"📁 ai_assist files ({len(files)}): {files_str}")

    def _init_client(self):
        self._list_ai_assist_files()
        key = os.getenv("GROQ_API_KEY")
        if not key:
            self.status_var.set("❌ GROQ_API_KEY not found in .env")
            self._append("SYSTEM", "ERROR: No API key. Create .env with GROQ_API_KEY=gsk_...")
            return
        if not key.startswith("gsk_"):
            self.status_var.set("⚠️ Key does not start with gsk_")
        self.client = Groq(api_key=key)
        self.messages = [{"role": "system", "content": "You are a helpful assistant."}]
        self.status_var.set(f"✅ Client ready | Model: {MODEL}")
        self._append("SYSTEM", f"System Ready. Model: {MODEL}")

    def _append(self, role, text):
        self.chat_display.config(state="normal")
        self.chat_display.insert("end", f"[{role}]\n", role)
        self.chat_display.insert("end", f"{text}\n\n")
        self.chat_display.see("end")
        self.chat_display.config(state="disabled")

    # ------------------------------------------------------------------
    # VOICE FUNCTIONS
    # ------------------------------------------------------------------
    def toggle_tts(self):
        self.tts_enabled = not self.tts_enabled
        if self.tts_enabled:
            self.tts_btn.config(text="🔊 TTS: ON", fg="#00ff88")
            self.status_var.set("🔊 TTS Enabled")
        else:
            self.tts_btn.config(text="🔇 TTS: OFF", fg="#888888")
            self.status_var.set("🔇 TTS Disabled")

    def _speak_text(self, text):
        if not self.tts_enabled or not self.tts_engine:
            return
        try:
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
        except Exception as e:
            print(f"TTS Error: {e}")

    def _do_voice_input(self):
        if not self.recognizer:
            self.root.after(0, lambda: self.status_var.set("❌ Speech Recognizer not available"))
            return
        try:
            with sr.Microphone() as source:
                self.root.after(0, lambda: self.status_var.set("🎤 Listening... (speak now)"))
                self.root.after(0, lambda: self.voice_btn.config(text="🎤 LISTENING...", bg="#4a2a2a"))
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
            self.root.after(0, lambda: self.status_var.set("⏳ Recognizing..."))
            text = self.recognizer.recognize_google(audio, language="en-US")

            def _on_success():
                self.status_var.set("✅ Voice recognized")
                self.voice_btn.config(text="🎤 VOICE INPUT", bg="#2a2a4a")
                self.entry.delete(0, "end")
                self.entry.insert(0, text)
                self.send_message()
            self.root.after(0, _on_success)
        except sr.WaitTimeoutError:
            self.root.after(0, lambda: self.status_var.set("⏰ No speech detected"))
            self.root.after(0, lambda: self.voice_btn.config(text="🎤 VOICE INPUT", bg="#2a2a4a"))
        except sr.UnknownValueError:
            self.root.after(0, lambda: self.status_var.set("❓ Could not understand audio"))
            self.root.after(0, lambda: self.voice_btn.config(text="🎤 VOICE INPUT", bg="#2a2a4a"))
        except Exception as e:
            self.root.after(0, lambda: self.status_var.set(f"❌ Voice Error: {type(e).__name__}"))
            self.root.after(0, lambda: self.voice_btn.config(text="🎤 VOICE INPUT", bg="#2a2a4a"))
            self.root.after(0, lambda: self._append("ERROR", f"Voice Error: {str(e)}"))

    def start_voice_input(self):
        if not self.recognizer:
            messagebox.showerror("Error", "Speech Recognition not initialized.")
            return
        self.voice_btn.config(state="disabled")

        def _run():
            self._do_voice_input()
            self.root.after(0, lambda: self.voice_btn.config(state="normal"))
        threading.Thread(target=_run, daemon=True).start()

    # ------------------------------------------------------------------
    # CHAT FUNCTIONS
    # ------------------------------------------------------------------
    def send_message(self):
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self._append("YOU", text)

        # Continue existing delete conversation
        if self.delete_state is not None:
            if text.lower() in {"cancel", "stop", "exit"}:
                self.delete_state = None
                self.delete_files = []
                self.delete_count = 0
                self._append("AI", "Deletion cancelled.")
                return
            self.handle_delete_workflow(text)
            return

        # Detect delete request
        delete_keywords = (
            "delete files", "delete file", "remove files", "remove file",
            "burahin ang files", "burahin ang file", "mag delete", "mag-delete",
            "magbura", "mag burahan",
        )
        if any(keyword in text.lower() for keyword in delete_keywords):
            self.start_delete_workflow()
            return

        # Normal Groq chat
        if not self.client:
            self._append("ERROR", "Groq client is not initialized.")
            return
        self.messages.append({"role": "user", "content": text})
        self.status_var.set("⏳ Waiting for AI...")
        threading.Thread(target=self._call_api, daemon=True).start()

    def _call_api(self):
        try:
            resp = self.client.chat.completions.create(
                model=MODEL, messages=self.messages, temperature=0.7
            )
            reply = resp.choices[0].message.content
            self.messages.append({"role": "assistant", "content": reply})
            self.root.after(0, lambda: self._append("AI", reply))
            self.root.after(0, lambda: self.status_var.set("✅ Response received"))
            if self.tts_enabled:
                threading.Thread(target=self._speak_text, args=(reply,), daemon=True).start()
        except Exception as e:
            self.root.after(0, lambda: self._append("ERROR", str(e)))
            self.root.after(0, lambda: self.status_var.set(f"❌ {type(e).__name__}"))

    def clear_chat(self):
        self.chat_display.config(state="normal")
        self.chat_display.delete("1.0", "end")
        self.chat_display.config(state="disabled")
        self.messages = [{"role": "system", "content": "You are a helpful assistant."}]
        self.status_var.set("Chat cleared")

    def run_tests(self):
        if not self.client:
            messagebox.showerror("Error", "Client not initialized.")
            return
        self._append("SYSTEM", "=" * 40)
        self._append("SYSTEM", "Initiating 5-Test Suite Sequence...")
        threading.Thread(target=self._execute_tests, daemon=True).start()

    def _execute_tests(self):
        prompts = [
            "Say 'hello' in one word.",
            "What is 2+2? Answer with just the number.",
            "What is the capital of France? One word.",
            "Translate 'good morning' to Tagalog.",
            "Reply with exactly: TEST_OK",
        ]
        test_msgs = [{"role": "system", "content": "Answer briefly."}]
        passed = 0
        for i, p in enumerate(prompts, 1):
            self.root.after(0, lambda i=i, p=p: self._append("SYSTEM", f"Test {i}/5: {p}"))
            try:
                test_msgs.append({"role": "user", "content": p})
                resp = self.client.chat.completions.create(
                    model=MODEL, messages=test_msgs,
                    temperature=0.0, max_tokens=60,
                )
                reply = resp.choices[0].message.content
                test_msgs.append({"role": "assistant", "content": reply})
                passed += 1
                self.root.after(0, lambda r=reply: self._append("SYSTEM", f"  ✅ Result: {r}"))
            except Exception as e:
                self.root.after(0, lambda e=e: self._append("ERROR", f"  ❌ Failed: {e}"))
        summary = f"{passed}/5 Tests Passed"
        self.root.after(0, lambda: self._append("SYSTEM", "=" * 40))
        self.root.after(0, lambda: self._append("SYSTEM", f"FINAL RESULT: {summary}"))
        self.root.after(0, lambda: self.status_var.set(f"🏁 {summary}"))

    # ------------------------------------------------------------------
    # AI_PROMPT.PY INTERACTIVE LAUNCHER
    # ------------------------------------------------------------------
    def start_ai_prompt(self):
        if self.ai_process is not None and self.ai_process.poll() is None:
            messagebox.showinfo("Info", "ai_prompt.py is already running.")
            return
        if not AI_PROMPT_SCRIPT.exists():
            messagebox.showerror("Error", f"Hindi mahanap:\n{AI_PROMPT_SCRIPT}")
            return
        self.status_var.set("🚀 Starting ai_prompt.py (interactive)...")
        self._append("SYSTEM", f"Launching interactive: {AI_PROMPT_SCRIPT}")
        self._append("SYSTEM", "Type commands below (e.g. 'listahan', 'basahin file_deleter.py', 'patakbuhin file_deleter.py interactive', 'exit').")
        try:
            self.ai_process = subprocess.Popen(
                [sys.executable, "-u", str(AI_PROMPT_SCRIPT)],
                cwd=str(AI_ASSIST_DIR),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
        except Exception as e:
            self._append("ERROR", f"Launch error: {e}")
            self.status_var.set(f"❌ {type(e).__name__}")
            self.ai_process = None
            return
        self.ai_btn.config(state="disabled")
        self.ai_stop_btn.config(state="normal")
        self.ai_reader_thread = threading.Thread(target=self._read_ai_output, daemon=True)
        self.ai_reader_thread.start()

    def _read_ai_output(self):
        proc = self.ai_process
        if not proc or not proc.stdout:
            return
        try:
            for line in proc.stdout:
                line = line.rstrip("\n")
                if line:
                    self.root.after(0, lambda l=line: self._append("SYSTEM", f"  {l}"))
        except Exception as e:
            self.root.after(0, lambda e=e: self._append("ERROR", f"Reader error: {e}"))
        finally:
            proc.wait()
            rc = proc.returncode
            self.ai_process = None
            self.root.after(0, lambda: self._append("SYSTEM", f"─── ai_prompt.py exited (code {rc}) ───"))
            self.root.after(0, lambda: self.status_var.set(f"ai_prompt.py stopped (exit {rc})"))
            self.root.after(0, lambda: self.ai_btn.config(state="normal"))
            self.root.after(0, lambda: self.ai_stop_btn.config(state="disabled"))

    def send_to_ai_prompt(self):
        text = self.ai_entry.get().strip()
        if not text:
            return
        if self.ai_process is None or self.ai_process.poll() is not None:
            self._append("ERROR", "ai_prompt.py is not running. Click START first.")
            return
        try:
            self.ai_process.stdin.write(text + "\n")
            self.ai_process.stdin.flush()
            self.ai_entry.delete(0, "end")
            self._append("YOU", text)
        except Exception as e:
            self._append("ERROR", f"Send error: {e}")

    def stop_ai_prompt(self):
        if self.ai_process is None or self.ai_process.poll() is not None:
            return
        self._append("SYSTEM", "⏹ Sending SIGTERM to ai_prompt.py...")
        try:
            self.ai_process.terminate()
            try:
                self.ai_process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.ai_process.kill()
        except Exception as e:
            self._append("ERROR", f"Stop error: {e}")


if __name__ == "__main__":
    print(f"AI_ASSIST_DIR = {AI_ASSIST_DIR}")
    print(f"Exists: {AI_ASSIST_DIR.exists()}")
    print(f"Script exists: {AI_PROMPT_SCRIPT.exists()}")

    root = tk.Tk()
    app = ChatbotGUI(root)
    root.mainloop()