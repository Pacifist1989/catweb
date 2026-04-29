"""AI-guided coding platform — Flask backend.

Serves a static catalog of selectable prompts, streams Claude responses to the
browser via SSE, generates follow-up suggestion chips, and tracks the
selection-vs-typing metric in a small SQLite database.
"""

import json
import logging
import os
import random
import sqlite3
import uuid
from contextlib import closing
from typing import Iterator

import anthropic
from flask import Flask, Response, g, jsonify, render_template, request, stream_with_context
from pydantic import BaseModel, Field

from prompts import (
    CATEGORIES,
    DONE_CHIP,
    FALLBACK_FOLLOWUPS,
    STARTER_PROMPTS,
    SYSTEM_PROMPT,
    WELCOME_OPTIONS,
)

DB_PATH = os.environ.get("CATWEB_DB", "catweb.db")
COACH_MODEL = "claude-opus-4-7"
SUGGESTION_MODEL = "claude-opus-4-7"  # Could downgrade to claude-haiku-4-5 for cost.

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("catweb")

app = Flask(__name__, static_folder="static", template_folder=".")


# ---------------------------------------------------------------------------
# Anthropic client (lazy — server still boots without an API key, so the UI
# can render a helpful "configure your key" recovery card).
# ---------------------------------------------------------------------------

def get_anthropic_client() -> anthropic.Anthropic | None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    if not hasattr(get_anthropic_client, "_client"):
        get_anthropic_client._client = anthropic.Anthropic()
    return get_anthropic_client._client


# ---------------------------------------------------------------------------
# SQLite — three tables, opened per-request via Flask's `g`.
# ---------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
);
CREATE TABLE IF NOT EXISTS metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT,
    kind TEXT NOT NULL,
    chars INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.executescript(SCHEMA)
        db.commit()


init_db()


# ---------------------------------------------------------------------------
# Static catalog endpoint — the browser fetches this once on load.
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/catalog")
def catalog():
    return jsonify(
        {
            "welcome": WELCOME_OPTIONS,
            "categories": CATEGORIES,
            "starters": {f"{cat}/{sub}": prompts for (cat, sub), prompts in STARTER_PROMPTS.items()},
            "fallback_followups": FALLBACK_FOLLOWUPS,
            "done_chip": DONE_CHIP,
        }
    )


# ---------------------------------------------------------------------------
# Conversation lifecycle.
# ---------------------------------------------------------------------------

@app.route("/api/conversations", methods=["POST"])
def create_conversation():
    convo_id = uuid.uuid4().hex
    db = get_db()
    db.execute("INSERT INTO conversations (id) VALUES (?)", (convo_id,))
    db.commit()
    return jsonify({"conversation_id": convo_id})


def load_history(db: sqlite3.Connection, convo_id: str) -> list[dict]:
    rows = db.execute(
        "SELECT role, content FROM messages WHERE conversation_id = ? ORDER BY id ASC",
        (convo_id,),
    ).fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in rows]


def save_message(db: sqlite3.Connection, convo_id: str, role: str, content: str) -> None:
    db.execute(
        "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)",
        (convo_id, role, content),
    )
    db.commit()


# ---------------------------------------------------------------------------
# Streaming chat endpoint (SSE).
# ---------------------------------------------------------------------------

def sse(payload: dict) -> str:
    return f"data: {json.dumps(payload)}\n\n"


