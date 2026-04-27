# catweb

A personal AI + World news aggregator. Pulls from sources you pick (RSS feeds, YouTube
channels, subreddits, JS-rendered sites, and logged-in paid subscriptions) into a
SQLite-backed Flask app with a minimal HTMX UI.

## What's in v1

- **RSS / Atom** sources — generic feed reader (smol.ai, BBC, Guardian, AP, …)
- **YouTube** sources — by channel ID (uses YouTube's per-channel RSS)
- **Reddit** sources — by subreddit name (uses `/r/<sub>/.rss`)
- **Headless** sources — Playwright + Chromium for JS-heavy sites and logged-in
  paywalled sites (NYT, FT, Bloomberg, X timeline)
- Per-item read/unread state, AI / World / All tabs, search, manual refresh
- 15-minute background fetch with jitter, per-source failure backoff
- Single Flask app, single SQLite file, single Docker Compose stack with Caddy + TLS

## Honest caveats (read once)

- **Headless logged-in scraping violates the TOS** of NYT/WSJ/FT/Bloomberg/X. This is
  a personal-use tool. Don't share access, don't redistribute scraped content, don't
  monetize. Your subscription account can be flagged.
- **Detection is real.** Cloudflare-protected sites and X will sometimes break.
  Treat headless sources as best-effort.
- **Resource cost.** Chromium adds ~250 MB resident plus spikes during fetch. Plan
  for 4 GB RAM on the VPS if you have multiple headless sources.

## Quick start (local)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium                # only needed if you'll use headless sources

cp .env.example .env
mkdir -p data/profiles
sed -i 's|/data|./data|g' .env             # point DATA_DIR at ./data for local dev

python scripts/seed_db.py                  # populate AI + World defaults
flask --app wsgi run --debug               # http://localhost:5000
```

Click **refresh** on the feed page to trigger a fetch immediately. The background
scheduler also runs every 15 minutes.

## Adding sources

Either via the `/sources` page in the UI, or by editing `seed_sources.yaml` and
re-running `python scripts/seed_db.py`.

### RSS / YouTube / Reddit

```yaml
ai:
  - name: My favourite blog
    kind: rss
    url_or_id: https://example.com/feed.xml
  - name: AI Explained
    kind: youtube
    url_or_id: UCNJ1Ymd5yFuUPtn21xtRbbw    # channel ID
  - name: r/LocalLLaMA
    kind: reddit
    url_or_id: LocalLLaMA
```

### Headless (no login) — selector mode

```yaml
ai:
  - name: Some JS-rendered site
    kind: headless
    url_or_id: https://example.com/news
    config_json:
      item_selector: ".article-card"
      title_selector: "h3"
      link_selector: "a"
```

### Headless (logged-in) — paywall / X

1. Create the cookie profile interactively:

   ```bash
   python scripts/login.py --profile nyt --start-url https://www.nytimes.com/
   ```

   A real Chromium window opens. Log in, then press Enter in the terminal. Cookies
   are saved to `./data/profiles/nyt/state.json`.

2. Add a source that references the profile:

   ```yaml
   world:
     - name: NYT World
       kind: headless
       url_or_id: https://www.nytimes.com/section/world
       config_json:
         site_key: nyt
         profile: nyt
   ```

   Adapters live in `app/sources/sites/`. Built-in: `x` (timeline scraper), `nyt`
   (section page). Add your own there for other sites — each is ~30–80 lines.

3. When the profile expires (login wall reappears), the source's row on `/sources`
   turns red. Re-run `scripts/login.py` to refresh.

## Deploy to a VPS

Aim for 4 GB RAM (Hetzner CX22 or similar, ~$6–8/mo).

```bash
# on the VPS
git clone <this repo>
cd catweb
cp .env.example .env && $EDITOR .env       # set SECRET_KEY at minimum
$EDITOR Caddyfile                          # set news.yourdomain.com
docker compose up -d
```

Caddy handles Let's Encrypt automatically once your DNS A record points at the VPS.

To create cookie profiles on the VPS, the easiest path is to create them locally
(headed Chromium) and `scp` the `data/profiles/<name>/` directory up.

## Layout

```
app/
  __init__.py        Flask factory
  config.py          env + paths
  db.py              SQLite engine + session
  models.py          Source, Item
  browser.py         Playwright lifecycle (singleton browser)
  fetcher.py         fetch_source, fetch_all, upsert
  scheduler.py       APScheduler init
  sources/
    base.py          BaseSource + ItemDTO
    rss.py           feedparser + httpx
    youtube.py       RSS subclass
    reddit.py        RSS subclass
    headless.py      Playwright source (selector + adapter modes)
    sites/
      x.py           X timeline scraper
      nyt.py         NYT section scraper
  routes/            feed, items, sources blueprints
  templates/         Jinja + HTMX partials
static/style.css
scripts/
  seed_db.py         load seed_sources.yaml
  login.py           interactive cookie capture
seed_sources.yaml
Dockerfile           on top of mcr.microsoft.com/playwright/python
docker-compose.yml   app + caddy
Caddyfile
wsgi.py
```
