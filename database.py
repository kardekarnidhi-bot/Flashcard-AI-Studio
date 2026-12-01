"""
Module: database.py
SQLite persistence for Flashcard AI Studio (Decks, Flashcards, Study Sessions, and Performance).
Uses Python's built-in sqlite3 module with parameterized queries.
"""

import datetime
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "flashcard_studio.db"


def _connect(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path = DEFAULT_DB_PATH) -> None:
    """Create tables if they do not exist."""
    with _connect(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS decks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                difficulty TEXT NOT NULL DEFAULT 'Mixed',
                include_examples INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS flashcards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                deck_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                times_reviewed INTEGER NOT NULL DEFAULT 0,
                times_correct INTEGER NOT NULL DEFAULT 0,
                is_weak INTEGER NOT NULL DEFAULT 0,
                next_review_at TEXT,
                FOREIGN KEY (deck_id) REFERENCES decks(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS study_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                deck_id INTEGER,
                cards_reviewed INTEGER NOT NULL DEFAULT 0,
                correct_answers INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (deck_id) REFERENCES decks(id) ON DELETE SET NULL
            );
            """
        )


def save_deck(
    title: str,
    difficulty: str,
    include_examples: bool,
    cards: List[Dict[str, str]],
    db_path: Path = DEFAULT_DB_PATH,
) -> int:
    """Persist a deck and its flashcards to SQLite, returning the new deck ID."""
    init_db(db_path)
    clean_title = (title or "").strip() or f"Study Deck ({datetime.datetime.now().strftime('%b %d %H:%M')})"
    now_iso = datetime.datetime.now().isoformat(timespec="seconds")

    with _connect(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO decks (title, difficulty, include_examples, created_at) VALUES (?, ?, ?, ?)",
            (clean_title, str(difficulty or "Mixed"), 1 if include_examples else 0, now_iso),
        )
        deck_id = int(cur.lastrowid)
        for c in cards:
            q = str(c.get("Question") or c.get("question") or "").strip()
            a = str(c.get("Answer") or c.get("answer") or "").strip()
            if q and a:
                conn.execute(
                    """
                    INSERT INTO flashcards (deck_id, question, answer, times_reviewed, times_correct, is_weak, next_review_at)
                    VALUES (?, ?, ?, 0, 0, 0, ?)
                    """,
                    (deck_id, q, a, now_iso),
                )
    return deck_id


def list_decks(db_path: Path = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Return all saved decks newest-first with real card count and study progress."""
    init_db(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                d.id,
                d.title,
                d.difficulty,
                d.include_examples,
                d.created_at,
                COUNT(f.id) AS card_count,
                COALESCE(SUM(CASE WHEN f.times_reviewed > 0 THEN 1 ELSE 0 END), 0) AS reviewed_cards,
                COALESCE(SUM(f.times_reviewed), 0) AS total_reviews,
                COALESCE(SUM(f.times_correct), 0) AS total_correct,
                COALESCE(SUM(f.is_weak), 0) AS weak_count
            FROM decks d
            LEFT JOIN flashcards f ON f.deck_id = d.id
            GROUP BY d.id
            ORDER BY d.id DESC
            """
        ).fetchall()

    result: List[Dict[str, Any]] = []
    for r in rows:
        tot_rev = int(r["total_reviews"] or 0)
        tot_cor = int(r["total_correct"] or 0)
        card_cnt = int(r["card_count"] or 0)
        rev_cards = int(r["reviewed_cards"] or 0)
        result.append(
            {
                "id": int(r["id"]),
                "title": r["title"],
                "difficulty": r["difficulty"],
                "include_examples": bool(r["include_examples"]),
                "created_at": r["created_at"],
                "card_count": card_cnt,
                "reviewed_cards": rev_cards,
                "total_reviews": tot_rev,
                "total_correct": tot_cor,
                "weak_count": int(r["weak_count"] or 0),
                "accuracy_pct": round((tot_cor / tot_rev) * 100.0, 1) if tot_rev > 0 else None,
                "progress_pct": round((rev_cards / card_cnt) * 100.0, 1) if card_cnt > 0 else 0.0,
            }
        )
    return result


def get_deck(deck_id: int, db_path: Path = DEFAULT_DB_PATH) -> Optional[Dict[str, Any]]:
    """Load one deck and all its flashcards from SQLite."""
    init_db(db_path)
    with _connect(db_path) as conn:
        d_row = conn.execute("SELECT * FROM decks WHERE id = ?", (int(deck_id),)).fetchone()
        if d_row is None:
            return None
        f_rows = conn.execute(
            "SELECT * FROM flashcards WHERE deck_id = ? ORDER BY id ASC",
            (int(deck_id),),
        ).fetchall()

    cards = [
        {
            "id": int(fr["id"]),
            "deck_id": int(fr["deck_id"]),
            "Question": fr["question"],
            "Answer": fr["answer"],
            "times_reviewed": int(fr["times_reviewed"]),
            "times_correct": int(fr["times_correct"]),
            "is_weak": bool(fr["is_weak"]),
            "next_review_at": fr["next_review_at"],
        }
        for fr in f_rows
    ]
    return {
        "id": int(d_row["id"]),
        "title": d_row["title"],
        "difficulty": d_row["difficulty"],
        "include_examples": bool(d_row["include_examples"]),
        "created_at": d_row["created_at"],
        "cards": cards,
    }


def delete_deck(deck_id: int, db_path: Path = DEFAULT_DB_PATH) -> None:
    """Delete a deck and its flashcards."""
    init_db(db_path)
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM decks WHERE id = ?", (int(deck_id),))


def record_card_review(card_id: int, is_correct: bool, db_path: Path = DEFAULT_DB_PATH) -> None:
    """Update real per-card review counts, weak flag, and next review timestamp."""
    init_db(db_path)
    now = datetime.datetime.now()
    # Simple spaced schedule: 1 day if correct, immediate (now) if needs review
    next_dt = now + datetime.timedelta(days=1 if is_correct else 0)
    with _connect(db_path) as conn:
        conn.execute(
            """
            UPDATE flashcards
            SET times_reviewed = times_reviewed + 1,
                times_correct = times_correct + ?,
                is_weak = ?,
                next_review_at = ?
            WHERE id = ?
            """,
            (1 if is_correct else 0, 0 if is_correct else 1, next_dt.isoformat(timespec="seconds"), int(card_id)),
        )


def record_study_session(
    deck_id: Optional[int],
    cards_reviewed: int,
    correct_answers: int,
    db_path: Path = DEFAULT_DB_PATH,
) -> int:
    """Persist a completed or in-progress study session summary."""
    init_db(db_path)
    now_iso = datetime.datetime.now().isoformat(timespec="seconds")
    with _connect(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO study_sessions (deck_id, cards_reviewed, correct_answers, created_at) VALUES (?, ?, ?, ?)",
            (int(deck_id) if deck_id is not None else None, int(cards_reviewed), int(correct_answers), now_iso),
        )
        return int(cur.lastrowid)


def get_weak_cards(db_path: Path = DEFAULT_DB_PATH) -> List[Dict[str, Any]]:
    """Return all cards marked as weak from real review history."""
    init_db(db_path)
    with _connect(db_path) as conn:
        rows = conn.execute(
            """
            SELECT f.*, d.title AS deck_title
            FROM flashcards f
            JOIN decks d ON d.id = f.deck_id
            WHERE f.is_weak = 1
            ORDER BY f.id ASC
            """
        ).fetchall()
    return [
        {
            "id": int(r["id"]),
            "deck_id": int(r["deck_id"]),
            "deck_title": r["deck_title"],
            "Question": r["question"],
            "Answer": r["answer"],
            "times_reviewed": int(r["times_reviewed"]),
            "times_correct": int(r["times_correct"]),
            "is_weak": True,
        }
        for r in rows
    ]


def get_dashboard_stats(db_path: Path = DEFAULT_DB_PATH) -> Dict[str, Any]:
    """Compute real, non-fabricated statistics from SQLite."""
    init_db(db_path)
    now_iso = datetime.datetime.now().isoformat(timespec="seconds")
    with _connect(db_path) as conn:
        total_decks = int(conn.execute("SELECT COUNT(*) FROM decks").fetchone()[0])
        total_flashcards = int(conn.execute("SELECT COUNT(*) FROM flashcards").fetchone()[0])
        total_sessions = int(conn.execute("SELECT COUNT(*) FROM study_sessions").fetchone()[0])
        agg = conn.execute(
            "SELECT COALESCE(SUM(times_reviewed), 0), COALESCE(SUM(times_correct), 0), COALESCE(SUM(is_weak), 0) FROM flashcards"
        ).fetchone()
        cards_reviewed = int(agg[0] or 0)
        correct_answers = int(agg[1] or 0)
        weak_cards = int(agg[2] or 0)
        due_cards = int(
            conn.execute(
                "SELECT COUNT(*) FROM flashcards WHERE next_review_at IS NOT NULL AND next_review_at <= ?",
                (now_iso,),
            ).fetchone()[0]
        )
        sessions_rows = conn.execute(
            """
            SELECT s.id, s.deck_id, d.title AS deck_title, s.cards_reviewed, s.correct_answers, s.created_at
            FROM study_sessions s
            LEFT JOIN decks d ON d.id = s.deck_id
            ORDER BY s.id DESC
            LIMIT 10
            """
        ).fetchall()

    accuracy_pct = round((correct_answers / cards_reviewed) * 100.0, 1) if cards_reviewed > 0 else 0.0
    recent_sessions = [
        {
            "id": int(r["id"]),
            "deck_title": r["deck_title"] or "Weak Cards Review",
            "cards_reviewed": int(r["cards_reviewed"]),
            "correct_answers": int(r["correct_answers"]),
            "created_at": r["created_at"],
        }
        for r in sessions_rows
    ]
    return {
        "total_decks": total_decks,
        "total_flashcards": total_flashcards,
        "total_sessions": total_sessions,
        "cards_reviewed": cards_reviewed,
        "correct_answers": correct_answers,
        "accuracy_pct": accuracy_pct,
        "weak_cards": weak_cards,
        "due_cards": due_cards,
        "recent_sessions": recent_sessions,
    }
