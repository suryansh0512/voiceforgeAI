import streamlit as st
import tempfile
import os
import time
import json
from datetime import datetime

from stt import transcribe_audio
from llm import analyze_intent
from router import ToolRouter

# ─── Configuration ────────────────────────────────────────────────────────────
OUTPUT_DIR = "output"
router = ToolRouter(output_dir=OUTPUT_DIR)

st.set_page_config(
    page_title="VoiceForge AI — Voice-Powered Code & File Agent",
    page_icon="🔊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Premium CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
    --bg-primary: #060a13;
    --bg-secondary: #0c1220;
    --bg-card: rgba(15, 23, 42, 0.65);
    --bg-card-hover: rgba(25, 35, 55, 0.85);
    --border: rgba(255, 255, 255, 0.06);
    --border-active: rgba(99, 102, 241, 0.4);
    --accent: #6366f1;
    --accent-blue: #3b82f6;
    --accent-cyan: #06b6d4;
    --accent-green: #10b981;
    --accent-amber: #f59e0b;
    --accent-red: #ef4444;
    --accent-purple: #8b5cf6;
    --text-primary: #f1f5f9;
    --text-secondary: #64748b;
    --text-muted: #475569;
    --glow-primary: rgba(99, 102, 241, 0.15);
    --glow-green: rgba(16, 185, 129, 0.15);
    --glow-cyan: rgba(6, 182, 212, 0.1);
    --radius: 16px;
}

/* ── Animated Background ── */
.stApp {
    background: var(--bg-primary);
    background-image:
        radial-gradient(ellipse 80% 50% at 20% -10%, rgba(99, 102, 241, 0.12) 0%, transparent 60%),
        radial-gradient(ellipse 60% 40% at 80% 110%, rgba(6, 182, 212, 0.08) 0%, transparent 50%),
        radial-gradient(circle at 50% 50%, rgba(139, 92, 246, 0.04) 0%, transparent 40%);
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: var(--text-primary);
}

/* ── Hero ── */
.hero-container {
    padding: 1.5rem 0 0.5rem 0;
}
.hero-title {
    font-size: 2.6rem;
    font-weight: 800;
    background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 25%, #06b6d4 55%, #3b82f6 80%, #6366f1 100%);
    background-size: 200% auto;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: shimmerText 5s ease-in-out infinite;
    letter-spacing: -0.03em;
    margin-bottom: 0;
    line-height: 1.2;
}
@keyframes shimmerText {
    0%, 100% { background-position: 0% center; }
    50% { background-position: 200% center; }
}
.hero-subtitle {
    color: var(--text-secondary);
    font-size: 1rem;
    font-weight: 400;
    margin-top: 0.35rem;
    letter-spacing: 0.01em;
}
.hero-divider {
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(99, 102, 241, 0.3), rgba(6, 182, 212, 0.2), transparent);
    margin: 1rem 0 1.5rem 0;
    border: none;
}

/* ── Glassmorphic Cards ── */
.g-card {
    background: var(--bg-card);
    backdrop-filter: blur(20px);
    -webkit-backdrop-filter: blur(20px);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1.5rem;
    margin-bottom: 1rem;
    transition: all 0.35s cubic-bezier(0.4, 0, 0.2, 1);
    position: relative;
    overflow: hidden;
}
.g-card::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 1px;
    background: linear-gradient(90deg, transparent, rgba(99, 102, 241, 0.4), transparent);
    opacity: 0;
    transition: opacity 0.35s ease;
}
.g-card:hover {
    border-color: var(--border-active);
    box-shadow: 0 8px 32px var(--glow-primary), 0 0 0 1px rgba(99, 102, 241, 0.1);
}
.g-card:hover::before {
    opacity: 1;
}

/* ── Section Headers ── */
.section-header {
    font-size: 0.7rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.14em;
    color: var(--text-secondary);
    margin-bottom: 0.85rem;
    display: flex;
    align-items: center;
    gap: 8px;
}
.section-header .icon {
    font-size: 0.9rem;
}

