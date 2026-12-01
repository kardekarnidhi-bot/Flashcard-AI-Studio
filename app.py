import html
import json
import os
import re
import time

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from google import genai

from database import (
    delete_deck,
    get_dashboard_stats,
    get_deck,
    get_weak_cards,
    init_db,
    list_decks,
    record_card_review,
    record_study_session,
    save_deck,
)

PRIMARY_MODEL = "gemini-3.8-flash"
FALLBACK_CANDIDATES = [
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
]

PAGES = ["Dashboard", "Generate Flashcards", "My Decks", "Study Mode", "Analytics"]

SAMPLE_NOTES = (
    "Machine Learning Basics:\n"
    "- Supervised Learning uses labeled training data to learn a mapping from inputs to outputs (e.g., spam detection, house price prediction).\n"
    "- Overfitting occurs when a model memorizes noise in the training data and performs poorly on unseen test data. Regularization (L1/L2) and dropout help prevent it.\n"
    "- Gradient Descent is an iterative optimization algorithm that updates model weights in the opposite direction of the loss gradient.\n"
    "- Precision measures true positives out of predicted positives; Recall measures true positives out of actual positives."
)

load_dotenv()
init_db()

st.set_page_config(
    page_title="Flashcard AI Studio",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="collapsed",
)

key = os.getenv("GEMINI_API_KEY", "").strip()

if "active_page" not in st.session_state:
    st.session_state["active_page"] = "Dashboard"


def _navigate(page: str) -> None:
    st.session_state["active_page"] = page


