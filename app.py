import html
import json
import os
import re

import streamlit as st
from groq import Groq
from pypdf import PdfReader

# ------------------------------------------------------------------
# Page configuration
# ------------------------------------------------------------------
st.set_page_config(
    page_title="AI Resume Assistant",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

MODELS = {
    "openai/gpt-oss-120b": "GPT-OSS 120B · Best quality",
    "openai/gpt-oss-20b": "GPT-OSS 20B · Balanced",
    "llama-3.3-70b-versatile": "Llama 3.3 70B · Versatile",
    "llama-3.1-8b-instant": "Llama 3.1 8B · Fastest",
}

# Scoring model: (key, label, max points) — total is always 100
BREAKDOWN = [
    ("skills", "Skills", 40),
    ("experience", "Experience", 30),
    ("keywords", "Keywords", 15),
    ("education", "Education", 10),
    ("clarity", "Clarity", 5),
]

TEXT_SYSTEM_PROMPT = (
    "You are an expert career coach and ATS specialist. Write in a concise, "
    "professional tone. No emojis, no introductions, no closing remarks. "
    "Never invent experience, employers, tools, or metrics that the candidate has not "
    "provided. Respect the word limit given in each request."
)

JSON_SYSTEM_PROMPT = (
    "You are an expert career coach and ATS specialist. You respond with a single "
    "valid JSON object only: no markdown, no code fences, no commentary. "
    "Be strict, realistic and concise. Never invent experience, employers, tools, or "
    "metrics that the candidate has not provided."
)

REPORT_INSTRUCTIONS = """Compare the RESUME with the JOB DESCRIPTION and return ONLY a JSON object with exactly these keys:

{
  "assessment": "one sentence, max 25 words",
  "breakdown": {
    "skills":     {"score": integer 0-40, "note": "max 15 words"},
    "experience": {"score": integer 0-30, "note": "max 15 words"},
    "keywords":   {"score": integer 0-15, "note": "max 15 words"},
    "education":  {"score": integer 0-10, "note": "max 15 words"},
    "clarity":    {"score": integer 0-5,  "note": "max 15 words"}
  },
  "strengths": ["up to 4 items, each under 12 words"],
  "skills_to_highlight": ["up to 10 skills that are already in the resume AND relevant to the job"],
  "missing_keywords": [
    {"keyword": "term the job asks for but the resume does not clearly show", "priority": "High or Medium or Low", "reason": "max 12 words"}
  ],
  "improvements": [
    {"title": "max 8 words", "detail": "one sentence, max 25 words"}
  ],
  "bullet_rewrites": [
    {"original": "a real bullet point taken from the resume", "improved": "stronger version, max 25 words"}
  ],
  "checklist": ["short action item, max 12 words"]
}

Limits: missing_keywords up to 8 items, improvements 3 to 5 items, bullet_rewrites 3 to 4 items, checklist 5 to 7 items.
Rules: score honestly (a weak match should score low). Use only facts present in the resume. If a metric is missing in a rewritten bullet, use a placeholder such as [X%] instead of inventing a number."""

# ------------------------------------------------------------------
# Styling
# ------------------------------------------------------------------
st.markdown(
    """
    <style>
    #MainMenu, footer {visibility: hidden;}
    .block-container {padding-top: 2rem; max-width: 1200px;}

    .hero {
        padding: 1.8rem 2.2rem;
        border-radius: 16px;
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 60%, #2563eb 100%);
        color: #ffffff;
        margin-bottom: 1.4rem;
    }
    .hero h1 {margin: 0 0 .35rem 0; font-size: 2rem; font-weight: 700; color: #ffffff;}
    .hero p  {margin: 0; font-size: 1.02rem; color: #dbeafe; line-height: 1.5;}

    .step-title {font-weight: 600; font-size: 1rem; margin-bottom: .15rem;}
    .step-text  {opacity: .75; font-size: .92rem;}

    div.stButton > button[kind="primary"],
    div.stButton > button[data-testid="stBaseButton-primary"] {
        background: #2563eb; border: none; border-radius: 10px;
        font-weight: 600; padding: .55rem 1.4rem;
    }
    div.stButton > button[kind="primary"]:hover,
    div.stButton > button[data-testid="stBaseButton-primary"]:hover {background: #1d4ed8;}

    .stTabs [data-baseweb="tab"] {font-weight: 600;}
    .stTabs [aria-selected="true"] {color: #3b82f6;}
    .stTabs [data-baseweb="tab-highlight"] {background-color: #2563eb;}

    /* Match report */
    .sec-label {font-size: .8rem; letter-spacing: .06em; text-transform: uppercase; opacity: .7; margin-bottom: .3rem;}
    .score {font-size: 3.6rem; font-weight: 700; line-height: 1; margin: .2rem 0 .7rem 0;}
    .score span {font-size: 1.3rem; font-weight: 500; opacity: .6; margin-left: .25rem;}
    .bar {width: 100%; height: 8px; border-radius: 999px; background: rgba(128,128,128,.25); overflow: hidden;}
    .fill {height: 100%; border-radius: 999px; background: #2563eb;}
    .badge {display: block; padding: .6rem 1rem; border-radius: 10px; font-weight: 600; font-size: .95rem; margin-top: 1rem;}
    .badge.warn   {background: rgba(245,158,11,.14); color: #f59e0b; border: 1px solid rgba(245,158,11,.35);}
    .badge.good   {background: rgba(37,99,235,.14);  color: #3b82f6; border: 1px solid rgba(37,99,235,.35);}
    .badge.strong {background: rgba(34,197,94,.14);  color: #22c55e; border: 1px solid rgba(34,197,94,.35);}
    .metric-row {font-weight: 600; margin: 1.1rem 0 .4rem 0;}
    .note {opacity: .7; font-size: .88rem; margin-top: .4rem;}
    .chip {display: inline-block; padding: .25rem .75rem; margin: 0 .4rem .5rem 0; border-radius: 999px;
           font-size: .85rem; background: rgba(37,99,235,.12); border: 1px solid rgba(37,99,235,.3);}
    .kw {font-weight: 600; margin-top: 1.1rem;}
    .kw small {font-weight: 500; opacity: .75;}
    .dot {display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: .6rem;}
    .dot.high {background: #ef4444;} .dot.medium {background: #f59e0b;} .dot.low {background: #94a3b8;}
    .kw-reason {opacity: .7; font-size: .9rem; margin: .15rem 0 0 1.5rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

esc = html.escape


# ------------------------------------------------------------------
# Helpers: API, parsing, normalization
# ------------------------------------------------------------------
def get_api_key(manual_key: str = "") -> str:
    """Priority: Streamlit secrets -> environment variable -> manual input."""
    try:
        if "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY", "") or manual_key


def extract_pdf_text(uploaded_file) -> str:
    reader = PdfReader(uploaded_file)
    return "\n".join((page.extract_text() or "") for page in reader.pages).strip()


def ask_groq(system_prompt: str, user_prompt: str, temperature: float = 0.4,
             json_mode: bool = False) -> str:
    client = Groq(api_key=api_key)
    kwargs = dict(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=4096,
    )
    if json_mode:
        try:
            return client.chat.completions.create(
                response_format={"type": "json_object"}, **kwargs
            ).choices[0].message.content
        except Exception:
            pass  # fall back to a normal call; the JSON is parsed defensively below
    return client.chat.completions.create(**kwargs).choices[0].message.content


def parse_json(text: str) -> dict:
    text = re.sub(r"```(?:json)?", "", text or "").strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("No JSON object found in the model response.")
    return json.loads(text[start:end + 1])


def _int(value, lo: int, hi: int) -> int:
    try:
        return max(lo, min(hi, int(round(float(value)))))
    except Exception:
        return lo


def _strs(values, limit: int) -> list:
    if not isinstance(values, list):
        return []
    return [str(v).strip() for v in values if str(v).strip()][:limit]


def normalize_report(data: dict) -> dict:
    """Validate the model output and compute the total score from the breakdown."""
    raw_breakdown = data.get("breakdown") if isinstance(data.get("breakdown"), dict) else {}
    breakdown, total = [], 0
    for key, label, maximum in BREAKDOWN:
        item = raw_breakdown.get(key) if isinstance(raw_breakdown.get(key), dict) else {}
        points = _int(item.get("score", 0), 0, maximum)
        total += points
        breakdown.append(
            {"label": label, "score": points, "max": maximum, "note": str(item.get("note", "")).strip()}
        )

    keywords = []
    for k in (data.get("missing_keywords") or [])[:8]:
        if isinstance(k, dict) and str(k.get("keyword", "")).strip():
            priority = str(k.get("priority", "Medium")).strip().capitalize()
            if priority not in ("High", "Medium", "Low"):
                priority = "Medium"
            keywords.append(
                {"keyword": str(k["keyword"]).strip(), "priority": priority,
                 "reason": str(k.get("reason", "")).strip()}
            )

    improvements = []
    for i in (data.get("improvements") or [])[:5]:
        if isinstance(i, dict) and str(i.get("title", "")).strip():
            improvements.append({"title": str(i["title"]).strip(), "detail": str(i.get("detail", "")).strip()})

    rewrites = []
    for b in (data.get("bullet_rewrites") or [])[:4]:
        if isinstance(b, dict) and str(b.get("improved", "")).strip():
            rewrites.append({"original": str(b.get("original", "")).strip(), "improved": str(b["improved"]).strip()})

    if total < 60:
        status, css = "Needs improvement", "warn"
    elif total < 80:
        status, css = "Good match", "good"
    else:
        status, css = "Strong match", "strong"

    return {
        "score": total,
        "status": status,
        "status_css": css,
        "assessment": str(data.get("assessment", "")).strip(),
        "breakdown": breakdown,
        "strengths": _strs(data.get("strengths"), 4),
        "skills": _strs(data.get("skills_to_highlight"), 10),
        "missing_keywords": keywords,
        "improvements": improvements,
        "rewrites": rewrites,
        "checklist": _strs(data.get("checklist"), 7),
    }


def report_to_markdown(r: dict) -> str:
    out = [f"# Match Report: {r['score']}/100 ({r['status']})", "", r["assessment"], "", "## Breakdown"]
    out += [f"- **{b['label']}** {b['score']}/{b['max']}: {b['note']}" for b in r["breakdown"]]
    if r["strengths"]:
        out += ["", "## Strengths"] + [f"- {s}" for s in r["strengths"]]
    if r["skills"]:
        out += ["", "## Skills to highlight", ", ".join(r["skills"])]
    if r["missing_keywords"]:
        out += ["", "## Missing keywords"]
        out += [f"- **{k['keyword']}** ({k['priority']}): {k['reason']}" for k in r["missing_keywords"]]
    if r["improvements"]:
        out += ["", "## Highest-value changes"]
        out += [f"{i}. **{x['title']}**: {x['detail']}" for i, x in enumerate(r["improvements"], 1)]
    if r["rewrites"]:
        out += ["", "## Bullet rewrites"]
        for b in r["rewrites"]:
            out += [f"- Original: {b['original']}", f"  - Improved: {b['improved']}"]
    if r["checklist"]:
        out += ["", "## Checklist"] + [f"- [ ] {c}" for c in r["checklist"]]
    return "\n".join(out)


# ------------------------------------------------------------------
# Helpers: running tasks
# ------------------------------------------------------------------
def run_report(job_description: str):
    if not api_key:
        st.error("An API key is required. Please add your Groq API key in the sidebar.")
        return
    prompt = (
        REPORT_INSTRUCTIONS
        + f"\n\nRESUME:\n{resume_text[:12000]}\n\nJOB DESCRIPTION:\n{job_description[:8000]}"
    )
    try:
        with st.spinner("Analyzing your resume…"):
            raw = ask_groq(JSON_SYSTEM_PROMPT, prompt, temperature=0.2, json_mode=True)
            st.session_state["report"] = normalize_report(parse_json(raw))
            st.session_state["report_id"] = st.session_state.get("report_id", 0) + 1
    except (ValueError, json.JSONDecodeError):
        st.error("The AI response could not be read. Please try again.")
    except Exception as err:
        st.error("We couldn't complete the request. Please check your API key and try again.")
        with st.expander("Error details"):
            st.code(str(err))


def run_text_task(key: str, user_prompt: str, temperature: float = 0.6):
    if not api_key:
        st.error("An API key is required. Please add your Groq API key in the sidebar.")
        return
    try:
        with st.spinner("Generating your results…"):
            st.session_state[f"result_{key}"] = ask_groq(TEXT_SYSTEM_PROMPT, user_prompt, temperature)
    except Exception as err:
        st.error("We couldn't complete the request. Please check your API key and try again.")
        with st.expander("Error details"):
            st.code(str(err))


def render_text_result(key: str):
    output = st.session_state.get(f"result_{key}")
    if output:
        st.divider()
        st.markdown("#### Results")
        with st.container(border=True):
            st.markdown(output)
        st.download_button("Download as Markdown", output, file_name=f"{key}.md", key=f"download_{key}")
        st.caption("AI-generated content. Please review before using it in your application.")


# ------------------------------------------------------------------
# Helpers: match report UI
# ------------------------------------------------------------------
def bar_html(points: int, maximum: int) -> str:
    pct = int(points / maximum * 100) if maximum else 0
    return f'<div class="bar"><div class="fill" style="width:{pct}%"></div></div>'


def render_report(r: dict):
    st.markdown("#### 02 · Your match report")

    left, right = st.columns([1, 2], gap="large")
    with left:
        st.caption("Estimated job match")
        st.markdown(
            f'<div class="score">{r["score"]}<span>/100</span></div>'
            f'{bar_html(r["score"], 100)}'
            f'<div class="badge {r["status_css"]}">{esc(r["status"])}</div>',
            unsafe_allow_html=True,
        )
    with right:
        st.markdown("**Assessment**")
        st.write(r["assessment"] or "No assessment available.")
        st.caption("AI-generated estimate based on the supplied documents.")
        st.download_button(
            "Download report",
            report_to_markdown(r),
            file_name="match_report.md",
            key="download_report",
        )

    st.markdown("")
    t_overview, t_keywords, t_improve, t_rewrites, t_checklist = st.tabs(
        ["Overview", "Missing keywords", "Improvements", "Bullet rewrites", "Checklist"]
    )

    with t_overview:
        st.markdown("#### Match breakdown")
        for b in r["breakdown"]:
            st.markdown(
                f'<div class="metric-row">{esc(b["label"])} · {b["score"]}/{b["max"]}</div>'
                f'{bar_html(b["score"], b["max"])}'
                f'<div class="note">{esc(b["note"])}</div>',
                unsafe_allow_html=True,
            )
        if r["strengths"]:
            st.markdown("#### Your strengths")
            for item in r["strengths"]:
                st.markdown(f"- {item}")
        if r["skills"]:
            st.markdown("#### Skills to highlight")
            st.markdown(
                "".join(f'<span class="chip">{esc(s)}</span>' for s in r["skills"]),
                unsafe_allow_html=True,
            )

    with t_keywords:
        st.markdown("#### Relevant keywords not clearly shown")
        if not r["missing_keywords"]:
            st.caption("No major keyword gaps were found.")
        for k in r["missing_keywords"]:
            css = k["priority"].lower()
            st.markdown(
                f'<div class="kw"><span class="dot {css}"></span>{esc(k["keyword"])} '
                f'<small>· {esc(k["priority"])}</small></div>'
                f'<div class="kw-reason">{esc(k["reason"])}</div>',
                unsafe_allow_html=True,
            )

    with t_improve:
        st.markdown("#### Highest-value changes")
        if not r["improvements"]:
            st.caption("No improvements suggested.")
        for i, item in enumerate(r["improvements"], 1):
            with st.container(border=True):
                st.markdown(f"**{i}. {item['title']}**")
                st.write(item["detail"])

    with t_rewrites:
        st.markdown("#### Suggested bullet rewrites")
        st.caption("Replace any [X%] placeholder with your real numbers before using a rewrite.")
        if not r["rewrites"]:
            st.caption("No rewrites available.")
        for item in r["rewrites"]:
            with st.container(border=True):
                if item["original"]:
                    st.caption("Original")
                    st.write(item["original"])
                st.markdown("**Improved**")
                st.write(item["improved"])

    with t_checklist:
        st.markdown("#### Action checklist")
        rid = st.session_state.get("report_id", 0)
        done = 0
        for i, item in enumerate(r["checklist"]):
            if st.checkbox(item, key=f"chk_{rid}_{i}"):
                done += 1
        if r["checklist"]:
            st.caption(f"{done} of {len(r['checklist'])} completed")
        else:
            st.caption("No checklist items available.")


# ------------------------------------------------------------------
# Sidebar
# ------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 📄 AI Resume Assistant")
    st.caption("Analyze, optimize and tailor your resume.")
    st.divider()

    st.markdown("**Your resume**")
    uploaded = st.file_uploader("Upload a PDF", type=["pdf"])
    pasted = st.text_area(
        "Or paste your resume text",
        height=150,
        placeholder="Paste your resume content here…",
    )

    resume_text = ""
    if uploaded is not None:
        try:
            resume_text = extract_pdf_text(uploaded)
            if not resume_text:
                st.warning("No readable text found in this PDF. Try pasting the text instead.")
        except Exception:
            st.error("This PDF could not be read. Please try another file or paste the text.")
    elif pasted.strip():
        resume_text = pasted.strip()

    st.divider()

    manual_key = ""
    if not get_api_key():
        manual_key = st.text_input(
            "Groq API key",
            type="password",
            help="Create a free key at console.groq.com/keys",
        )

    with st.expander("Settings"):
        model = st.selectbox(
            "AI model",
            options=list(MODELS.keys()),
            format_func=lambda m: MODELS[m],
        )

api_key = get_api_key(manual_key)

# ------------------------------------------------------------------
# Header
# ------------------------------------------------------------------
st.markdown(
    """
    <div class="hero">
        <h1>AI Resume Assistant</h1>
        <p>See how well your resume matches a job, find the keywords you are missing,
        and get clear, prioritized fixes in seconds.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

c1, c2 = st.columns(2)
with c1:
    with st.container(border=True):
        st.metric("Resume status", "Ready" if resume_text else "Not added")
with c2:
    with st.container(border=True):
        st.metric("Word count", f"{len(resume_text.split()):,}" if resume_text else "—")

if not resume_text:
    st.markdown("")
    with st.container(border=True):
        st.markdown("#### Getting started")
        s1, s2, s3 = st.columns(3)
        s1.markdown(
            '<div class="step-title">1 · Add your resume</div>'
            '<div class="step-text">Upload a PDF or paste your resume text in the sidebar.</div>',
            unsafe_allow_html=True,
        )
        s2.markdown(
            '<div class="step-title">2 · Add a job description</div>'
            '<div class="step-text">Paste the job posting you want to apply for.</div>',
            unsafe_allow_html=True,
        )
        s3.markdown(
            '<div class="step-title">3 · Review your report</div>'
            '<div class="step-text">See your score, missing keywords and the fixes that matter most.</div>',
            unsafe_allow_html=True,
        )

with st.expander("Preview extracted resume text", expanded=False):
    if resume_text:
        st.text(resume_text[:6000] + ("…" if len(resume_text) > 6000 else ""))
    else:
        st.caption("No resume added yet.")

st.markdown("")

# ------------------------------------------------------------------
# Main tools
# ------------------------------------------------------------------
tab_match, tab_cover = st.tabs(["📊 Match Report", "💌 Cover Letter"])

with tab_match:
    st.markdown("#### 01 · Job description")
    st.caption("Paste the full job posting to compare against your resume.")
    jd = st.text_area(
        "Job description",
        height=220,
        placeholder="Paste the full job description here…",
        key="jd_match",
        label_visibility="collapsed",
    )
    if st.button("Generate match report", type="primary", key="btn_report"):
        if not resume_text:
            st.warning("Please add your resume in the sidebar first.")
        elif not jd.strip():
            st.warning("Please paste a job description.")
        else:
            run_report(jd)

    if st.session_state.get("report"):
        st.divider()
        render_report(st.session_state["report"])

with tab_cover:
    st.markdown("##### Generate a tailored cover letter")
    st.caption("Built only from the facts in your resume.")
    col_a, col_b = st.columns(2)
    company = col_a.text_input("Company name", key="company")
    role = col_b.text_input("Role", key="role")
    tone = st.select_slider(
        "Tone",
        options=["Formal", "Professional", "Friendly", "Bold"],
        value="Professional",
    )
    jd2 = st.text_area(
        "Job description (optional)",
        height=150,
        placeholder="Paste the job description for a more targeted letter…",
        key="jd_cover",
    )
    if st.button("Generate cover letter", type="primary", key="btn_cover"):
        if not resume_text:
            st.warning("Please add your resume in the sidebar first.")
        elif not company.strip() or not role.strip():
            st.warning("Please enter both the company name and the role.")
        else:
            run_text_task(
                "cover_letter",
                f"Write a {tone.lower()} cover letter of 150 to 200 words, in 3 short "
                f"paragraphs, for the role '{role}' at '{company}', based on this resume. "
                "Use only facts from the resume. Output the letter only, with no "
                f"commentary.\n\nRESUME:\n{resume_text}\n\n"
                f"JOB DESCRIPTION:\n{jd2 or 'Not provided'}",
                temperature=0.7,
            )
    render_text_result("cover_letter")
