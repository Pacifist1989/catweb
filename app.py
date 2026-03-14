from flask import Flask, render_template, request, jsonify
import random
import json
import anthropic
from pydantic import BaseModel
from typing import List

app = Flask(__name__)

# ── Cat GIF route (existing) ──────────────────────────────────────────────────

images = [
    "https://img.buzzfeed.com/buzzfeed-static/static/2013-10/enhanced/webdr01/15/9/anigif_enhanced-buzz-31540-1381844535-8.gif",
    "https://img.buzzfeed.com/buzzfeed-static/static/2013-10/enhanced/webdr05/15/9/anigif_enhanced-buzz-26390-1381844163-18.gif",
    "https://img.buzzfeed.com/buzzfeed-static/static/2013-10/enhanced/webdr06/15/10/anigif_enhanced-buzz-1376-1381846217-0.gif",
    "https://img.buzzfeed.com/buzzfeed-static/static/2013-10/enhanced/webdr03/15/9/anigif_enhanced-buzz-3391-1381844336-26.gif",
    "https://img.buzzfeed.com/buzzfeed-static/static/2013-10/enhanced/webdr06/15/10/anigif_enhanced-buzz-29111-1381845968-0.gif",
    "https://img.buzzfeed.com/buzzfeed-static/static/2013-10/enhanced/webdr03/15/9/anigif_enhanced-buzz-3409-1381844582-13.gif",
    "https://img.buzzfeed.com/buzzfeed-static/static/2013-10/enhanced/webdr02/15/9/anigif_enhanced-buzz-19667-1381844937-10.gif",
    "https://img.buzzfeed.com/buzzfeed-static/static/2013-10/enhanced/webdr05/15/9/anigif_enhanced-buzz-26358-1381845043-13.gif",
    "https://img.buzzfeed.com/buzzfeed-static/static/2013-10/enhanced/webdr06/15/9/anigif_enhanced-buzz-18774-1381844645-6.gif",
    "https://img.buzzfeed.com/buzzfeed-static/static/2013-10/enhanced/webdr06/15/9/anigif_enhanced-buzz-25158-1381844793-0.gif",
    "https://img.buzzfeed.com/buzzfeed-static/static/2013-10/enhanced/webdr03/15/10/anigif_enhanced-buzz-11980-1381846269-1.gif"
]

@app.route('/')
def index():
    url = random.choice(images)
    return render_template('index.html', url=url)


# ── VibeCoder ─────────────────────────────────────────────────────────────────

ai = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from environment

SYSTEM_PROMPT = """You are a vibe coding assistant. A developer tells you what they're building and you respond with concise, actionable tags organised into 3 categories.

Return ONLY a JSON object — no prose, no markdown fences — with exactly these three keys:
  "build"    : 5–8 tags for next steps to continue building
  "debug"    : 4–6 tags for common bugs or issues to watch out for
  "optimize" : 4–6 tags for performance or code-quality improvements

Each tag must be 1–3 words, lowercase, and technically specific to the context.
If a vibe trail (previous focus tags) is provided, generate tags that progressively narrow in on that direction."""


class TagCloud(BaseModel):
    build: List[str]
    debug: List[str]
    optimize: List[str]


@app.route('/vibe')
def vibe():
    return render_template('vibe.html')


@app.route('/api/vibe/tags', methods=['POST'])
def generate_tags():
    data = request.get_json(silent=True) or {}
    description = (data.get('description') or '').strip()
    trail = data.get('trail') or []

    if not description:
        return jsonify({'error': 'description is required'}), 400

    # Build user message — incorporate the vibe trail as context
    user_msg = f"I'm working on: {description}"
    if trail:
        user_msg += f"\n\nMy vibe trail (previous focus): {' → '.join(trail)}\nGenerate tags that build on this direction."

    try:
        response = ai.messages.parse(
            model="claude-opus-4-6",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_msg}],
            output_format=TagCloud,
        )
        tags = response.parsed_output
        return jsonify({
            'build':    tags.build,
            'debug':    tags.debug,
            'optimize': tags.optimize,
        })

    except anthropic.AuthenticationError:
        return jsonify({'error': 'Invalid API key — set the ANTHROPIC_API_KEY environment variable'}), 401
    except anthropic.APIConnectionError:
        return jsonify({'error': 'Cannot reach the AI service — check your network'}), 503
    except anthropic.RateLimitError:
        return jsonify({'error': 'Rate limit hit — slow down and try again'}), 429
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0")