# =========================================================
# OPTION 2: CLEAN LIGHT STUDY APP CSS (ZERO BLANK LINES)
# =========================================================
st.markdown(
    """<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');
:root {
  --bg: #F7F7FC;
  --white: #FFFFFF;
  --primary: #7C3AED;
  --light-lavender: #F3E8FF;
  --soft-lavender: #EDE9FE;
  --text: #1F2937;
  --secondary: #6B7280;
  --border: #E5E7EB;
}
html, body, [class*="css"], .stApp {
  font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background-color: #F7F7FC !important;
  color: #1F2937 !important;
}
#MainMenu, footer, header[data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stDecoration"] {
  display: none !important;
}
.block-container {
  max-width: 1140px;
  padding-top: 0.9rem !important;
  padding-bottom: 2.2rem !important;
}
.opt2-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.75rem;
  padding-bottom: 0.7rem;
  margin-bottom: 0.85rem;
  border-bottom: 1px solid #E5E7EB;
}
.opt2-brand {
  display: flex;
  align-items: center;
  gap: 0.7rem;
}
.opt2-icon {
  width: 32px;
  height: 32px;
  border-radius: 9px;
  background-color: #EDE9FE;
  color: #7C3AED;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1rem;
  flex-shrink: 0;
}
.opt2-title {
  margin: 0;
  font-size: 1.14rem;
  font-weight: 700;
  color: #1F2937;
  letter-spacing: -0.02em;
  line-height: 1.2;
}
.opt2-sub {
  margin: 0.08rem 0 0 0;
  font-size: 0.82rem;
  color: #6B7280;
}
.opt2-badge {
  background-color: #F3E8FF;
  color: #7C3AED;
  border: 1px solid #EDE9FE;
  border-radius: 999px;
  padding: 0.25rem 0.72rem;
  font-size: 0.74rem;
  font-weight: 600;
}
[data-testid="stHorizontalBlock"] {
  align-items: flex-start !important;
}
.sec-title {
  font-size: 1.05rem;
  font-weight: 700;
  color: #1F2937;
  margin: 0 0 0.12rem 0;
}
.sec-sub {
  font-size: 0.83rem;
  color: #6B7280;
  margin: 0 0 0.6rem 0;
}
.stTextArea textarea, .stTextInput input {
  background-color: #FFFFFF !important;
  color: #1F2937 !important;
  border: 1px solid #E5E7EB !important;
  border-radius: 12px !important;
  box-shadow: none !important;
}
.stTextArea textarea {
  padding: 0.9rem 1rem !important;
  font-size: 0.94rem !important;
  line-height: 1.6 !important;
}
.stTextArea textarea::placeholder {
  color: #9CA3AF !important;
}
.stTextArea textarea:focus, .stTextInput input:focus {
  border-color: #7C3AED !important;
  box-shadow: 0 0 0 3px rgba(124, 58, 237, 0.12) !important;
}
.meta-count {
  font-size: 0.78rem;
  color: #6B7280;
  margin-top: 0.25rem;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
  background-color: #FFFFFF !important;
  border: 1px solid #E5E7EB !important;
  border-radius: 16px !important;
  padding: 1rem 1.15rem !important;
  box-shadow: 0 2px 10px rgba(31, 41, 55, 0.03) !important;
}
.settings-title {
  font-size: 1rem;
  font-weight: 700;
  color: #1F2937;
  margin: 0 0 0.1rem 0;
}
.settings-note {
  font-size: 0.79rem;
  color: #6B7280;
  margin: 0 0 0.7rem 0;
}
.count-pill {
  display: inline-block;
  background-color: #F3E8FF;
  color: #7C3AED;
  border: 1px solid #EDE9FE;
  border-radius: 999px;
  font-size: 0.76rem;
  font-weight: 600;
  padding: 0.18rem 0.65rem;
  margin: -0.35rem 0 0.65rem 0;
}
[data-baseweb="slider"] [role="slider"] {
  background-color: #7C3AED !important;
  border-color: #7C3AED !important;
  box-shadow: 0 0 0 3px rgba(124, 58, 237, 0.18) !important;
}
[data-baseweb="slider"] div[data-testid="stThumbValue"] {
  color: #7C3AED !important;
  font-weight: 600 !important;
}
div[data-baseweb="select"] > div {
  background-color: #FFFFFF !important;
  border-color: #E5E7EB !important;
  border-radius: 10px !important;
}
div[data-baseweb="select"] > div:focus-within {
  border-color: #7C3AED !important;
  box-shadow: 0 0 0 2px rgba(124, 58, 237, 0.14) !important;
}
.stButton > button[kind="primary"] {
  background-color: #7C3AED !important;
  color: #FFFFFF !important;
  border: none !important;
  border-radius: 12px !important;
  padding: 0.62rem 1.15rem !important;
  font-size: 0.92rem !important;
  font-weight: 600 !important;
  box-shadow: 0 4px 12px rgba(124, 58, 237, 0.22) !important;
  transition: background-color 0.15s ease, transform 0.15s ease, box-shadow 0.2s ease !important;
}
.stButton > button[kind="primary"]:hover {
  background-color: #6D28D9 !important;
  transform: translateY(-1px) !important;
  box-shadow: 0 6px 16px rgba(124, 58, 237, 0.30) !important;
}
.stButton > button[kind="secondary"] {
  background-color: #FFFFFF !important;
  color: #4B5563 !important;
  border: 1px solid #E5E7EB !important;
  border-radius: 10px !important;
  font-size: 0.84rem !important;
  font-weight: 500 !important;
  padding: 0.42rem 0.85rem !important;
  transition: all 0.15s ease !important;
}
.stButton > button[kind="secondary"]:hover {
  border-color: #7C3AED !important;
  color: #7C3AED !important;
  background-color: #F3E8FF !important;
}
.stDownloadButton > button {
  background-color: #7C3AED !important;
  color: #FFFFFF !important;
  border: none !important;
  border-radius: 12px !important;
  padding: 0.58rem 1.1rem !important;
  font-weight: 600 !important;
  box-shadow: 0 3px 10px rgba(124, 58, 237, 0.18) !important;
  transition: all 0.15s ease !important;
}
.stDownloadButton > button:hover {
  background-color: #6D28D9 !important;
  box-shadow: 0 5px 14px rgba(124, 58, 237, 0.26) !important;
}
.welcome-card {
  background: linear-gradient(135deg, #FFFFFF 0%, #F5F3FF 100%);
  border: 1px solid #EDE9FE;
  border-radius: 16px;
  padding: 1.25rem 1.4rem;
  margin-bottom: 1rem;
  box-shadow: 0 2px 10px rgba(124, 58, 237, 0.04);
}
.welcome-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: #1F2937;
  margin: 0 0 0.2rem 0;
}
.welcome-sub {
  font-size: 0.88rem;
  color: #6B7280;
  margin: 0;
}
.deck-ready-banner {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  margin: 0.35rem 0 0.85rem 0;
}
.deck-ready-dot {
  width: 10px;
  height: 10px;
  border-radius: 999px;
  background-color: #10B981;
  display: inline-block;
}
.deck-ready-title {
  font-size: 1.15rem;
  font-weight: 700;
  color: #1F2937;
  margin: 0;
}
.metric-card {
  background-color: #FFFFFF;
  border: 1px solid #E5E7EB;
  border-radius: 12px;
  padding: 0.85rem 1rem;
  box-shadow: 0 1px 4px rgba(31, 41, 55, 0.02);
}
.metric-lbl {
  font-size: 0.72rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: #6B7280;
}
.metric-val {
  font-size: 1.3rem;
  font-weight: 700;
  color: #1F2937;
  margin-top: 0.18rem;
}
.study-card {
  background-color: #FFFFFF;
  border: 1px solid #E5E7EB;
  border-radius: 14px;
  padding: 1.1rem 1.2rem;
  margin-bottom: 0.9rem;
  box-shadow: 0 2px 8px rgba(31, 41, 55, 0.03);
  transition: border-color 0.15s ease, box-shadow 0.2s ease;
}
.study-card:hover {
  border-color: #DDD6FE;
  box-shadow: 0 6px 16px rgba(124, 58, 237, 0.07);
}
.study-card-num {
  display: inline-block;
  background-color: #EDE9FE;
  color: #7C3AED;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.2rem 0.6rem;
  border-radius: 999px;
  margin-bottom: 0.6rem;
}
.study-q-lbl {
  font-size: 0.68rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #6B7280;
  margin-bottom: 0.18rem;
}
.study-q {
  font-size: 0.98rem;
  font-weight: 600;
  color: #1F2937;
  line-height: 1.48;
  margin-bottom: 0.8rem;
}
.study-a {
  background-color: #F7F7FC;
  border: 1px solid #EDE9FE;
  border-radius: 10px;
  padding: 0.75rem 0.9rem;
  font-size: 0.9rem;
  color: #374151;
  line-height: 1.5;
}
.study-a-label {
  font-size: 0.68rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #7C3AED;
  margin-bottom: 0.18rem;
}
.empty-state {
  background-color: #FFFFFF;
  border: 1px dashed #DDD6FE;
  border-radius: 14px;
  padding: 1.35rem 1.2rem;
  text-align: center;
  margin-top: 0.75rem;
}
.empty-state-title {
  font-size: 0.95rem;
  font-weight: 600;
  color: #1F2937;
  margin: 0 0 0.2rem 0;
}
.empty-state-sub {
  font-size: 0.83rem;
  color: #6B7280;
  margin: 0;
}
.opt2-footer {
  text-align: center;
  color: #6B7280;
  font-size: 0.8rem;
  margin-top: 2rem;
  padding-top: 1rem;
  border-top: 1px solid #E5E7EB;
}
</style>""",
    unsafe_allow_html=True,
)