@app.route("/api/chat/stream", methods=["POST"])
def chat_stream():
    body = request.get_json(force=True)
    convo_id = body.get("conversation_id")
    user_text = (body.get("text") or "").strip()

    if not convo_id or not user_text:
        return jsonify({"error": "conversation_id and text required"}), 400

    client = get_anthropic_client()
    if client is None:
        def err_only() -> Iterator[str]:
            yield sse(
                {
                    "type": "error",
                    "reason": "ANTHROPIC_API_KEY is not set on the server. Set it and restart.",
                    "recoverable": True,
                }
            )

        return Response(stream_with_context(err_only()), mimetype="text/event-stream")

    db = get_db()
    save_message(db, convo_id, "user", user_text)
    history = load_history(db, convo_id)

    def generate() -> Iterator[str]:
        collected: list[str] = []
        try:
            with client.messages.stream(
                model=COACH_MODEL,
                max_tokens=2048,
                thinking={"type": "adaptive"},
                output_config={"effort": "medium"},
                system=[
                    {
                        "type": "text",
                        "text": SYSTEM_PROMPT,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                messages=history,
            ) as stream:
                for text in stream.text_stream:
                    collected.append(text)
                    yield sse({"type": "delta", "text": text})

                final = stream.get_final_message()
                full_text = "".join(collected)
                save_message(get_db(), convo_id, "assistant", full_text)
                log.info(
                    "chat usage: in=%s out=%s cache_read=%s cache_write=%s",
                    final.usage.input_tokens,
                    final.usage.output_tokens,
                    final.usage.cache_read_input_tokens,
                    final.usage.cache_creation_input_tokens,
                )
                yield sse({"type": "done"})

        except anthropic.AuthenticationError:
            yield sse({"type": "error", "reason": "API key was rejected.", "recoverable": True})
        except anthropic.RateLimitError:
            yield sse({"type": "error", "reason": "We're being rate-limited. Try again in a moment.", "recoverable": True})
        except anthropic.APIStatusError as e:
            yield sse({"type": "error", "reason": f"Claude returned an error ({e.status_code}). Try again.", "recoverable": True})
        except Exception as e:  # noqa: BLE001
            log.exception("stream failed")
            yield sse({"type": "error", "reason": f"Something unexpected broke: {e}", "recoverable": True})

    return Response(stream_with_context(generate()), mimetype="text/event-stream")


# ---------------------------------------------------------------------------
# Follow-up suggestion chips. Generated via structured outputs so we always
# get exactly 4 valid chips back. Falls back to the static catalog on any
# error so the UI never gets stuck.
# ---------------------------------------------------------------------------

class Suggestion(BaseModel):
    label: str = Field(description="Short button label, max ~6 words, in the user's voice.")
    prompt: str = Field(description="The full prompt that gets sent if they tap this. One sentence.")


class FollowUpSuggestions(BaseModel):
    items: list[Suggestion]


@app.route("/api/suggestions", methods=["POST"])
def suggestions():
    body = request.get_json(force=True)
    convo_id = body.get("conversation_id")
    if not convo_id:
        return jsonify({"error": "conversation_id required"}), 400

    client = get_anthropic_client()
    db = get_db()
    history = load_history(db, convo_id)
    if not history or client is None:
        return jsonify({"suggestions": FALLBACK_FOLLOWUPS, "fallback": True})

    last_assistant = next(
        (m["content"] for m in reversed(history) if m["role"] == "assistant"), ""
    )

    instruction = (
        "You are designing the next 4 buttons a complete-beginner user will see "
        "after this assistant message. Each button must be tappable instead of typed. "
        "Make them concrete, friendly, and varied — one to keep building, one to "
        "tweak/style, one to add a small feature, and one to learn or debug. "
        "Use the user's voice for both the button label and the prompt that gets "
        "sent when they tap it. Keep labels under ~6 words.\n\n"
        f"Assistant's last message:\n---\n{last_assistant[:4000]}\n---"
    )

    try:
        response = client.messages.parse(
            model=SUGGESTION_MODEL,
            max_tokens=600,
            output_format=FollowUpSuggestions,
            messages=[{"role": "user", "content": instruction}],
        )
        items = [s.model_dump() for s in response.parsed_output.items[:4]]
        if not items:
            raise ValueError("empty suggestion list")
        return jsonify({"suggestions": items, "fallback": False})
    except Exception as e:  # noqa: BLE001
        log.warning("suggestion call failed, using fallback: %s", e)
        return jsonify({"suggestions": FALLBACK_FOLLOWUPS, "fallback": True})


# ---------------------------------------------------------------------------
# Metrics — the North Star: % of interactions that are selections vs typed.
# ---------------------------------------------------------------------------

@app.route("/api/metrics", methods=["POST"])
def metrics():
    body = request.get_json(force=True)
    kind = body.get("kind")
    if kind not in ("selection", "typed"):
        return jsonify({"error": "kind must be 'selection' or 'typed'"}), 400

    db = get_db()
    db.execute(
        "INSERT INTO metrics (conversation_id, kind, chars) VALUES (?, ?, ?)",
        (body.get("conversation_id"), kind, int(body.get("chars", 0))),
    )
    db.commit()
    return jsonify({"ok": True})


# ---------------------------------------------------------------------------
# "Surprise me" — server picks a random starter so the client doesn't need
# the full catalog logic.
# ---------------------------------------------------------------------------

@app.route("/api/surprise")
def surprise():
    all_starters = [
        {"category": cat, "subcategory": sub, "prompt": p}
        for (cat, sub), prompts in STARTER_PROMPTS.items()
        if cat != "surprise"
        for p in prompts
    ]
    return jsonify(random.choice(all_starters))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True, threaded=True)
