# SkillRadar — Working Prototype (Streamlit)

A real, runnable prototype of SkillRadar: a hyper-local, AI-matched expert finder.
This matches the architecture and demo story from the pitch deck (Bob Chen,
Platform Engineering, "1 floor up" — try the first example button and you'll
see exactly that match).

## Why this version exists

The first version of this prototype was built with **Flask**, which runs fine
locally but **cannot run on Streamlit Cloud**. Streamlit Cloud only knows how
to execute Streamlit scripts — it imports your `app.py` into its own process
and re-runs it on every interaction. It does not start a separate Flask dev
server for you. When the Flask app's `app.run(...)` line executed inside
Streamlit Cloud's process, it tried to install a signal handler for its
auto-reloader, which only works in the main thread of the main interpreter —
and Streamlit Cloud doesn't give it that, hence the
`ValueError: signal only works in main thread of the main interpreter`
crash loop you saw in the logs.

**This version is a true Streamlit app** — no Flask, no `app.run()`, no second
web server. Streamlit itself is the entire app server, so it deploys cleanly
on Streamlit Cloud.

If you ever want to self-host on a platform that *does* run Flask (Render,
Railway, Fly.io, PythonAnywhere, etc.) instead, just ask — the matching engine
(`matcher.py`) is framework-agnostic and works behind either a Flask or
Streamlit front end.

## What's real vs. simulated

**Real (no API key needed):**
- Semantic search: actual TF-IDF + cosine similarity over employee bios/skills
  (scikit-learn) — not a hardcoded lookup. Different queries genuinely re-rank.
- Query expansion: a small domain synonym glossary that broadens the query
  before matching (e.g. "Docker" pulls in "Kubernetes", "container", etc.) —
  stands in for an LLM query-expansion call.
- Proximity filtering: real floor/building distance scoring, blended with
  semantic relevance, exactly as described on the architecture slide.
- AI intro message drafting: template-based natural language generation.

**Simulated (clearly labeled in the UI):**
- The "Ping" expander shows the AI-drafted message and lets you copy it via
  the code block — it does **not** actually send anything to Slack/Teams.
  See the docstrings in `matcher.py` for where to wire in a real webhook or
  LLM API call later.

## Setup (local)

```bash
pip install -r requirements.txt
```

## Run it (local)

```bash
streamlit run app.py
```

Streamlit will open the app in your browser automatically (usually
`http://localhost:8501`).

## Deploying on Streamlit Cloud

1. Push this folder to a GitHub repo (or update your existing one).
2. In Streamlit Cloud, set the **main module path** to wherever `app.py`
   lives in your repo (e.g. `skillradar-app/app.py`, matching your existing
   deployment).
3. Streamlit Cloud installs `requirements.txt` automatically — no other
   config needed. There is no `app.run()` anywhere, so there's nothing for
   it to conflict with.

## Try the exact deck demo

1. Click the **"Kubernetes crash loop"** example button (or type the query
   yourself).
2. Keep "Your building" = A, "Your floor" = 3 (Alice's position in the deck).
3. Click **Find an expert**.
4. **Bob Chen, Platform Engineering** should rank #1, with
   "Building A, Floor 4 — 1 floor up" — exactly the story from slide 4 of
   the pitch deck.
5. Expand **"Ping Bob"** to see the AI-drafted intro message.

Other queries to try:
- "I need help running a usability test and cleaning up a Figma prototype"
  → matches Lena Hoffman, Product Design
- "Our payments microservice keeps timing out, Postgres connection pool issue"
  → matches Daniel Kim, Backend Engineering
- "I need to understand vendor contract terms before a SaaS renewal"
  → matches Hannah Brooks (Legal) or Yuki Tanaka (Finance/Procurement)

## Project structure

```
skillradar-app/
├── app.py              # Streamlit app (UI + page logic)
├── matcher.py           # Matching engine (TF-IDF, proximity, message drafting)
├── employees.json       # Mock employee directory (20 people)
├── requirements.txt
└── README.md
```

## A note on testing

This file was written and syntax-checked, and the matching engine
(`matcher.py`) was independently tested and verified (same logic as the
previous version, confirmed Bob Chen still ranks #1 for the demo query).
However, this sandbox has no internet access, so Streamlit itself could not
be installed here to render the UI live before handing this to you — please
do a quick `streamlit run app.py` locally before your final demo/recording,
in case anything needs a small tweak once you see it rendered.

## Recording your demo video

Once this is running, follow the 3-minute script provided earlier:
1. Type the Kubernetes query live (don't paste — looks more natural)
2. Show the results loading and Bob Chen landing at #1
3. Point out the semantic match % and the proximity badge ("1 floor up")
4. Expand "Ping Bob" and show the generated message
5. Wrap with the business case from the deck

## Next steps to make this production-ready

- Swap `matcher.py`'s TF-IDF search for real OpenAI embeddings + a vector DB
  (ChromaDB/Pinecone) — the function signatures are already shaped for this
- Replace `draft_intro_message()` with an OpenAI chat completion call
- Wire the "Ping" expander to a real Slack/Teams incoming webhook URL
- Replace `employees.json` with a real (opt-in, anonymized if needed) HR
  directory feed