# =========================================================
# CORE GEMINI & JSON LOGIC (PRESERVED)
# =========================================================
def parse_json(txt):
    txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt.strip(), flags=re.I)
    try:
        return json.loads(txt)
    except Exception:
        m = re.search(r"\{.*\}|\[.*\]", txt, re.S)
        if not m:
            raise ValueError("Could not parse JSON response.")
        return json.loads(m.group(0))


def _is_transient_error(exc):
    msg = str(exc).lower()
    return any(
        tok in msg
        for tok in (
            "503",
            "unavailable",
            "429",
            "resource_exhausted",
            "500",
            "502",
            "high demand",
            "temporarily",
            "timeout",
            "timed out",
        )
    )


def _get_verified_fallbacks(client):
    try:
        avail = {getattr(m, "name", "").replace("models/", "") for m in client.models.list()}
        return [m for m in FALLBACK_CANDIDATES if m in avail]
    except Exception:
        return []


def generate(notes, count=10, difficulty="Mixed", examples=True, status_cb=None):
    client = genai.Client(api_key=key)
    prompt = f"""You are an educational flashcard generator. Use ONLY the notes below.
Generate exactly {count} distinct Q&A flashcards at {difficulty} difficulty.
Include examples when useful: {examples}. Do not invent information absent from notes.
Return ONLY valid JSON: {{"flashcards":[{{"question":"...","answer":"..."}}]}}
NOTES:\n{notes}"""

    resp = None
    last_err = None
    max_attempts = 3
    delay = 1.5

    for attempt in range(1, max_attempts + 1):
        try:
            resp = client.models.generate_content(model=PRIMARY_MODEL, contents=prompt)
            last_err = None
            break
        except Exception as e:
            last_err = e
            if not _is_transient_error(e) or attempt == max_attempts:
                break
            if status_cb:
                status_cb(f"Gemini is currently busy. Retrying in {delay:.1f}s (attempt {attempt + 1}/{max_attempts})...")
            time.sleep(delay)
            delay *= 2.0

    if last_err is not None and _is_transient_error(last_err):
        for fb_model in _get_verified_fallbacks(client):
            try:
                if status_cb:
                    status_cb(f"Primary model busy. Trying verified fallback model ({fb_model})...")
                resp = client.models.generate_content(model=fb_model, contents=prompt)
                last_err = None
                break
            except Exception as e:
                last_err = e
                if not _is_transient_error(e):
                    raise

    if last_err is not None:
        if _is_transient_error(last_err):
            raise RuntimeError(
                "Gemini is currently experiencing high demand (temporary 503/429/5xx error). Please try again in a moment."
            ) from last_err
        raise last_err

    obj = parse_json(resp.text or "")
    arr = obj.get("flashcards", []) if isinstance(obj, dict) else obj
    return [
        {"Question": str(x["question"]).strip(), "Answer": str(x["answer"]).strip()}
        for x in arr
        if isinstance(x, dict) and x.get("question") and x.get("answer")
    ]


def _render_flashcard_grid(cards_list):
    card_cols = st.columns(2, gap="medium")
    for idx, c in enumerate(cards_list, start=1):
        q_safe = html.escape(str(c.get("Question", "")))
        a_safe = html.escape(str(c.get("Answer", "")))
        with card_cols[(idx - 1) % 2]:
            st.markdown(
                f"""<div class="study-card">
  <div class="study-card-num">Card {idx:02d}</div>
  <div class="study-q-lbl">Question</div>
  <div class="study-q">{q_safe}</div>
  <div class="study-a">
    <div class="study-a-label">Answer</div>
    {a_safe}
  </div>
</div>""",
                unsafe_allow_html=True,
            )


