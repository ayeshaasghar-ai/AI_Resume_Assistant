import os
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

SYSTEM_PROMPT = (
    "You are a friendly career coach and ATS expert. Explain everything in simple, "
    "plain English that a student can understand instantly. Be clear and reasonably "
    "detailed: each point should be one or two short sentences that say what the "
    "issue is and what to do about it. Use Markdown ### headings for section titles and bullet points under them. "
    "Never use other heading levels. No tables, no emojis, no introductions, no closing remarks, and no jargon. Never invent "
    "experience, employers, tools, or metrics that the candidate has not provided. "
    "Respect the word limit given in the request."
)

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
    .hero h1 {
        margin: 0 0 .55rem 0;
        font-size: clamp(1.6rem, 4.2vw, 2.5rem);
        font-weight: 800;
        letter-spacing: .12em;
        text-transform: uppercase;
        color: #ffffff;
    }
    .hero-tag {
        font-size: clamp(1.05rem, 2.4vw, 1.4rem);
        font-weight: 400;
        color: #dbeafe;
        letter-spacing: .01em;
    }
    .hero-tag span {
        color: #ffffff;
        font-weight: 700;
        background: linear-gradient(transparent 62%, rgba(96, 165, 250, .55) 62%);
        padding: 0 .15rem;
    }

    .step-title {font-weight: 600; font-size: 1rem; margin-bottom: .15rem;}
    .step-text  {opacity: .75; font-size: .92rem;}

    div.stButton > button[kind="primary"],
    div.stButton > button[data-testid="stBaseButton-primary"] {
        background: #2563eb;
        border: none;
        border-radius: 10px;
        font-weight: 600;
        padding: .55rem 1.4rem;
    }
    div.stButton > button[kind="primary"]:hover,
    div.stButton > button[data-testid="stBaseButton-primary"]:hover {
        background: #1d4ed8;
    }
    .stTabs [data-baseweb="tab"] {font-weight: 600;}

    /* Prominent section headings inside results */
    .block-container h3 {
        font-size: 1.15rem !important;
        font-weight: 700 !important;
        color: #3b82f6;
        margin: 1.4rem 0 .5rem 0 !important;
        padding: .45rem .9rem !important;
        border-left: 4px solid #2563eb;
        background: rgba(37, 99, 235, .09);
        border-radius: 0 10px 10px 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ------------------------------------------------------------------
# Helpers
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


def ask_groq(api_key: str, model: str, user_prompt: str, temperature: float) -> str:
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=4096,
    )
    return response.choices[0].message.content


def run_task(key: str, user_prompt: str, temperature: float = 0.4):
    """Call the model and store the result so it survives app reruns."""
    if not api_key:
        st.error("An API key is required. Please add your Groq API key in the sidebar.")
        return
    try:
        with st.spinner("Generating your results…"):
            st.session_state[f"result_{key}"] = ask_groq(api_key, model, user_prompt, temperature)
    except Exception as e:
        st.error("We couldn't complete the request. Please check your API key and try again.")
        with st.expander("Error details"):
            st.code(str(e))


def render_result(key: str):
    output = st.session_state.get(f"result_{key}")
    if output:
        st.divider()
        st.markdown("#### Results")
        with st.container(border=True):
            st.markdown(output)
        st.download_button(
            "Download as Markdown",
            output,
            file_name=f"{key}.md",
            key=f"download_{key}",
        )
        st.caption("AI-generated suggestions. Please review before using them in your application.")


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
        <div class="hero-tag">Make your resume <span>match the opportunity</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Status overview
c1, c2 = st.columns(2)
with c1:
    with st.container(border=True):
        st.metric("Resume status", "Ready" if resume_text else "Not added")
with c2:
    with st.container(border=True):
        st.metric("Word count", f"{len(resume_text.split()):,}" if resume_text else "—")

# Getting started (only until a resume is added)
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
            '<div class="step-title">2 · Choose a tool</div>'
            '<div class="step-text">Pick Analysis, Job Match, Bullet Improver or Cover Letter.</div>',
            unsafe_allow_html=True,
        )
        s3.markdown(
            '<div class="step-title">3 · Review the results</div>'
            '<div class="step-text">Read the feedback and download it as a Markdown file.</div>',
            unsafe_allow_html=True,
        )

with st.expander("Preview extracted resume text", expanded=False):
    if resume_text:
        st.text(resume_text[:6000] + ("…" if len(resume_text) > 6000 else ""))
    else:
        st.caption("No resume added yet.")

st.markdown("")

