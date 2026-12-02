# OAuth-Authenticated Google ADK + CrewAI Chat Agent

A conversational multi-agent AI pipeline that connects **Google ADK (Agent Development Kit)**, **Google Cloud CLI (`gcloud`)**, and **CrewAI** using **OAuth 2.0 (Application Default Credentials / ADC)** — with **zero static API keys** and **no MCP servers**.

Every user question entered through Google ADK is automatically routed to a **two-agent CrewAI pipeline** (**Research Specialist** → **Executive Briefing Writer**) powered by **Gemini 3.8 Flash** on **Google Cloud Vertex AI**.

---

## Architecture & Request Flow

```text
User Prompt (Terminal via `adk run` or Browser via `adk web`)
   │
   ▼
Google ADK (`root_agent` — adk_crewai_oauth_agent)
   │  Always invokes `run_crewai_pipeline(topic)`
   ▼
CrewAI Multi-Agent Pipeline (authenticated via gcloud OAuth / ADC)
   ├── 1. Research Specialist      ──► Gathers structured bulleted facts & takeaways
   └── 2. Executive Briefing Writer ──► Synthesizes findings into a clear final summary
   │
   ▼
Google Cloud Vertex AI (`gemini-3.8-flash`, global endpoint)
   │  Verified via auto-refreshing OAuth Bearer token (no API key)
   ▼
Final Answer returned to Google ADK ──► User
```

---

## Components & Purpose

| Component | Purpose in This Project |
| :--- | :--- |
| **Google ADK (`google-adk`)** | Provides the conversational front-end agent (`root_agent`), built-in multi-turn session memory, tool orchestration, and ready-made interfaces (`adk run`, `adk web`, `adk api_server`). |
| **Google Cloud CLI (`gcloud`)** | Handles interactive browser OAuth sign-in, manages the active Google Cloud project, enables Vertex AI, and generates local Application Default Credentials (ADC). |
| **OAuth 2.0 / ADC (`application_default_credentials.json`)** | Replaces static API keys (`GEMINI_API_KEY`) with an auto-refreshing OAuth token stored by `gcloud`. Both ADK and CrewAI automatically pick up this token under the hood. |
| **Google Cloud Vertex AI (`aiplatform.googleapis.com`)** | Enterprise Google Cloud AI backend that hosts Gemini models and accepts OAuth/ADC authentication (billed to the linked GCP billing account / credits). |
| **Gemini 3.8 Flash (`gemini-3.8-flash`)** | Fast, cost-effective LLM used by both the ADK orchestrator and the CrewAI agents via Vertex AI's `global` endpoint. |
| **CrewAI (`crewai[google-genai]`)** | Runs the two-agent sequential workflow (**Research Specialist** → **Executive Briefing Writer**) that actually researches and writes the answer to every user question. |
| **Python 3.12 Virtual Environment (`.venv`) + `uv`** | Isolates project dependencies on Python 3.12 (required because CrewAI supports Python `>=3.10, <3.14`). |

---

## Project Structure

```text
my_oauth_chat_agent/
├── __init__.py       # Exports `agent` so the ADK CLI discovers this folder as an agent package
├── agent.py          # Defines the CrewAI pipeline (`run_crewai_pipeline`) and ADK `root_agent`
├── .env.example      # Template for required Vertex AI OAuth environment variables
├── .env              # Local environment config (git-ignored)
├── .gitignore        # Excludes .env, .adk/, __pycache__/, and virtual environments
└── README.md         # Project documentation
```

---

## Step-by-Step Guide: How This Project Was Built

### Step 1: Install & Initialize Google Cloud CLI (`gcloud`)
- **What:** Installed the Google Cloud SDK (Single User on Windows) and ran:
  ```powershell
  gcloud init
  ```
- **Why:** To authenticate via OAuth without API keys, `gcloud` manages your Google account login and binds your local environment to a Google Cloud project.

### Step 2: Generate OAuth Application Default Credentials (ADC)
- **What:**
  ```powershell
  gcloud auth application-default login
  ```
- **Why:** Signing into `gcloud` only authenticates CLI commands. Generating ADC saves a local OAuth credential file (`application_default_credentials.json`) that Python SDKs (`google-adk`, `google-genai`, and `crewai`) read and refresh automatically.

