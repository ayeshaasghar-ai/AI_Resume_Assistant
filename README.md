# AI Resume Assistant 📄

**Make your resume match the opportunity.**

An AI-powered web app that reviews your resume, compares it with a job description, improves your bullet points, and drafts a tailored cover letter. Results are short, written in plain English, and easy to act on.

**Live app:** https://airesumeassistant-ai.streamlit.app/

**Level:** Beginner to intermediate · **Status:** Working MVP for personal and small-scale use

> The app runs on Streamlit's free tier and may be asleep after inactivity. Click **"Yes, get this app back up!"** and wait about a minute.

## Features

| Tool | What you get |
|------|--------------|
| **Resume Analysis** | A score out of 100, strengths, areas to improve, missing keywords, and the top 5 fixes |
| **Job Match** | Your match percentage for a job, the skills you have and lack, and suggested edits |
| **Bullet Improver** | Stronger versions of your bullet points, with a short reason for each change |
| **Cover Letter** | A tailored letter in your choice of tone: Formal, Professional, Friendly, or Bold |

Every result can be downloaded as a Markdown file.

## How to Use

1. In the sidebar, upload your resume as a **PDF** or paste the text.
2. Choose a tool: Resume Analysis, Job Match, Bullet Improver, or Cover Letter.
3. Add what the tool asks for (for example, a job description) and press the button.
4. Review the result and download it if you want to keep it.

## Tech Stack

- **Python** and **Streamlit** for the interface
- **Groq API** for AI (default model: `openai/gpt-oss-120b`)
- **pypdf** for reading PDF resumes

## Run Locally

```bash
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml` and add your [Groq API key](https://console.groq.com/keys):

```toml
GROQ_API_KEY = "your_groq_api_key_here"
```

Then start the app:

```bash
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Push `app.py`, `requirements.txt`, and `README.md` to a GitHub repository.
2. Sign in at [share.streamlit.io](https://share.streamlit.io) and choose **Create app**. Select your repository, the `main` branch, and `app.py`.
3. Under **Advanced settings → Secrets**, add `GROQ_API_KEY = "your_groq_api_key_here"`.
4. Click **Deploy**.

Never commit your API key to GitHub.

## Project Structure

```
ai-resume-assistant/
├── app.py             # the full application
├── requirements.txt   # dependencies
└── README.md          # project documentation
```

## Privacy

The app has no database and does not save your resume or results. Your text is processed in memory for the current session only. It is sent to the Groq API to generate the results, so consider removing sensitive details (such as ID numbers) before uploading.

## Limitations

- Works best with text-based PDFs (for example, exported from Word or Google Docs). Scanned, image-only PDFs cannot be read; paste the text instead.
- Scores and match percentages are AI estimates, not the output of a real hiring system.
- AI answers can vary between runs, so always review them before use.

## Disclaimer

This app offers general, AI-generated guidance and does not guarantee interviews or job offers. Make sure everything in your final resume and cover letter is accurate and true.

## Author

**Ayesha** · [GitHub](https://github.com/ayeshaasghar-ai)
