# VoiceForge AI — Local Voice-Powered Agent

VoiceForge AI is a powerful, locally-hosted AI agent that accepts audio input, accurately classifies your intent, executes the appropriate local tools, and displays the entire pipeline's results in a sleek, modern Streamlit UI.

## Features & Supported Intents
- **Audio Input & STT**: Accepts direct microphone voice recording or audio file uploads (.wav, .mp3, etc.) and accurately transcribes them to text.
- **Create a File**: "Create a text file with meeting notes."
- **Write Code**: "Write a Python program to calculate factorial" or "Create a C++ program for adding two numbers."
- **Summarize Text**: "Summarize this long text document."
- **General Chat**: "What is machine learning?"

### Bonus Features Implemented 🚀
1. **Compound Commands**: Supports multiple, distinct commands in one audio input (handled under the hood via a robust LLM prompt parsing).
2. **Human-in-the-Loop**: A user confirmation prompt blocks file operations until actively approved, ensuring complete safety. 
3. **Graceful Degradation**: Smoothly handles unintelligible audio or unmapped intents with comprehensive error alerts and tool fallbacks.
4. **Memory (Session History)**: Maintains a persistent history of transcribed commands, intents, and execution status throughout your session.
5. **Model Benchmarking**: Logs and visually displays execution time for Speech-to-Text and LLM Intent analysis in the UI.

## Architecture Explanation

1. **Frontend UI (`app.py`)**: Built with Streamlit, providing a premium, glassmorphic design. Handles user input (mic/file), displays pipeline status, requires human-in-the-loop confirmation before file creation, and visualizes output and benchmarking data.
2. **Speech-to-Text (`stt.py`)**: Uses the `faster-whisper` library to transcribe audio locally. Audio buffers from Streamlit are fed into the loaded model, yielding raw text and detailed duration/language metrics.
3. **Intent Understanding (`llm.py`)**: The transcribed text is sent to a localized LLM via `ollama`. Armed with a highly specific system prompt, the LLM maps the transcription into a precise JSON structure, categorizing intents (Code generation, File creation, Summarization, or Chat).
4. **Tool Execution (`router.py`)**: A secure execution layer. It interprets the JSON output and routes to specific Python handlers. All file outputs (texts, CSVs, code) are strictly sandboxed inside the isolated `output/` directory to prevent system overrides.

## Models Chosen & Hardware Considerations

### STT: Whisper
- **Model:** `faster-whisper` (`small` size)
- **Workaround:** Configured with `device="cpu"` and `compute_type="int8"`. This aggressive quantization allows for remarkably fast and accurate local transcriptions even on devices without dedicated powerful GPUs, ensuring maximum compatibility. 

### LLM: Ollama
- **Model:** Default configured to `llama3.2:1b` for maximum speed and localized inference.
- **Workaround:** To avoid hallucinated structures, a customized JSON repair mechanism (`_repair_json`) is implemented to correct improperly escaped outputs commonly encountered in small parameter models. 

*(Note: If your local machine experiences extreme slowdowns, you can safely swap out the Whisper pipeline in `stt.py` with Groq/OpenAI APIs, and the Ollama LLM with cloud alternatives. We chose a full local stack to ensure absolute privacy and zero recurring costs.)*

## Setup Instructions

### Prerequisites
1. **Python 3.9+**
2. **Ollama**: Download and install from [ollama.com](https://ollama.com).

### Installation
1. Clone this repository and navigate to the project root.
2. Initialize and activate a virtual environment (optional but recommended):
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows use: .venv\Scripts\activate
   ```
3. Install the Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Pull the required models using Ollama:
   ```bash
   ollama pull llama3.2:1b
   ```

### Running the Application
Launch the Streamlit dashboard:
```bash
streamlit run app.py
```
Open the provided Local URL in your browser (usually `http://localhost:8501`).

## Directory Structure
- `app.py`: Main Streamlit web UI.
- `llm.py`: Intelligent prompt routing and JSON schema checking via Ollama.
- `router.py`: Tool mapping and isolated file operations.
- `stt.py`: Transcription layer via faster-whisper.
- `output/`: Directory where all securely-generated local files are populated.
- `requirements.txt`: Needed libraries.

## Deliverables Checklist
- [x] Create a public GitHub repository with this README.
- [ ] Record a 2-3 minute Video Demo displaying at least two intent formats, and publish it as an Unlisted YouTube link.
- [ ] Write a Technical Article explaining the architecture, model choices, and challenges faced (Substack/Medium/Dev.to).
- [ ] Submit all links through the official form.