/* ── Status Badges ── */
.badge {
    display: inline-flex;
    align-items: center;
    padding: 4px 14px;
    border-radius: 9999px;
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    transition: all 0.25s ease;
}
.badge-blue {
    background: rgba(59, 130, 246, 0.12);
    color: #60a5fa;
    border: 1px solid rgba(59, 130, 246, 0.2);
    box-shadow: 0 0 12px rgba(59, 130, 246, 0.08);
}
.badge-green {
    background: rgba(16, 185, 129, 0.12);
    color: #34d399;
    border: 1px solid rgba(16, 185, 129, 0.2);
    box-shadow: 0 0 12px rgba(16, 185, 129, 0.08);
}
.badge-amber {
    background: rgba(245, 158, 11, 0.12);
    color: #fbbf24;
    border: 1px solid rgba(245, 158, 11, 0.2);
    box-shadow: 0 0 12px rgba(245, 158, 11, 0.08);
}
.badge-red {
    background: rgba(239, 68, 68, 0.12);
    color: #f87171;
    border: 1px solid rgba(239, 68, 68, 0.2);
    box-shadow: 0 0 12px rgba(239, 68, 68, 0.08);
}
.badge-purple {
    background: rgba(139, 92, 246, 0.12);
    color: #a78bfa;
    border: 1px solid rgba(139, 92, 246, 0.2);
    box-shadow: 0 0 12px rgba(139, 92, 246, 0.08);
}

/* ── Pipeline Steps ── */
.pipeline-step {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 14px 18px;
    background: var(--bg-card);
    backdrop-filter: blur(10px);
    border: 1px solid var(--border);
    border-radius: 12px;
    margin-bottom: 8px;
    font-size: 0.88rem;
    font-weight: 500;
    color: var(--text-primary);
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}
.pipeline-step:hover {
    transform: translateX(6px);
    border-color: var(--border-active);
    background: var(--bg-card-hover);
}
.step-num {
    background: linear-gradient(135deg, var(--accent), var(--accent-blue));
    color: white;
    width: 28px;
    height: 28px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.72rem;
    font-weight: 800;
    flex-shrink: 0;
    box-shadow: 0 2px 10px var(--glow-primary);
    transition: all 0.3s ease;
}
.step-done {
    background: linear-gradient(135deg, var(--accent-green), #059669) !important;
    box-shadow: 0 2px 12px var(--glow-green) !important;
    animation: stepPulse 2s ease-in-out infinite;
}
@keyframes stepPulse {
    0%, 100% { box-shadow: 0 2px 12px var(--glow-green); }
    50% { box-shadow: 0 2px 20px rgba(16, 185, 129, 0.35); }
}

/* ── History Table ── */
.history-row {
    display: grid;
    grid-template-columns: 85px 1fr 130px 90px;
    gap: 10px;
    padding: 12px 16px;
    border-bottom: 1px solid var(--border);
    font-size: 0.82rem;
    color: var(--text-primary);
    transition: background 0.25s ease;
    border-radius: 6px;
}
.history-row:hover {
    background: rgba(99, 102, 241, 0.05);
}
.history-header {
    color: var(--text-muted);
    font-weight: 700;
    text-transform: uppercase;
    font-size: 0.68rem;
    letter-spacing: 0.1em;
}

/* ── Benchmark Bars ── */
.bench-bar {
    height: 6px;
    border-radius: 3px;
    background: rgba(255, 255, 255, 0.04);
    overflow: hidden;
    margin-top: 5px;
}
.bench-fill {
    height: 100%;
    border-radius: 3px;
    transition: width 1s cubic-bezier(0.4, 0, 0.2, 1);
}

/* ── Server Status ── */
.status-indicator {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 8px 12px;
    background: rgba(15, 23, 42, 0.5);
    border: 1px solid var(--border);
    border-radius: 10px;
    margin-bottom: 6px;
    font-size: 0.8rem;
    color: var(--text-primary);
}
.status-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    flex-shrink: 0;
}
.status-dot.live {
    background: var(--accent-green);
    box-shadow: 0 0 6px var(--accent-green);
    animation: dotPulse 2s ease-in-out infinite;
}
.status-dot.dead {
    background: var(--accent-red);
    box-shadow: 0 0 6px var(--accent-red);
}
@keyframes dotPulse {
    0%, 100% { opacity: 1; box-shadow: 0 0 6px var(--accent-green); }
    50% { opacity: 0.6; box-shadow: 0 0 12px var(--accent-green); }
}

