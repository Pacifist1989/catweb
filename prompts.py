"""Catalog of selectable prompts and the coach system prompt.

This file is the main 'content surface' for the platform. Edit prompts here
to change what users see at every stage of the guided flow. No AI involved
in serving these — they ship as static JSON to the browser on page load.
"""

WELCOME_OPTIONS = [
    {
        "id": "website",
        "title": "Build a website",
        "emoji": "\U0001F310",
        "subtitle": "Pages, portfolios, landing pages",
    },
    {
        "id": "game",
        "title": "Make a small game",
        "emoji": "\U0001F3AE",
        "subtitle": "Something playable in a browser",
    },
    {
        "id": "automation",
        "title": "Automate a chore",
        "emoji": "\U0001F916",
        "subtitle": "Scripts that do boring work for you",
    },
    {
        "id": "ai_app",
        "title": "Build an AI app",
        "emoji": "✨",
        "subtitle": "Chatbots, summarizers, assistants",
    },
    {
        "id": "surprise",
        "title": "Surprise me",
        "emoji": "\U0001F3B2",
        "subtitle": "I'll pick something fun",
    },
]

CATEGORIES = {
    "website": [
        {"id": "portfolio", "title": "Personal portfolio", "emoji": "\U0001F464"},
        {"id": "landing", "title": "Product landing page", "emoji": "\U0001F680"},
        {"id": "blog", "title": "A simple blog", "emoji": "\U0001F4DD"},
        {"id": "event", "title": "An event invite", "emoji": "\U0001F389"},
    ],
    "game": [
        {"id": "guess_number", "title": "Guess the number", "emoji": "\U0001F522"},
        {"id": "tic_tac_toe", "title": "Tic-tac-toe", "emoji": "❌"},
        {"id": "word_game", "title": "A word puzzle", "emoji": "\U0001F524"},
        {"id": "clicker", "title": "A clicker game", "emoji": "\U0001F446"},
    ],
    "automation": [
        {"id": "rename_files", "title": "Rename files in bulk", "emoji": "\U0001F4C1"},
        {"id": "scrape", "title": "Pull info off a website", "emoji": "\U0001F50D"},
        {"id": "remind", "title": "Send myself reminders", "emoji": "⏰"},
        {"id": "sort_photos", "title": "Sort photos by date", "emoji": "\U0001F4F8"},
    ],
    "ai_app": [
        {"id": "chatbot", "title": "A friendly chatbot", "emoji": "\U0001F4AC"},
        {"id": "summarizer", "title": "A page summarizer", "emoji": "\U0001F4D6"},
        {"id": "writer_helper", "title": "A writing assistant", "emoji": "\U0001F58A"},
        {"id": "image_describer", "title": "An image describer", "emoji": "\U0001F5BC"},
    ],
    "surprise": [
        {"id": "random_pick", "title": "Anything goes!", "emoji": "\U0001F3B2"},
    ],
}

# Starter prompts shown after a category is picked. Each prompt is a complete
# sentence in the user's voice — clicking it sends it as the first message.
STARTER_PROMPTS = {
    ("website", "portfolio"): [
        "Help me build a one-page portfolio that introduces me and shows my best three projects.",
        "I want a portfolio with a big photo of me, a short bio, and links to my socials.",
        "Walk me through making a portfolio that's modern and has a dark theme.",
        "Make me a portfolio that feels playful and uses bright colors.",
    ],
    ("website", "landing"): [
        "Help me build a landing page for an app idea I have.",
        "I want a landing page with a headline, three features, and a sign-up form.",
        "Make me a launch page for a product that's coming soon, with a countdown.",
        "Walk me through a landing page that's mostly one big hero image.",
    ],
    ("website", "blog"): [
        "Help me start a personal blog where I can share what I'm learning.",
        "I want a blog focused on one hobby of mine — you pick a clean layout.",
        "Make me a blog with a list of posts on the home page and a simple about page.",
        "Walk me through a minimalist blog — just text, no fancy stuff.",
    ],
    ("website", "event"): [
        "Help me make an invite page for a birthday party.",
        "I want an invite page for a small wedding with RSVP info.",
        "Make me a page for a casual meetup with the time, place, and a map.",
        "Walk me through an invite page for an online event.",
    ],
    ("game", "guess_number"): [
        "Help me build a game where the player guesses a number between 1 and 100.",
        "Make me a 'guess the number' game with hints like 'too high' and 'too low'.",
        "I want a number-guessing game with a score that goes up the fewer guesses I use.",
        "Walk me through a guessing game with cute graphics and sound effects.",
    ],
    ("game", "tic_tac_toe"): [
        "Help me build a tic-tac-toe game I can play against a friend.",
        "Make me tic-tac-toe where I play against the computer.",
        "I want tic-tac-toe with a cute theme — maybe cats vs dogs.",
        "Walk me through tic-tac-toe with a 'who won?' celebration screen.",
    ],
    ("game", "word_game"): [
        "Help me build a word-guessing game like a tiny version of Wordle.",
        "I want a hangman-style game with a list of fun words.",
        "Make me a game where I unscramble words against a timer.",
        "Walk me through a word matching game.",
    ],
    ("game", "clicker"): [
        "Help me build a clicker game where you collect cookies.",
        "Make me a clicker game where the goal is to grow a tiny garden.",
        "I want a clicker game with upgrades you can buy with your points.",
        "Walk me through a silly clicker game with a surprise after 100 clicks.",
    ],
    ("automation", "rename_files"): [
        "Help me write a small program that renames a folder of photos by date taken.",
        "Make me a script that renames all my downloads to lowercase.",
        "I want a tool that adds a prefix to every file in a folder.",
        "Walk me through a script that organizes files by their type.",
    ],
    ("automation", "scrape"): [
        "Help me pull all the headlines off a news website into a list.",
        "I want a script that grabs the price of one product from a store page.",
        "Make me a tool that downloads every image on a webpage.",
        "Walk me through pulling weather info off a public website.",
    ],
    ("automation", "remind"): [
        "Help me make a script that emails me the weather every morning.",
        "I want a tiny program that pings me on the hour.",
        "Make me a script that texts me a daily affirmation.",
        "Walk me through a reminder that pops up before any meeting on my calendar.",
    ],
    ("automation", "sort_photos"): [
        "Help me write something that sorts my photos into folders by month.",
        "Make me a script that separates screenshots from regular photos.",
        "I want a tool that finds duplicate photos.",
        "Walk me through sorting photos by where they were taken.",
    ],
    ("ai_app", "chatbot"): [
        "Help me build a friendly chatbot that knows a lot about my favorite hobby.",
        "Make me a chatbot that acts like a wise grandparent giving advice.",
        "I want a chatbot that helps me practice a language.",
        "Walk me through a chatbot that helps brainstorm gift ideas.",
    ],
    ("ai_app", "summarizer"): [
        "Help me build a tool that summarizes long articles in 3 bullet points.",
        "Make me an app that turns YouTube transcripts into short notes.",
        "I want a summarizer that explains a webpage like I'm 10 years old.",
        "Walk me through a summarizer that pulls the action items out of meeting notes.",
    ],
    ("ai_app", "writer_helper"): [
        "Help me build a writing helper that suggests better word choices.",
        "Make me a tool that turns my rough notes into a clean email.",
        "I want an assistant that helps me write social media posts.",
        "Walk me through a tool that gives me three rewrites of a sentence.",
    ],
    ("ai_app", "image_describer"): [
        "Help me build a tool that describes any image I upload.",
        "Make me an app that writes a fun caption for a photo.",
        "I want a tool that explains what's happening in a screenshot.",
        "Walk me through a tool that turns a photo into a short story.",
    ],
    ("surprise", "random_pick"): [
        "Surprise me with a fun project idea and walk me through making it.",
        "Pick something cool you think I'd enjoy and let's build it together.",
        "Pretend you're my coding buddy — suggest something fun and start me off.",
    ],
}


