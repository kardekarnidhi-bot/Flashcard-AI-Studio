# PS22 — GenAI Flashcard Generator

A Streamlit mini-project that converts pasted study notes into Q&A flashcards using Gemini, displays them in a Pandas table, and exports them as CSV.

## Features
- Paste notes
- Choose card count and difficulty
- Generate structured Q&A cards
- JSON parsing and Pandas DataFrame display
- Expandable card previews
- CSV download
- API key kept in local `.env`

## Setup (Windows)
1. Install Python 3.10+.
2. Open PowerShell in the project folder:
   `python -m venv venv`
   `venv\\Scripts\\Activate.ps1`
3. Install: `pip install -r requirements.txt`
4. Copy `.env.example` to `.env`, then add your Gemini API key.
5. Run: `streamlit run app.py`

Never commit `.env` or API credentials. `.gitignore` excludes them.

## Suggested testing
Test with notes on Python, ML, SQL, NLP, and Deep Learning. Verify each card against the original notes.