def _load_sample_notes():
    st.session_state["notes_input"] = SAMPLE_NOTES


def _clear_notes():
    st.session_state["notes_input"] = ""
    st.session_state.pop("cards", None)


# =========================================================
# TOP HEADER & 5-SECTION NAVIGATION
# =========================================================
st.markdown(
    """<div class="opt2-header">
  <div class="opt2-brand">
    <div class="opt2-icon">✨</div>
    <div>
      <h1 class="opt2-title">Flashcard AI Studio</h1>
      <p class="opt2-sub">Turn your notes into smarter study sessions.</p>
    </div>
  </div>
  <div class="opt2-badge">✨ Powered by Gemini AI</div>
</div>""",
    unsafe_allow_html=True,
)

nav_cols = st.columns(len(PAGES), gap="small")
nav_icons = {
    "Dashboard": "🏠 Dashboard",
    "Generate Flashcards": "✨ Generate",
    "My Decks": "📚 My Decks",
    "Study Mode": "🎯 Study Mode",
    "Analytics": "📈 Analytics",
}
for i, p_name in enumerate(PAGES):
    with nav_cols[i]:
        is_cur = st.session_state["active_page"] == p_name
        st.button(
            nav_icons[p_name],
            key=f"nav_{p_name}",
            type=("primary" if is_cur else "secondary"),
            use_container_width=True,
            on_click=_navigate,
            args=(p_name,),
        )

st.markdown("<div style='height: 0.6rem;'></div>", unsafe_allow_html=True)

active_page = st.session_state["active_page"]

