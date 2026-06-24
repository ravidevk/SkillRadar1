"""
SkillRadar — Streamlit app.

Run locally with:   streamlit run app.py
Deployed on Streamlit Cloud with main module path: skillradar-app/app.py

This replaces the earlier Flask version. Streamlit Cloud only knows how to
run Streamlit scripts (it imports this file into its own process and
re-runs it top-to-bottom on every interaction) - it does not start a Flask
dev server for you, which is why `app.run(...)` failed there. This file
has no Flask, no app.run(), and no second web server: Streamlit itself is
the entire app server.

The matching engine (matcher.py) is unchanged and framework-agnostic -
same TF-IDF + cosine similarity search, same proximity blending, same
template-based "AI" message drafting, no external API calls required.
"""

import streamlit as st
from matcher import search, describe_distance, draft_intro_message, _load_employees

st.set_page_config(
    page_title="SkillRadar — Hyper-Local Expert Finder",
    page_icon="\U0001F4E1",
    layout="centered",
)

BUILDINGS = ["A", "B", "C"]
FLOORS = [1, 2, 3, 4]

EXAMPLES = {
    "Kubernetes crash loop": "I keep getting a crash loop back-off error in my Kubernetes cluster and Docker isn't building.",
    "Figma usability test": "I need help running a usability test and cleaning up a Figma prototype before a client review.",
    "Postgres timeout issue": "Our payments microservice keeps timing out and I think it's a Postgres connection pool issue.",
    "Vendor contract question": "I need to understand vendor contract terms before we renew a SaaS subscription.",
}

# ---- Signal & Slate visual identity (matches the pitch deck) ----
st.markdown(
    """
    <style>
    :root {
        --navy: #151B2E;
        --teal: #14E0C9;
        --teal-deep: #0D9488;
        --slate: #475569;
    }
    .sr-eyebrow {
        font-size: 12.5px;
        letter-spacing: 2px;
        font-weight: 700;
        color: #0D9488;
        text-transform: uppercase;
        margin-bottom: 4px;
    }
    .sr-title {
        font-size: 34px;
        font-weight: 700;
        color: #0F172A;
        margin-bottom: 6px;
    }
    .sr-lede {
        font-size: 16px;
        color: #475569;
        margin-bottom: 18px;
    }
    .sr-card {
        background: white;
        border-radius: 14px;
        padding: 18px 22px;
        margin-bottom: 14px;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.08);
        border: 1.5px solid transparent;
    }
    .sr-card.sr-top {
        border-color: rgba(20, 224, 201, 0.45);
        box-shadow: 0 8px 24px rgba(13, 148, 136, 0.16);
    }
    .sr-name-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
    .sr-name { font-weight: 700; font-size: 17px; color: #0F172A; }
    .sr-dept { font-size: 13px; color: #94A3B8; }
    .sr-pill {
        font-size: 11px; font-weight: 700; letter-spacing: 0.3px;
        padding: 2px 9px; border-radius: 999px; text-transform: uppercase;
    }
    .sr-pill-avail { background: #E3FBF6; color: #0D9488; }
    .sr-pill-deep { background: #FEF3E2; color: #B45309; }
    .sr-pill-meeting { background: #F1F5F9; color: #475569; }
    .sr-bio { font-size: 14px; color: #475569; margin: 8px 0 6px; }
    .sr-meta { font-size: 12.5px; color: #94A3B8; }
    .sr-pin { color: #0D9488; font-weight: 700; }
    .sr-footer { text-align: center; font-size: 12px; color: #94A3B8; margin-top: 30px; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="sr-eyebrow">ASK YOUR QUESTION</div>', unsafe_allow_html=True)
st.markdown('<div class="sr-title">Find the right expert, two floors away.</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sr-lede">Describe what you\'re stuck on like you\'d ask a colleague. '
    "SkillRadar finds who can actually help &mdash; and how close they are right now.</div>",
    unsafe_allow_html=True,
)

# Session state so an example-chip click fills the textbox before the form renders
if "query_text" not in st.session_state:
    st.session_state.query_text = ""

st.write("**Try an example:**")
chip_cols = st.columns(len(EXAMPLES))
for col, (label, full_query) in zip(chip_cols, EXAMPLES.items()):
    if col.button(label, use_container_width=True):
        st.session_state.query_text = full_query

with st.form("search_form"):
    query = st.text_area(
        "What are you stuck on?",
        value=st.session_state.query_text,
        height=100,
        placeholder="e.g. I keep getting a crash loop back-off error in my Kubernetes cluster and Docker isn't building.",
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        name = st.text_input("Your name", value="Alice")
    with c2:
        building = st.selectbox("Your building", BUILDINGS, index=0)
    with c3:
        floor = st.selectbox("Your floor", FLOORS, index=2)

    submitted = st.form_submit_button("\U0001F50D Find an expert", use_container_width=True, type="primary")

if submitted and not query.strip():
    st.error("Please describe what you're stuck on.")
elif submitted:
    results, expanded_query = search(query, user_building=building, user_floor=int(floor), top_n=3)
    extra_terms = [t for t in expanded_query.split() if t.lower() not in query.lower()]

    st.markdown('<div class="sr-eyebrow" style="margin-top:28px;">TOP MATCHES</div>', unsafe_allow_html=True)
    st.caption(f'{len(results)} matches for "{query}"')

    if extra_terms:
        st.caption("Query expanded with: " + ", ".join(extra_terms[:8]))

    pill_class = {
        "Available": "sr-pill-avail",
        "Deep Work": "sr-pill-deep",
        "In Meeting": "sr-pill-meeting",
    }

    for i, r in enumerate(results):
        distance_label = describe_distance(r, building, int(floor))
        is_top = " sr-top" if i == 0 else ""
        sim_pct = min(int(r["similarity"] * 250), 100)
        prox_pct = int((1 / (1 + r["distance"])) * 100)

        st.markdown(
            f"""
            <div class="sr-card{is_top}">
              <div class="sr-name-row">
                <span class="sr-name">{i+1}. {r['name']}</span>
                <span class="sr-dept">{r['department']}</span>
                <span class="sr-pill {pill_class.get(r['status'], 'sr-pill-meeting')}">{r['status']}</span>
              </div>
              <p class="sr-bio">{r['bio']}</p>
              <div class="sr-meta">
                <span class="sr-pin">&#128205; {distance_label}</span>
                &nbsp;&middot;&nbsp; Desk {r['desk_number']}
                &nbsp;&middot;&nbsp; semantic match {sim_pct}% &nbsp;&middot;&nbsp; proximity {prox_pct}%
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander(f"Ping {r['name'].split()[0]}  \u2192"):
            message = draft_intro_message(name, query, r)
            st.markdown("**AI-drafted intro message:**")
            st.info(message)
            st.caption(
                "This is a prototype — no message is actually sent. "
                "Wire this up to a real Slack/Teams webhook to go live."
            )
            st.code(message, language=None)

else:
    st.info(
        "No search yet. Describe a real blocker above (or click an example) and "
        "SkillRadar will scan the mock employee directory for the closest, most relevant match."
    )

with st.expander("View the mock employee directory (20 people)"):
    st.dataframe(_load_employees(), use_container_width=True, hide_index=True)

st.markdown(
    '<div class="sr-footer">SkillRadar prototype &middot; matching runs via TF-IDF + cosine similarity '
    "over a 20-person mock directory &middot; no external API calls</div>",
    unsafe_allow_html=True,
)
