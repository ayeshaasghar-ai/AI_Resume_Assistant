import os
import streamlit as st
from groq import Groq
from pypdf import PdfReader

# ---------- Page config ----------
st.set_page_config(
    page_title="AI Resume Assistant",
    page_icon="📄",
    layout="wide",
)

# ---------- Custom CSS ----------
st.markdown(
    """
    <style>
    .hero {
        padding: 2rem 2.2rem;
        border-radius: 20px;
        background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
        color: white;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 30px rgba(37, 117, 252, 0.25);
    }
    .hero h1 { margin: 0; font-size: 2.3rem; }
    .hero p  { margin: .4rem 0 0 0; opacity: .92; font-size: 1.05rem; }
    .result-card {
        padding: 1.2rem 1.5rem;
        border-radius: 16px;
        border: 1px solid rgba(128, 128, 128, 0.25);
        background: rgba(128, 128, 128, 0.06);
    }
    div.stButton > button {
        background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
        color: white;
        border: none;
        border-radius: 12px;
        padding: .6rem 1.4rem;
        font-weight: 600;
        transition: transform .15s ease, box-shadow .15s ease;
    }
    div.stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 18px rgba(37, 117, 252, 0.35);
        color: white;
    }
    footer {visibility: hidden;}
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero">
        <h1>📄 AI Resume Assistant</h1>
        <p>Resume analyze karo, job description se match karo, bullets improve karo aur cover letter banao — powered by Groq ⚡</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# ---------- Helpers ----------
def get_api_key(sidebar_key: str = "") -> str:
    """Priority: Streamlit secrets -> env var -> sidebar input."""
    try:
        if "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:
        pass
    return os.getenv("GROQ_API_KEY", "") or sidebar_key


def extract_pdf_text(uploaded_file) -> str:
    reader = PdfReader(uploaded_file)
    return "\n".join((page.extract_text() or "") for page in reader.pages).strip()


def ask_groq(api_key: str, model: str, system_prompt: str, user_prompt: str,
             temperature: float = 0.4) -> str:
    client = Groq(api_key=api_key)
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=4096,
    )
    return response.choices[0].message.content


def run_task(system_prompt: str, user_prompt: str, temperature: float = 0.4):
    if not api_key:
        st.error("Groq API key missing hai. Sidebar mein key daalo ya secrets set karo.")
        return
    try:
        with st.spinner("AI soch raha hai... 🤔"):
            output = ask_groq(api_key, model, system_prompt, user_prompt, temperature)
        st.markdown('<div class="result-card">', unsafe_allow_html=True)
        st.markdown(output)
        st.markdown("</div>", unsafe_allow_html=True)
        st.download_button("⬇️ Download result", output, file_name="result.md")
    except Exception as e:
        st.error(f"Error aaya: {e}")


# ---------- Sidebar ----------
with st.sidebar:
    st.header("⚙️ Settings")
    if get_api_key():
        sidebar_key = ""
        st.success("API key secrets se load ho gayi 🔐")
    else:
        sidebar_key = st.text_input("Groq API Key", type="password",
                                    help="console.groq.com/keys se free key banao")
    model = st.selectbox(
        "Model",
        ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "llama-3.3-70b-versatile", "llama-3.1-8b-instant"],
        help="gpt-oss-120b sabse powerful hai. 20b aur 8b zyada fast hain.",
    )
    st.divider()
    st.subheader("📥 Resume")
    uploaded = st.file_uploader("PDF upload karo", type=["pdf"])
    pasted = st.text_area("Ya resume text paste karo", height=180)

    resume_text = ""
    if uploaded is not None:
        try:
            resume_text = extract_pdf_text(uploaded)
        except Exception as e:
            st.error(f"PDF read nahi hui: {e}")
    elif pasted.strip():
        resume_text = pasted.strip()

    if resume_text:
        st.success(f"Resume loaded ✅ ({len(resume_text.split())} words)")

api_key = get_api_key(sidebar_key)

SYSTEM = (
    "You are an expert career coach, ATS specialist and professional resume writer. "
    "Be specific, honest and actionable. Use clean Markdown formatting. "
    "Never invent experience the candidate does not have."
)

# ---------- Tabs ----------
tab1, tab2, tab3, tab4 = st.tabs(
    ["📊 Resume Analysis", "🎯 Job Match", "✍️ Bullet Improver", "💌 Cover Letter"]
)

with tab1:
    st.subheader("Resume ka full review")
    target_role = st.text_input("Target role (optional)", placeholder="e.g. Machine Learning Engineer")
    if st.button("Analyze Resume", key="analyze"):
        if not resume_text:
            st.warning("Pehle sidebar se resume upload ya paste karo.")
        else:
            run_task(
                SYSTEM,
                f"Analyze this resume{' for the role: ' + target_role if target_role else ''}.\n\n"
                "Give: 1) Overall score out of 100, 2) Top strengths, 3) Weaknesses, "
                "4) Missing keywords, 5) Formatting/ATS issues, 6) Top 5 priority fixes.\n\n"
                f"RESUME:\n{resume_text}",
            )

with tab2:
    st.subheader("Resume vs Job Description")
    jd = st.text_area("Job Description paste karo", height=220, key="jd_match")
    if st.button("Check Match", key="match"):
        if not resume_text or not jd.strip():
            st.warning("Resume aur Job Description dono chahiye.")
        else:
            run_task(
                SYSTEM,
                "Compare the resume with the job description. Give: match percentage, "
                "matching skills, missing skills/keywords, and specific edits to improve "
                f"the match.\n\nRESUME:\n{resume_text}\n\nJOB DESCRIPTION:\n{jd}",
            )

with tab3:
    st.subheader("Weak bullets ko strong banao")
    bullets = st.text_area(
        "Apne resume bullets paste karo (ek line = ek bullet)", height=200,
        placeholder="Worked on a fraud detection project...",
    )
    if st.button("Improve Bullets", key="bullets"):
        if not bullets.strip():
            st.warning("Kuch bullets paste karo.")
        else:
            run_task(
                SYSTEM,
                "Rewrite each bullet using strong action verbs and measurable impact "
                "(STAR/XYZ style). Show Original -> Improved for each. If a metric is "
                "missing, use a [placeholder] instead of inventing numbers.\n\n"
                f"BULLETS:\n{bullets}",
                temperature=0.6,
            )

with tab4:
    st.subheader("Tailored cover letter")
    col1, col2 = st.columns(2)
    company = col1.text_input("Company name")
    role = col2.text_input("Role")
    tone = st.select_slider("Tone", ["Formal", "Professional", "Friendly", "Bold"], value="Professional")
    jd2 = st.text_area("Job Description (optional)", height=160, key="jd_cover")
    if st.button("Generate Cover Letter", key="cover"):
        if not resume_text or not company or not role:
            st.warning("Resume, company aur role zaroori hain.")
        else:
            run_task(
                SYSTEM,
                f"Write a {tone.lower()} cover letter (max 300 words) for the role '{role}' "
                f"at '{company}', based on this resume. Use only facts from the resume.\n\n"
                f"RESUME:\n{resume_text}\n\nJOB DESCRIPTION:\n{jd2 or 'Not provided'}",
                temperature=0.7,
            )

st.caption("Made with ❤️ using Streamlit + Groq")