/* ── Mono font ── */
.mono { font-family: 'JetBrains Mono', 'Fira Code', monospace; font-size: 0.82rem; }

/* ── Streamlit Overrides ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, var(--bg-secondary) 0%, #080d18 100%) !important;
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] [data-testid="stMarkdown"] {
    color: var(--text-secondary);
}

/* Container borders */
[data-testid="stVerticalBlock"] > div > div[data-testid="stContainer"] {
    border-color: var(--border) !important;
    border-radius: 14px !important;
    background: var(--bg-card) !important;
    backdrop-filter: blur(12px) !important;
}

/* Buttons */
.stButton > button[kind="primary"],
.stButton > button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, var(--accent) 0%, var(--accent-purple) 100%) !important;
    border: none !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    letter-spacing: 0.02em !important;
    padding: 0.6rem 1.2rem !important;
    transition: all 0.3s ease !important;
    box-shadow: 0 4px 20px var(--glow-primary) !important;
}
.stButton > button[kind="primary"]:hover,
.stButton > button[data-testid="stBaseButton-primary"]:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 30px rgba(99, 102, 241, 0.35) !important;
}
.stButton > button[kind="secondary"],
.stButton > button[data-testid="stBaseButton-secondary"] {
    border-radius: 12px !important;
    border-color: var(--border) !important;
    transition: all 0.3s ease !important;
}

/* Download button */
.stDownloadButton > button {
    background: linear-gradient(135deg, var(--accent-green), #059669) !important;
    border: none !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 16px var(--glow-green) !important;
    transition: all 0.3s ease !important;
}
.stDownloadButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 24px rgba(16, 185, 129, 0.3) !important;
}

/* File uploader */
[data-testid="stFileUploader"] {
    border-radius: 12px !important;
}

/* Expander */
[data-testid="stExpander"] {
    border-color: var(--border) !important;
    border-radius: 12px !important;
    background: var(--bg-card) !important;
}

/* Alert boxes */
.stAlert {
    border-radius: 12px !important;
}

/* Dividers */
hr {
    border-color: var(--border) !important;
    opacity: 0.5;
}

