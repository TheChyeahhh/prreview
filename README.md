# prreview

> AI-powered pull request reviewer. Instant code review for any GitHub PR — free, local, fast.

No CodeRabbit account. No waiting for CI bots. Just point it at any PR and get a real review in seconds.

---

## What it does

Fetches the PR diff, title, description, and existing comments — then gives you:

- **Summary** — what the PR actually does in 2-3 sentences
- **Issues** — bugs, security holes, performance problems, logic errors (with severity)
- **Suggestions** — non-blocking improvements
- **Verdict** — APPROVE ✅ / REQUEST CHANGES ❌ / NEEDS DISCUSSION 💬

Optionally posts the review back to GitHub as a comment with `--comment`.

---

## Demo

```bash
$ prreview https://github.com/expressjs/express/pull/5823
```

```text
──────────────────────────────── prreview ──────────────────────────────────
  PR:      #5823  (expressjs/express)
  Backend: claude

  fix: handle undefined req.headers gracefully
  @defunctzombie · +12 -3 · 2 file(s)

╭──────────────── PR Review  #5823 · expressjs/express ──────────────────────╮
│                                                                             │
│  ## Summary                                                                 │
│  This PR adds a null-check for req.headers before accessing properties...   │
│                                                                             │
│  ## Issues                                                                  │
│  **[HIGH] [BUG]** — `lib/request.js:42`                                     │
│  The null check uses == instead of ===, allowing loose null/undefined...    │
│                                                                             │
│  ## Suggestions                                                             │
│  1. Add a test case for the undefined headers scenario...                   │
│                                                                             │
╰─────────────────────────────────────────────────────────────────────────────╯

╭─────────────────────────────────────────────╮
│  ❌ REQUEST CHANGES                          │
╰─────────────────────────────────────────────╯
```

---

## Requirements

- **GitHub CLI (`gh`)** installed and authenticated
  - Mac: `brew install gh` then `gh auth login`
  - Windows/Linux: [cli.github.com](https://cli.github.com)
- Python 3.9+
- A [Claude API key](https://console.anthropic.com) or [OpenAI API key](https://platform.openai.com)

---

## Installation

**Mac / Linux:**

```bash
git clone https://github.com/TheChyeahhh/prreview.git
cd prreview
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

**Windows:**

```bash
git clone https://github.com/TheChyeahhh/prreview.git
cd prreview
python -m venv .venv
.venv\Scripts\activate
pip install -e .
```

---

## Setup

```bash
cp .env.example .env
```

Open `.env` and add your key:

```env
ANTHROPIC_API_KEY=sk-ant-your-key-here
OPENAI_API_KEY=sk-your-key-here
AI_BACKEND=claude
```

---

## Usage

```bash
# Full URL
prreview https://github.com/owner/repo/pull/123

# Short form
prreview owner/repo#123

# If you're inside the repo
prreview 123

# Post the review as a GitHub comment
prreview owner/repo#123 --comment

# Use OpenAI instead of Claude
prreview owner/repo#123 --backend openai
```

---

## Issue severity levels

| Severity | Meaning |
| --- | --- |
| CRITICAL | Security vulnerability or data loss risk — must fix |
| HIGH | Bug that will cause incorrect behavior |
| MEDIUM | Logic issue or missing edge case handling |
| LOW | Style, naming, or minor improvement |

---

## Future Ideas

- `--watch` mode to auto-review new commits pushed to a PR
- GitHub Actions workflow to run prreview on every PR automatically
- Slack/Discord notification with verdict
- Custom review rules via `.prreview.yaml`

---

## License

MIT