# ------------------------------------------------------------------
# Tools
# ------------------------------------------------------------------
tab1, tab2, tab3, tab4 = st.tabs(
    ["📊 Resume Analysis", "🎯 Job Match", "✍️ Bullet Improver", "💌 Cover Letter"]
)

# --- Resume Analysis ---
with tab1:
    st.markdown("##### Get a complete review of your resume")
    st.caption("Get a score, what is working, and the fixes that matter most.")
    target_role = st.text_input(
        "Target role (optional)",
        placeholder="e.g. Machine Learning Engineer",
        key="target_role",
    )
    if st.button("Analyze resume", type="primary", key="btn_analyze"):
        if not resume_text:
            st.warning("Please add your resume in the sidebar first.")
        else:
            role_line = f" for the role: {target_role}" if target_role else ""
            run_task(
                "analysis",
                f"Review this resume{role_line}. Aim for 250 to 300 words in total, in simple words.\n\n"
                "Use exactly this structure. Each section title is a Markdown heading "
                "(### Title) on its own line, followed by its content:\n"
                "### Score: X/100 (then a 2-sentence summary)\n"
                "### What's good (4 bullets, each one short sentence)\n"
                "### What to improve (4 bullets, each saying the problem and why it matters)\n"
                "### Keywords to add (one comma-separated line, up to 10 items)\n"
                "### Formatting and ATS (2 or 3 bullets)\n"
                "### Top 5 fixes (5 numbered actions, each 1 or 2 short sentences saying exactly what to do)\n"
                "Write only the section titles inside the headings, not the text in brackets.\n\n"
                f"RESUME:\n{resume_text}",
            )
    render_result("analysis")

# --- Job Match ---
with tab2:
    st.markdown("##### Compare your resume with a job description")
    st.caption("See your match percentage, the gaps, and what to change.")
    jd = st.text_area(
        "Job description",
        height=220,
        placeholder="Paste the full job description here…",
        key="jd_match",
    )
    if st.button("Check match", type="primary", key="btn_match"):
        if not resume_text:
            st.warning("Please add your resume in the sidebar first.")
        elif not jd.strip():
            st.warning("Please paste a job description.")
        else:
            run_task(
                "job_match",
                "Compare the resume with the job description. Aim for 230 to 280 words in "
                "total, in simple words.\n\n"
                "Use exactly this structure. Each section title is a Markdown heading "
                "(### Title) on its own line, followed by its content:\n"
                "### Match: X% (then a 2-sentence summary)\n"
                "### Skills you already have (one comma-separated line, up to 8 items)\n"
                "### Skills you are missing (one comma-separated line, up to 8 items)\n"
                "### Gaps explained (3 bullets, each saying why the gap matters for this job)\n"
                "### Suggested edits (4 numbered actions, each 1 or 2 short sentences saying exactly what to change)\n"
                "Write only the section titles inside the headings, not the text in brackets.\n\n"
                f"RESUME:\n{resume_text}\n\nJOB DESCRIPTION:\n{jd}",
            )
    render_result("job_match")

# --- Bullet Improver ---
with tab3:
    st.markdown("##### Turn weak bullet points into high-impact statements")
    st.caption("Enter one bullet per line. Each comes back rewritten, with a short reason.")
    bullets = st.text_area(
        "Resume bullet points",
        height=200,
        placeholder="Worked on a fraud detection project\nHelped the team with data cleaning",
        key="bullets_input",
    )
    if st.button("Improve bullets", type="primary", key="btn_bullets"):
        if not bullets.strip():
            st.warning("Please enter at least one bullet point.")
        else:
            run_task(
                "bullets",
                "Rewrite each bullet point with a strong action verb and clear impact, in "
                "simple words. For each bullet use exactly this structure:\n"
                "### Bullet N (N = 1, 2, 3 and so on)\n"
                "**Original:** the bullet as given\n"
                "**Improved:** the rewritten bullet, under 30 words\n"
                "**Why it is better:** one short sentence\n"
                "If a metric is missing, use a placeholder like [X%] instead of "
                "inventing numbers.\n\n"
                f"BULLETS:\n{bullets}",
                temperature=0.6,
            )
    render_result("bullets")

# --- Cover Letter ---
with tab4:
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
            run_task(
                "cover_letter",
                f"Write a {tone.lower()} cover letter of 200 to 250 words, in 3 or 4 short "
                f"paragraphs and simple language, for the role '{role}' at '{company}', "
                "based on this resume. Use only facts from the resume. Output the letter "
                f"only, with no commentary.\n\nRESUME:\n{resume_text}\n\n"
                f"JOB DESCRIPTION:\n{jd2 or 'Not provided'}",
                temperature=0.7,
            )
    render_result("cover_letter")