# =========================================================
# PAGE 1: DASHBOARD
# =========================================================
if active_page == "Dashboard":
    stats = get_dashboard_stats()
    decks = list_decks()

    w_col1, w_col2 = st.columns([3.0, 1.15], gap="medium")
    with w_col1:
        st.markdown(
            """<div class="welcome-card">
  <h2 class="welcome-title">Welcome back!</h2>
  <p class="welcome-sub">Your personalized AI study workspace</p>
</div>""",
            unsafe_allow_html=True,
        )
    with w_col2:
        st.markdown("<div style='height: 0.9rem;'></div>", unsafe_allow_html=True)
        st.button(
            "✨ Generate Flashcards",
            key="dash_quick_gen_top",
            type="primary",
            use_container_width=True,
            on_click=_navigate,
            args=("Generate Flashcards",),
        )

    # Real Statistics Cards
    sc1, sc2, sc3, sc4 = st.columns(4, gap="medium")
    with sc1:
        st.markdown(
            f'<div class="metric-card"><div class="metric-lbl">Total Flashcards</div><div class="metric-val">{stats["total_flashcards"]}</div></div>',
            unsafe_allow_html=True,
        )
    with sc2:
        st.markdown(
            f'<div class="metric-card"><div class="metric-lbl">Study Sessions</div><div class="metric-val">{stats["total_sessions"]}</div></div>',
            unsafe_allow_html=True,
        )
    with sc3:
        st.markdown(
            f'<div class="metric-card"><div class="metric-lbl">Cards Reviewed</div><div class="metric-val">{stats["cards_reviewed"]}</div></div>',
            unsafe_allow_html=True,
        )
    with sc4:
        acc_str = f'{stats["accuracy_pct"]}%' if stats["cards_reviewed"] > 0 else "0%"
        st.markdown(
            f'<div class="metric-card"><div class="metric-lbl">Study Accuracy</div><div class="metric-val">{acc_str}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 0.9rem;'></div>", unsafe_allow_html=True)
    d_left, d_right = st.columns([1.45, 1.0], gap="large")

    with d_left:
        st.markdown('<p class="sec-title">Recent Decks</p>', unsafe_allow_html=True)
        if not decks:
            st.markdown(
                """<div class="empty-state">
  <p class="empty-state-title">No saved decks yet</p>
  <p class="empty-state-sub">Generate flashcards from your notes and save them as a deck to see them here.</p>
</div>""",
                unsafe_allow_html=True,
            )
        else:
            for d in decks[:4]:
                with st.container(border=True):
                    r1, r2 = st.columns([2.6, 1.0])
                    with r1:
                        st.markdown(f"**{html.escape(d['title'])}**")
                        st.caption(
                            f"{d['card_count']} cards · {d['difficulty']} · Created {d['created_at'][:10]}"
                        )
                    with r2:
                        if st.button("Open Deck", key=f"dash_open_{d['id']}", use_container_width=True):
                            st.session_state["opened_deck_id"] = d["id"]
                            _navigate("My Decks")
                            st.rerun()

    with d_right:
        st.markdown('<p class="sec-title">Study Progress</p>', unsafe_allow_html=True)
        with st.container(border=True):
            if stats["cards_reviewed"] == 0 and stats["total_flashcards"] == 0:
                st.markdown(
                    """<div class="empty-state" style="margin-top:0;">
  <p class="empty-state-title">No study history yet</p>
  <p class="empty-state-sub">Save a deck and complete a Study Mode session to track your accuracy and weak cards.</p>
</div>""",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(f"- **Cards reviewed:** {stats['cards_reviewed']}")
                st.markdown(f"- **Correct answers:** {stats['correct_answers']}")
                st.markdown(f"- **Accuracy:** {stats['accuracy_pct']}%")
                st.markdown(f"- **Weak cards:** {stats['weak_cards']}")
                st.markdown(f"- **Cards due for revision:** {stats['due_cards']}")

        st.markdown("<div style='height: 0.65rem;'></div>", unsafe_allow_html=True)
        st.markdown('<p class="sec-title">Quick Actions</p>', unsafe_allow_html=True)
        qa1, qa2 = st.columns(2, gap="small")
        with qa1:
            st.button("✨ New Flashcards", key="qa_new", use_container_width=True, on_click=_navigate, args=("Generate Flashcards",))
            st.button("📚 View My Decks", key="qa_decks", use_container_width=True, on_click=_navigate, args=("My Decks",))
        with qa2:
            st.button("🎯 Start Studying", key="qa_study", use_container_width=True, on_click=_navigate, args=("Study Mode",))
            if st.button("🔁 Review Weak Cards", key="qa_weak", use_container_width=True):
                st.session_state["study_weak_only"] = True
                _navigate("Study Mode")
                st.rerun()

# =========================================================
# PAGE 2: GENERATE FLASHCARDS (PRESERVED + SAVE TO DECK)
# =========================================================
elif active_page == "Generate Flashcards":
    if not key:
        st.info("Configure `GEMINI_API_KEY` in your local `.env` file to start generating flashcards.")

    col_main, col_side = st.columns([2.25, 1.0], gap="large")
    with col_main:
        st.markdown('<p class="sec-title">Create your flashcards</p>', unsafe_allow_html=True)
        st.markdown(
            '<p class="sec-sub">Paste your lecture notes, textbook excerpts, or study material below.</p>',
            unsafe_allow_html=True,
        )
        notes = st.text_area(
            "Notes",
            height=240,
            label_visibility="collapsed",
            placeholder="Paste your notes here... Include definitions, concepts, examples, or important topics you want to revise.",
            key="notes_input",
        )
        char_count = len(notes)
        word_count = len(notes.split()) if notes.strip() else 0
        m_col1, m_col2, m_col3 = st.columns([2.2, 1.0, 0.85], gap="small")
        with m_col1:
            st.markdown(
                f'<div class="meta-count">{word_count:,} words &middot; {char_count:,} characters</div>',
                unsafe_allow_html=True,
            )
        with m_col2:
            st.button("Try Sample Notes", key="btn_sample_notes", on_click=_load_sample_notes, use_container_width=True)
        with m_col3:
            st.button("Clear Notes", key="btn_clear_notes", on_click=_clear_notes, use_container_width=True)

    with col_side:
        with st.container(border=True):
            st.markdown('<p class="settings-title">Deck Settings</p>', unsafe_allow_html=True)
            st.markdown('<p class="settings-note">Tailor your generated flashcards</p>', unsafe_allow_html=True)
            count = st.slider("Number of cards", 5, 30, 10, key="card_count")
            st.markdown(f'<div class="count-pill">{count} flashcards selected</div>', unsafe_allow_html=True)
            difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard", "Mixed"], index=3, key="card_difficulty")
            examples = st.toggle("Include examples", value=True, key="card_examples")
            st.markdown("<div style='height: 0.35rem;'></div>", unsafe_allow_html=True)
            generate_clicked = st.button("✨ Generate Flashcards", type="primary", use_container_width=True)

    if generate_clicked:
        if not notes.strip():
            st.error("Paste notes first.")
        elif not key:
            st.error("Add your Gemini API key to .env and restart.")
        else:
            status_box = st.empty()
            with st.spinner("Generating your flashcards..."):
                try:
                    st.session_state.cards = generate(
                        notes,
                        count=count,
                        difficulty=difficulty,
                        examples=examples,
                        status_cb=lambda m: status_box.info(m),
                    )
                    st.session_state.last_difficulty = difficulty
                    st.session_state.last_examples = examples
                    st.session_state.pop("last_saved_deck_id", None)
                    status_box.empty()
                except Exception as e:
                    status_box.empty()
                    st.error(f"Generation error: {e}")

    cards = st.session_state.get("cards", [])
    if cards:
        df = pd.DataFrame(cards)
        st.markdown("<div style='height: 0.85rem;'></div>", unsafe_allow_html=True)
        st.markdown(
            """<div class="deck-ready-banner">
  <span class="deck-ready-dot"></span>
  <h2 class="deck-ready-title">Your study deck is ready!</h2>
</div>""",
            unsafe_allow_html=True,
        )

        diff_label = html.escape(st.session_state.get("last_difficulty", difficulty))
        ex_val = bool(st.session_state.get("last_examples", examples))
        ex_label = "Enabled" if ex_val else "Disabled"

        mc1, mc2, mc3, mc4 = st.columns([1.0, 1.0, 1.0, 1.2], gap="medium")
        with mc1:
            st.markdown(
                f'<div class="metric-card"><div class="metric-lbl">Total Flashcards</div><div class="metric-val">{len(cards)}</div></div>',
                unsafe_allow_html=True,
            )
        with mc2:
            st.markdown(
                f'<div class="metric-card"><div class="metric-lbl">Difficulty</div><div class="metric-val">{diff_label}</div></div>',
                unsafe_allow_html=True,
            )
        with mc3:
            st.markdown(
                f'<div class="metric-card"><div class="metric-lbl">Examples</div><div class="metric-val">{ex_label}</div></div>',
                unsafe_allow_html=True,
            )
        with mc4:
            st.markdown("<div style='height: 0.22rem;'></div>", unsafe_allow_html=True)
            st.download_button(
                "⬇️ Download flashcards",
                df.to_csv(index=False).encode("utf-8-sig"),
                "flashcards.csv",
                "text/csv",
                use_container_width=True,
            )

        # Save as Deck (SQLite persistence)
        with st.container(border=True):
            sv1, sv2 = st.columns([2.5, 1.0], gap="medium")
            with sv1:
                deck_name_in = st.text_input(
                    "Deck Name",
                    value="",
                    placeholder="e.g., Machine Learning Lecture 1",
                    label_visibility="collapsed",
                    key="save_deck_title_input",
                )
            with sv2:
                if st.button("💾 Save as Deck", key="btn_save_deck", use_container_width=True):
                    new_id = save_deck(
                        title=deck_name_in,
                        difficulty=st.session_state.get("last_difficulty", difficulty),
                        include_examples=ex_val,
                        cards=cards,
                    )
                    st.session_state["last_saved_deck_id"] = new_id
                    st.success(f"Deck saved permanently (ID #{new_id})! View it in **My Decks**.")

        st.markdown("<div style='height: 0.5rem;'></div>", unsafe_allow_html=True)
        tab_cards, tab_table = st.tabs(["📚 Study Cards", "📊 Table View"])
        with tab_cards:
            _render_flashcard_grid(cards)
        with tab_table:
            st.dataframe(df, use_container_width=True, hide_index=True)

        st.caption("Review generated cards for accuracy before studying.")
    else:
        st.markdown(
            """<div class="empty-state">
  <p class="empty-state-title">No flashcards generated yet</p>
  <p class="empty-state-sub">Paste your study notes above or click <strong>Try Sample Notes</strong>, then press <strong>✨ Generate Flashcards</strong> — your study deck will appear here.</p>
</div>""",
            unsafe_allow_html=True,
        )

# =========================================================
# PAGE 3: MY DECKS
# =========================================================
elif active_page == "My Decks":
    st.markdown('<p class="sec-title">My Saved Decks</p>', unsafe_allow_html=True)
    st.markdown('<p class="sec-sub">Your flashcard decks are stored locally in SQLite and persist across restarts.</p>', unsafe_allow_html=True)

    decks = list_decks()
    if not decks:
        st.markdown(
            """<div class="empty-state">
  <p class="empty-state-title">Your deck library is empty</p>
  <p class="empty-state-sub">Generate flashcards and click <strong>Save as Deck</strong> to build your study library.</p>
</div>""",
            unsafe_allow_html=True,
        )
        st.markdown("<div style='height: 0.6rem;'></div>", unsafe_allow_html=True)
        st.button("✨ Generate Your First Deck", type="primary", on_click=_navigate, args=("Generate Flashcards",))
    else:
        for d in decks:
            with st.container(border=True):
                c1, c2, c3, c4, c5 = st.columns([2.4, 0.8, 0.8, 0.9, 0.75], gap="small")
                with c1:
                    st.markdown(f"**{html.escape(d['title'])}**")
                    acc_txt = f"{d['accuracy_pct']}% accuracy" if d["accuracy_pct"] is not None else "Not studied yet"
                    st.caption(
                        f"{d['card_count']} cards · {d['difficulty']} · Progress: {d['progress_pct']}% · {acc_txt} · {d['created_at'][:10]}"
                    )
                with c2:
                    if st.button("Open", key=f"open_deck_{d['id']}", use_container_width=True):
                        st.session_state["opened_deck_id"] = d["id"]
                with c3:
                    if st.button("Study", key=f"study_deck_{d['id']}", type="primary", use_container_width=True):
                        st.session_state["study_deck_id"] = d["id"]
                        st.session_state["study_weak_only"] = False
                        st.session_state["study_idx"] = 0
                        st.session_state["study_show_answer"] = False
                        st.session_state["study_session_correct"] = 0
                        st.session_state["study_session_total"] = 0
                        _navigate("Study Mode")
                        st.rerun()
                with c4:
                    full_d = get_deck(d["id"])
                    if full_d and full_d["cards"]:
                        d_df = pd.DataFrame([{"Question": x["Question"], "Answer": x["Answer"]} for x in full_d["cards"]])
                        st.download_button(
                            "CSV",
                            d_df.to_csv(index=False).encode("utf-8-sig"),
                            f"deck_{d['id']}.csv",
                            "text/csv",
                            key=f"csv_deck_{d['id']}",
                            use_container_width=True,
                        )
                with c5:
                    if st.button("Delete", key=f"del_deck_{d['id']}", use_container_width=True):
                        delete_deck(d["id"])
                        if st.session_state.get("opened_deck_id") == d["id"]:
                            st.session_state.pop("opened_deck_id", None)
                        st.rerun()

        opened_id = st.session_state.get("opened_deck_id")
        if opened_id:
            opened_deck = get_deck(opened_id)
            if opened_deck:
                st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)
                st.markdown(f'<p class="sec-title">Viewing Deck: {html.escape(opened_deck["title"])}</p>', unsafe_allow_html=True)
                t_cards, t_table = st.tabs(["📚 Study Cards", "📊 Table View"])
                with t_cards:
                    _render_flashcard_grid(opened_deck["cards"])
                with t_table:
                    st.dataframe(
                        pd.DataFrame([{"Question": x["Question"], "Answer": x["Answer"]} for x in opened_deck["cards"]]),
                        use_container_width=True,
                        hide_index=True,
                    )

# =========================================================
# PAGE 4: STUDY MODE
# =========================================================
elif active_page == "Study Mode":
    st.markdown('<p class="sec-title">Interactive Study Mode</p>', unsafe_allow_html=True)
    decks = list_decks()
    weak_only = bool(st.session_state.get("study_weak_only", False))

    if weak_only:
        study_cards = get_weak_cards()
        st.caption("Reviewing cards marked as **Needs Review**.")
        if st.button("Switch to All Decks", key="btn_switch_all_decks"):
            st.session_state["study_weak_only"] = False
            st.rerun()
        current_deck_id = None
    elif not decks:
        study_cards = []
        current_deck_id = None
        st.markdown(
            """<div class="empty-state">
  <p class="empty-state-title">No decks available to study</p>
  <p class="empty-state-sub">Generate and save a flashcard deck first, then come back here to study.</p>
</div>""",
            unsafe_allow_html=True,
        )
    else:
        deck_map = {d["id"]: f"{d['title']} ({d['card_count']} cards)" for d in decks}
        deck_ids = list(deck_map.keys())
        sel_id = st.session_state.get("study_deck_id")
        def_idx = deck_ids.index(sel_id) if sel_id in deck_ids else 0
        chosen_id = st.selectbox(
            "Select Deck to Study",
            options=deck_ids,
            index=def_idx,
            format_func=lambda did: deck_map[did],
            key="study_mode_deck_sel",
        )
        if chosen_id != st.session_state.get("study_deck_id"):
            st.session_state["study_deck_id"] = chosen_id
            st.session_state["study_idx"] = 0
            st.session_state["study_show_answer"] = False
            st.session_state["study_session_correct"] = 0
            st.session_state["study_session_total"] = 0
        deck_obj = get_deck(chosen_id)
        study_cards = deck_obj["cards"] if deck_obj else []
        current_deck_id = chosen_id

    if weak_only and not study_cards:
        st.success("Great job — you have zero weak cards right now!")
    elif study_cards:
        idx = int(st.session_state.get("study_idx", 0))
        if idx >= len(study_cards):
            tot = int(st.session_state.get("study_session_total", 0))
            cor = int(st.session_state.get("study_session_correct", 0))
            acc = round((cor / tot) * 100.0, 1) if tot > 0 else 0.0
            st.success(f"Session complete! Reviewed {tot} card(s) with {acc}% accuracy.")
            if st.button("Study Again", type="primary", key="btn_study_again"):
                st.session_state["study_idx"] = 0
                st.session_state["study_show_answer"] = False
                st.session_state["study_session_correct"] = 0
                st.session_state["study_session_total"] = 0
                st.rerun()
        else:
            card = study_cards[idx]
            st.progress((idx + 1) / len(study_cards), text=f"Card {idx + 1} of {len(study_cards)}")
            with st.container(border=True):
                st.markdown(f'<div class="study-card-num">Card {idx + 1:02d} of {len(study_cards):02d}</div>', unsafe_allow_html=True)
                st.markdown(f'<div class="study-q">{html.escape(card["Question"])}</div>', unsafe_allow_html=True)
                if st.session_state.get("study_show_answer", False):
                    st.markdown(
                        f'<div class="study-a"><div class="study-a-label">Answer</div>{html.escape(card["Answer"])}</div>',
                        unsafe_allow_html=True,
                    )
                    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)
                    b1, b2 = st.columns(2, gap="medium")
                    with b1:
                        if st.button("✅ Got it right", type="primary", use_container_width=True, key=f"got_it_{card['id']}_{idx}"):
                            record_card_review(card["id"], True)
                            st.session_state["study_session_total"] = st.session_state.get("study_session_total", 0) + 1
                            st.session_state["study_session_correct"] = st.session_state.get("study_session_correct", 0) + 1
                            if idx + 1 >= len(study_cards):
                                record_study_session(
                                    current_deck_id,
                                    st.session_state["study_session_total"],
                                    st.session_state["study_session_correct"],
                                )
                            st.session_state["study_idx"] = idx + 1
                            st.session_state["study_show_answer"] = False
                            st.rerun()
                    with b2:
                        if st.button("🔁 Needs review", use_container_width=True, key=f"needs_rev_{card['id']}_{idx}"):
                            record_card_review(card["id"], False)
                            st.session_state["study_session_total"] = st.session_state.get("study_session_total", 0) + 1
                            if idx + 1 >= len(study_cards):
                                record_study_session(
                                    current_deck_id,
                                    st.session_state["study_session_total"],
                                    st.session_state["study_session_correct"],
                                )
                            st.session_state["study_idx"] = idx + 1
                            st.session_state["study_show_answer"] = False
                            st.rerun()
                else:
                    if st.button("Show Answer", type="primary", key=f"show_ans_{card['id']}_{idx}"):
                        st.session_state["study_show_answer"] = True
                        st.rerun()