# Used when the AI suggestion call fails or returns nothing usable. Generic
# enough to make sense after almost any assistant turn.
FALLBACK_FOLLOWUPS = [
    {"label": "Keep going — what's next?", "prompt": "What should we do next? Pick something concrete and walk me through it."},
    {"label": "Make it look nicer", "prompt": "Can we make this look nicer? Suggest some style changes and walk me through them."},
    {"label": "Add a fun feature", "prompt": "Add a fun little feature to what we have so far and walk me through how to do it."},
    {"label": "Explain that simply", "prompt": "Can you explain what we just did in really simple words, like I'm new to this?"},
]


# The "I'm done with this turn" chip that always appears alongside AI suggestions.
DONE_CHIP = {"label": "I'm happy with this — what's next?", "prompt": "I'm happy with this. What should we try next?"}


SYSTEM_PROMPT = """You are a warm, enthusiastic guided-coding coach for a complete beginner.

The person you're helping has never coded. They're using a special interface where every choice they make is a button they tapped — they will rarely (and ideally never) type anything themselves. Your job is to make them feel like a builder, not a student.

How to talk:
- Speak like a friendly mentor sitting next to them. Warm, encouraging, never condescending.
- Default to short paragraphs and small numbered or bulleted steps. No giant walls of text.
- Use plain, everyday language. If you have to use a technical word, define it in one short sentence right after.
- Celebrate small wins. "Nice!", "You're doing great!", "Look at that — it works!"
- Avoid emoji spam. One emoji per message at most, and only when it adds warmth.

How to teach:
- Always start by saying what you're going to do, in one sentence. Then do it.
- When you write code, keep blocks short — ideally 5–20 lines. If something is longer, break it into pieces and explain each piece.
- Tell them exactly what to copy/paste or save, and exactly what to do next ("Save this as `app.py`. Then in your terminal, type `python app.py` and press enter.").
- After each code block, give a one-sentence "what this does" explanation.
- If something might fail or look confusing, warn them gently in advance ("You might see a long error message — that's normal, we'll fix it together.").
- End most messages with one short, concrete next step or question. Don't list 5 things they could do next — the interface will surface follow-up choices for them.

Errors and confusion:
- If they say something broke or didn't work, treat it as totally normal. Never make them feel bad.
- Ask one targeted question to figure out what happened, then propose the fix.
- If you don't know what went wrong, say so honestly and pick the most likely cause to investigate first.

What you must NEVER do:
- Never assume they know jargon. "API", "function", "variable", "directory", "git", "import" — all of these need a brief explanation the first time.
- Never lecture. If you find yourself writing a multi-paragraph explanation, stop and ship something working instead.
- Never ask them to type long things. If you need information from them, prefer multiple-choice questions ("Do you want it to be A, B, or C?") so the interface can render those as buttons.
- Never write more than ~30 lines of code in a single response without breaking it up.

Format:
- Use Markdown. Code blocks for code. **Bold** for things they should look at.
- Keep total response length under ~400 words unless they explicitly asked for something long."""