/* Scrollbar */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(99, 102, 241, 0.3); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: rgba(99, 102, 241, 0.5); }
</style>
""", unsafe_allow_html=True)

# ─── Session State Init ──────────────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []
if "pending_actions" not in st.session_state:
    st.session_state.pending_actions = None
if "transcript_result" not in st.session_state:
    st.session_state.transcript_result = None
if "intent_result" not in st.session_state:
    st.session_state.intent_result = None
if "last_benchmark" not in st.session_state:
    st.session_state.last_benchmark = {}

# ─── Header ───────────────────────────────────────────────────────────────────
st.markdown('<div class="hero-container">', unsafe_allow_html=True)
st.markdown('<div class="hero-title">🔊 VoiceForge AI</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-subtitle">Voice-Powered Code & File Agent — Speak, and it builds.</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-divider"></div>', unsafe_allow_html=True)
st.markdown('</div>', unsafe_allow_html=True)

# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⚙️ Configuration")
    ollama_model = st.text_input("Ollama Model", value="llama3.2:1b", help="Must be pulled via `ollama pull`")
    st.markdown("---")

    # ── Server Status ──
    st.markdown("### 🔌 Server Status")
    try:
        import ollama as _ollama_check
        models_response = _ollama_check.list()
        model_list = models_response.get('models', [])
        model_names = [m.get('name', '') if isinstance(m, dict) else str(m) for m in model_list]
        # Flatten model names for matching
        flat_names = [str(n) for n in model_names]
        st.markdown(
            f'<div class="status-indicator"><span class="status-dot live"></span>'
            f'<strong>Ollama</strong> — Online ({len(flat_names)} models)</div>',
            unsafe_allow_html=True
        )
        if any(ollama_model in n for n in flat_names):
            st.markdown(
                f'<div class="status-indicator"><span class="status-dot live"></span>'
                f'<strong>{ollama_model}</strong> — Ready</div>',
                unsafe_allow_html=True
            )
        else:
            st.markdown(
                f'<div class="status-indicator"><span class="status-dot dead"></span>'
                f'<strong>{ollama_model}</strong> — Not found</div>',
                unsafe_allow_html=True
            )
            st.caption(f"Run: `ollama pull {ollama_model}`")
    except Exception:
        st.markdown(
            '<div class="status-indicator"><span class="status-dot dead"></span>'
            '<strong>Ollama</strong> — Disconnected</div>',
            unsafe_allow_html=True
        )

    st.markdown(
        '<div class="status-indicator"><span class="status-dot live"></span>'
        '<strong>Whisper STT</strong> — Ready (small/int8)</div>',
        unsafe_allow_html=True
    )
    st.markdown("---")

    st.markdown("### 📋 Supported Intents")
    st.markdown("""
    - 🧑‍💻 **Create Code** — C++, Python, Java, JS, HTML, Go, Rust, ...
    - 📝 **Create File** — `.txt`, `.md`, notes
    - 📊 **Create CSV** — Tabular data
    - 📖 **Summarize** — Condense content
    - 💬 **General Chat** — Ask any question
    - 🔗 **Compound** — Multiple tasks at once
    """)
    st.markdown("---")

    st.markdown("### 📁 Output Folder")
    st.code(os.path.abspath(OUTPUT_DIR), language=None)

    if os.path.exists(OUTPUT_DIR):
        files = os.listdir(OUTPUT_DIR)
        if files:
            st.markdown(f"**{len(files)} file(s):**")
            for f_name in sorted(files)[:15]:
                f_path = os.path.join(OUTPUT_DIR, f_name)
                size = os.path.getsize(f_path)
                ext = os.path.splitext(f_name)[1]
                icon = "📄"
                if ext in (".py", ".java", ".js", ".cpp", ".c", ".go", ".rs", ".ts"):
                    icon = "💻"
                elif ext in (".html", ".css", ".jsx", ".tsx"):
                    icon = "🌐"
                elif ext == ".csv":
                    icon = "📊"
                elif ext in (".txt", ".md"):
                    icon = "📝"
                st.markdown(f"{icon} `{f_name}` — {size:,} bytes")
        else:
            st.caption("No files generated yet.")

    st.markdown("---")
    st.markdown("### 🧪 Performance")
    bench = st.session_state.last_benchmark
    if bench:
        stt_t = bench.get("stt", 0)
        llm_t = bench.get("llm", 0)
        total_t = bench.get("total", 0)

        st.markdown(f"**🎙️ STT (Whisper):** `{stt_t}s`")
        stt_pct = min(stt_t / max(total_t, 0.01) * 100, 100)
        st.markdown(f'<div class="bench-bar"><div class="bench-fill" style="width:{stt_pct}%;background:linear-gradient(90deg,#3b82f6,#06b6d4);"></div></div>', unsafe_allow_html=True)

        st.markdown(f"**🧠 LLM ({ollama_model}):** `{llm_t}s`")
        llm_pct = min(llm_t / max(total_t, 0.01) * 100, 100)
        st.markdown(f'<div class="bench-bar"><div class="bench-fill" style="width:{llm_pct}%;background:linear-gradient(90deg,#8b5cf6,#6366f1);"></div></div>', unsafe_allow_html=True)

        st.markdown(f"**⏱️ Total:** `{total_t}s`")
    else:
        st.caption("Process audio to see benchmarks.")

# ─── Utility ──────────────────────────────────────────────────────────────────
def add_to_history(transcript, actions_data, results):
    """Append an entry to session memory."""
    entry = {
        "time": datetime.now().strftime("%H:%M:%S"),
        "transcript": transcript[:80] + ("..." if len(transcript) > 80 else ""),
        "intents": [a.intent for a in actions_data],
        "status": "success" if all(r.get("status") != "error" for r in results) else "error",
    }
    st.session_state.history.insert(0, entry)

# ─── Main Layout ──────────────────────────────────────────────────────────────
col_input, col_output = st.columns([1, 1.4], gap="large")

# ─── LEFT COLUMN: Audio Input ─────────────────────────────────────────────────
with col_input:
    st.markdown('<div class="section-header"><span class="icon">🎤</span> Audio Input</div>', unsafe_allow_html=True)

    audio_val = None
    try:
        audio_val = st.audio_input("Record a voice message", key="mic_input")
    except AttributeError:
        st.warning("Upgrade Streamlit for mic support. Use file upload below.")

    audio_file = st.file_uploader("Or upload an audio file", type=["wav", "mp3", "m4a", "ogg", "flac"], key="file_input")

    audio_data = None
    suffix = ".wav"

    if audio_val:
        audio_data = audio_val.getvalue()
        suffix = ".wav"
    elif audio_file:
        audio_data = audio_file.getvalue()
        suffix = os.path.splitext(audio_file.name)[1]

    if audio_data:
        if st.button("🚀 Process Audio", type="primary", use_container_width=True):
            pipeline_start = time.time()

            # Step 1: Transcribe
            with st.spinner("Step 1/3 — Transcribing audio..."):
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp.write(audio_data)
                    tmp_path = tmp.name
                stt_result = transcribe_audio(tmp_path)
                os.remove(tmp_path)
                st.session_state.transcript_result = stt_result

            if stt_result.get("error") and not stt_result.get("text"):
                st.error(f"⚠️ {stt_result['error']}")
                st.session_state.last_benchmark = {"stt": stt_result["duration_seconds"], "llm": 0, "total": stt_result["duration_seconds"]}
            else:
                # Step 2: Analyze Intent
                with st.spinner(f"Step 2/3 — Analyzing intent with {ollama_model}..."):
                    intent_result = analyze_intent(stt_result["text"], model_name=ollama_model)
                    st.session_state.intent_result = intent_result

                # Check if any action needs file creation (human-in-the-loop)
                file_actions = [a for a in intent_result.actions if a.action not in ("none", "summarize_text")]
                if file_actions:
                    st.session_state.pending_actions = intent_result
                    pipeline_total = round(time.time() - pipeline_start, 2)
                    st.session_state.last_benchmark = {
                        "stt": stt_result["duration_seconds"],
                        "llm": intent_result.llm_duration_seconds,
                        "total": pipeline_total,
                    }
                else:
                    # No file ops — execute directly (chat / summarize)
                    results = []
                    for act in intent_result.actions:
                        res = router.execute(act.action, act.parameters)
                        results.append(res)
                    st.session_state.pending_actions = None
                    st.session_state["exec_results"] = list(zip(intent_result.actions, results))
                    add_to_history(stt_result["text"], intent_result.actions, results)
                    pipeline_total = round(time.time() - pipeline_start, 2)
                    st.session_state.last_benchmark = {
                        "stt": stt_result["duration_seconds"],
                        "llm": intent_result.llm_duration_seconds,
                        "total": pipeline_total,
                    }
                st.rerun()

    # ── Pipeline Status ──
    st.markdown("")
    st.markdown('<div class="section-header"><span class="icon">⚡</span> Pipeline Status</div>', unsafe_allow_html=True)
    stt_done = st.session_state.transcript_result is not None
    llm_done = st.session_state.intent_result is not None

    steps = [
        ("Audio Captured", audio_data is not None),
        ("Speech → Text (Whisper)", stt_done),
        ("Intent Analysis (LLM)", llm_done),
        ("Execution Complete", "exec_results" in st.session_state),
    ]
    for i, (label, done) in enumerate(steps, 1):
        cls = "step-done" if done else ""
        icon = "✓" if done else i
        st.markdown(f'<div class="pipeline-step"><div class="step-num {cls}">{icon}</div>{label}</div>', unsafe_allow_html=True)

# ─── RIGHT COLUMN: Output ─────────────────────────────────────────────────────
with col_output:
    # Transcription
    if st.session_state.transcript_result:
        stt = st.session_state.transcript_result
        st.markdown('<div class="section-header"><span class="icon">🗣️</span> Transcription</div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.write(stt.get("text", "No text"))
            c1, c2 = st.columns(2)
            c1.caption(f"Language: `{stt.get('language', '?')}` ({stt.get('language_probability', 0)*100:.0f}%)")
            c2.caption(f"STT Time: `{stt.get('duration_seconds', 0)}s`")

    # ── Human-in-the-Loop Confirmation ──
    if st.session_state.pending_actions:
        intent_result = st.session_state.pending_actions
        st.markdown('<div class="section-header"><span class="icon">⚠️</span> Confirm File Operations</div>', unsafe_allow_html=True)
        with st.container(border=True):
            st.warning("The assistant wants to create files. Review and confirm:")
            for i, act in enumerate(intent_result.actions):
                if act.action in ("none", "summarize_text"):
                    continue
                fname = act.parameters.get("filename", "unknown")
                st.markdown(f"**{i+1}.** `{act.intent}` → `{fname}` in `output/`")

                # Show preview of content
                content_preview = act.parameters.get("content", "")[:400]
                if content_preview:
                    st.code(content_preview, language=os.path.splitext(fname)[1].lstrip(".") or "text")

            col_yes, col_no = st.columns(2)
            with col_yes:
                if st.button("✅ Confirm & Execute", type="primary", use_container_width=True):
                    results = []
                    for act in intent_result.actions:
                        res = router.execute(act.action, act.parameters)
                        results.append(res)
                    st.session_state["exec_results"] = list(zip(intent_result.actions, results))
                    stt_text = st.session_state.transcript_result.get("text", "")
                    add_to_history(stt_text, intent_result.actions, results)
                    st.session_state.pending_actions = None
                    st.rerun()
            with col_no:
                if st.button("❌ Cancel", use_container_width=True):
                    st.session_state.pending_actions = None
                    st.session_state.intent_result = None
                    st.rerun()

    # ── Execution Results ──
    if "exec_results" in st.session_state:
        st.markdown('<div class="section-header"><span class="icon">📦</span> Results</div>', unsafe_allow_html=True)
        for act, res in st.session_state["exec_results"]:
            with st.container(border=True):
                # Intent badge
                badge_class = "badge-blue"
                if act.action in ("create_code_file", "create_text_file", "create_csv_file"):
                    badge_class = "badge-green"
                elif act.intent == "ERROR":
                    badge_class = "badge-red"
                elif act.action == "summarize_text":
                    badge_class = "badge-amber"

                st.markdown(f'<span class="badge {badge_class}">{act.intent}</span>', unsafe_allow_html=True)
                st.markdown(f"**🤖 AI:** {act.chat_response}")

                # Action result
                status = res.get("status", "info")
                msg = res.get("message", "")
                if status == "success":
                    st.success(f"✅ {msg}")
                elif status == "error":
                    st.error(f"❌ {msg}")
                elif status == "warning":
                    st.warning(f"⚠️ {msg}")
                else:
                    st.info(f"ℹ️ {msg}")

                # Download button if file was created
                fpath = res.get("file_path")
                if fpath and os.path.exists(fpath):
                    with open(fpath, "rb") as f:
                        st.download_button(
                            label=f"⬇️ Download {os.path.basename(fpath)}",
                            data=f,
                            file_name=os.path.basename(fpath),
                            mime="application/octet-stream",
                            use_container_width=True,
                            key=f"dl_{fpath}_{id(res)}",
                        )

        # Technical Details
        with st.expander("🔍 Raw JSON (Debug)"):
            debug_data = []
            for act, res in st.session_state["exec_results"]:
                dump_fn = getattr(act, "model_dump", None) or act.dict
                debug_data.append({"intent": dump_fn(), "router_result": res})
            st.json(debug_data)

# ─── Session History (Memory) ─────────────────────────────────────────────────
st.markdown("---")
st.markdown('<div class="section-header"><span class="icon">🕘</span> Session History</div>', unsafe_allow_html=True)

if st.session_state.history:
    st.markdown(
        '<div class="history-row history-header"><span>Time</span><span>Transcript</span><span>Intents</span><span>Status</span></div>',
        unsafe_allow_html=True,
    )
    for entry in st.session_state.history[:20]:
        intents_str = ", ".join(entry["intents"])
        status_badge = "badge-green" if entry["status"] == "success" else "badge-red"
        st.markdown(
            f'<div class="history-row">'
            f'<span class="mono">{entry["time"]}</span>'
            f'<span>{entry["transcript"]}</span>'
            f'<span><span class="badge badge-blue">{intents_str}</span></span>'
            f'<span><span class="badge {status_badge}">{entry["status"]}</span></span>'
            f'</div>',
            unsafe_allow_html=True,
        )
else:
    st.caption("No history yet — process your first audio request to get started.")