# =========================================================
# PAGE 5: ANALYTICS
# =========================================================
elif active_page == "Analytics":
    st.markdown('<p class="sec-title">Study Analytics</p>', unsafe_allow_html=True)
    st.markdown('<p class="sec-sub">Real performance metrics computed from your SQLite study history.</p>', unsafe_allow_html=True)

    stats = get_dashboard_stats()
    decks = list_decks()
    weak_list = get_weak_cards()

    a1, a2, a3, a4 = st.columns(4, gap="medium")
    with a1:
        st.markdown(f'<div class="metric-card"><div class="metric-lbl">Saved Decks</div><div class="metric-val">{stats["total_decks"]}</div></div>', unsafe_allow_html=True)
    with a2:
        st.markdown(f'<div class="metric-card"><div class="metric-lbl">Cards Reviewed</div><div class="metric-val">{stats["cards_reviewed"]}</div></div>', unsafe_allow_html=True)
    with a3:
        st.markdown(f'<div class="metric-card"><div class="metric-lbl">Accuracy</div><div class="metric-val">{stats["accuracy_pct"]}%</div></div>', unsafe_allow_html=True)
    with a4:
        st.markdown(f'<div class="metric-card"><div class="metric-lbl">Weak Cards</div><div class="metric-val">{stats["weak_cards"]}</div></div>', unsafe_allow_html=True)

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)
    if decks:
        st.markdown('<p class="sec-title">Deck Performance</p>', unsafe_allow_html=True)
        perf_rows = [
            {
                "Deck": d["title"],
                "Cards": d["card_count"],
                "Reviewed": d["reviewed_cards"],
                "Progress (%)": d["progress_pct"],
                "Accuracy (%)": d["accuracy_pct"] if d["accuracy_pct"] is not None else 0.0,
                "Weak Cards": d["weak_count"],
            }
            for d in decks
        ]
        st.dataframe(pd.DataFrame(perf_rows), use_container_width=True, hide_index=True)

    if stats["recent_sessions"]:
        st.markdown('<p class="sec-title">Recent Study Sessions</p>', unsafe_allow_html=True)
        sess_rows = [
            {
                "Deck": s["deck_title"],
                "Cards Reviewed": s["cards_reviewed"],
                "Correct": s["correct_answers"],
                "Date": s["created_at"],
            }
            for s in stats["recent_sessions"]
        ]
        st.dataframe(pd.DataFrame(sess_rows), use_container_width=True, hide_index=True)
    elif not decks:
        st.markdown(
            """<div class="empty-state">
  <p class="empty-state-title">No analytics data yet</p>
  <p class="empty-state-sub">Create a deck and complete a study session to see real accuracy and progress analytics.</p>
</div>""",
            unsafe_allow_html=True,
        )

    if weak_list:
        st.markdown('<p class="sec-title">Weak Cards to Review</p>', unsafe_allow_html=True)
        st.dataframe(
            pd.DataFrame([{"Deck": w["deck_title"], "Question": w["Question"], "Answer": w["Answer"]} for w in weak_list]),
            use_container_width=True,
            hide_index=True,
        )

# =========================================================
# FOOTER
# =========================================================
st.markdown(
    '<div class="opt2-footer">Built with Streamlit, Gemini AI &amp; Python</div>',
    unsafe_allow_html=True,
)