### Step 3: Link Billing & Enable Vertex AI
- **What:**
  ```powershell
  gcloud billing projects link <YOUR_GCP_PROJECT_ID> --billing-account=<YOUR_BILLING_ACCOUNT_ID>
  gcloud services enable aiplatform.googleapis.com --project=<YOUR_GCP_PROJECT_ID>
  gcloud auth application-default set-quota-project <YOUR_GCP_PROJECT_ID>
  ```
- **Why:** OAuth/ADC authentication routes Gemini calls through Google Cloud Vertex AI (`aiplatform.googleapis.com`), which requires the Vertex AI API to be enabled and a billing account (or Google Cloud credits) linked to the project.

### Step 4: Scaffold the Google ADK Agent Project
- **What:**
  ```powershell
  python -m google.adk.cli create my_oauth_chat_agent
  ```
  Selected:
  - **Model:** `gemini-3.8-flash`
  - **Backend:** `Vertex AI` (OAuth/ADC — no API key)
  - **Project ID:** `<YOUR_GCP_PROJECT_ID>`
  - **Region:** `global`
- **Why:** Generates the ADK package layout (`__init__.py`, `agent.py`, `.env`, `.gitignore`) with Vertex AI OAuth pre-configured.

### Step 5: Create a Python 3.12 Virtual Environment & Install Dependencies
- **What:** Installed `uv`, created a Python 3.12 virtual environment (`.venv`), and installed both Google ADK and CrewAI with native Google GenAI support:
  ```powershell
  pip install uv
  python -m uv venv .venv --python 3.12
  .\.venv\Scripts\Activate.ps1
  uv pip install google-adk "crewai[google-genai]"
  ```
- **Why:** CrewAI requires Python `<3.14` (e.g., Python 3.12). Installing `crewai[google-genai]` uses Google's native `google-genai` SDK so CrewAI inherits the exact same `gcloud` OAuth/ADC session as ADK without requiring an API key.

### Step 6: Wire CrewAI into Google ADK (`agent.py`)
- **What:**
  - Created `run_crewai_pipeline(topic: str) -> str` in `agent.py` with:
    - `LLM(model="gemini/gemini-3.8-flash", project=..., location=...)` (uses ADC OAuth, no `api_key`).
    - **Research Specialist** (`research_task`) to extract structured facts and takeaways.
    - **Executive Briefing Writer** (`summary_task`) to synthesize the findings into a polished response.
  - Configured ADK's `root_agent` (`adk_crewai_oauth_agent`) to **always** call `run_crewai_pipeline` for every user question and return CrewAI's output.
- **Why:** Ensures Google ADK serves as the OAuth-authenticated chat interface while CrewAI's multi-agent team handles every question end-to-end.

---

## Quick Start (Running Locally)

1. **Copy `.env.example` to `.env`** and fill in your Google Cloud Project ID:
   ```env
   GOOGLE_GENAI_USE_ENTERPRISE=1
   GOOGLE_CLOUD_PROJECT=your-gcp-project-id
   GOOGLE_CLOUD_LOCATION=global
   ```

2. **Authenticate with Google Cloud OAuth (once per machine):**
   ```powershell
   gcloud auth application-default login
   gcloud auth application-default set-quota-project your-gcp-project-id
   ```

3. **Activate the Python 3.12 virtual environment** (from the parent folder containing `my_oauth_chat_agent`):
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

4. **Run the agent:**
   - **Terminal CLI Chat:**
     ```powershell
     python -m google.adk.cli run my_oauth_chat_agent
     ```
   - **Browser Web UI (with session & trace inspection):**
     ```powershell
     python -m google.adk.cli web .
     ```
   - **Local REST API Server:**
     ```powershell
     python -m google.adk.cli api_server .
     ```

---

## How Authentication Works (No API Key)

1. Neither `.env` nor `agent.py` contains a `GEMINI_API_KEY`.
2. When you send a message, both Google ADK and CrewAI read your local `application_default_credentials.json` created by `gcloud`.
3. Google's auth library exchanges those credentials for a short-lived, auto-refreshing **OAuth Bearer token** and sends it to **Vertex AI**.
4. Token usage is metered against your linked Google Cloud billing account (using any available Google Cloud credits first).
