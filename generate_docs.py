"""
Generate two Word documents for APEX:
  1. APEX_Deployment_Guide.docx  — step-by-step Cloud deployment
  2. APEX_Code_Explanation.docx  — full code walkthrough for interviews
"""

from docx import Document
from docx.shared import Pt, RGBColor, Inches, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


# ── Helpers ──────────────────────────────────────────────────────

def set_heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    h.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = h.runs[0] if h.runs else h.add_run()
    run.font.color.rgb = RGBColor(0x1E, 0x40, 0xAF) if level == 1 else RGBColor(0x1D, 0x4E, 0xD8)
    return h


def add_para(doc, text, bold=False, italic=False, size=11, color=None, indent=False):
    p = doc.add_paragraph()
    if indent:
        p.paragraph_format.left_indent = Inches(0.3)
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    return p


def add_code_block(doc, code):
    """Add a styled code block paragraph."""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.3)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    # Light grey background via shading
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), 'F1F5F9')
    pPr.append(shd)
    run = p.add_run(code)
    run.font.name = 'Courier New'
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
    return p


def add_bullet(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style='List Bullet')
    if bold_prefix:
        run = p.add_run(bold_prefix)
        run.bold = True
        run.font.size = Pt(10.5)
        p.add_run(text).font.size = Pt(10.5)
    else:
        run = p.add_run(text)
        run.font.size = Pt(10.5)
    return p


def add_numbered(doc, text, bold_prefix=None):
    p = doc.add_paragraph(style='List Number')
    if bold_prefix:
        run = p.add_run(bold_prefix)
        run.bold = True
        run.font.size = Pt(10.5)
        p.add_run(text).font.size = Pt(10.5)
    else:
        run = p.add_run(text)
        run.font.size = Pt(10.5)
    return p


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = 'Light Grid Accent 1'
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
        hdr[i].paragraphs[0].runs[0].bold = True
        hdr[i].paragraphs[0].runs[0].font.size = Pt(10)
    for row_data in rows:
        row = table.add_row().cells
        for i, val in enumerate(row_data):
            row[i].text = val
            row[i].paragraphs[0].runs[0].font.size = Pt(9.5)
    return table


def add_divider(doc):
    doc.add_paragraph("─" * 80)


def page_break(doc):
    doc.add_page_break()


# ════════════════════════════════════════════════════════════════════
#  DOCUMENT 1 — DEPLOYMENT GUIDE
# ════════════════════════════════════════════════════════════════════

def build_deployment_doc():
    doc = Document()

    # Page margins
    section = doc.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    # ── Title Page ───────────────────────────────────────────────
    title = doc.add_heading("APEX — Deployment Guide", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.runs[0].font.color.rgb = RGBColor(0x1E, 0x40, 0xAF)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub.add_run("Complete Step-by-Step Guide: Google Cloud Console → Cloud Run")
    r.font.size = Pt(13)
    r.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
    r.italic = True

    doc.add_paragraph()
    add_table(doc,
        ["Service", "Purpose", "Cost"],
        [
            ["Gemini 2.5 Flash",     "AI brain for all agents",        "FREE (AI Studio)"],
            ["Google Cloud Run",     "Backend deployment",              "FREE tier"],
            ["Firebase Hosting",     "Frontend deployment",             "FREE Spark plan"],
            ["Cloud Firestore",      "Database",                        "FREE Spark plan"],
            ["Firebase Auth",        "User authentication",             "FREE Spark plan"],
            ["Cloud Build",          "CI/CD pipeline",                  "FREE (120 min/day)"],
            ["Google Calendar API",  "Schedule management",             "FREE"],
            ["Gmail API",            "Commitment extraction",           "FREE"],
            ["Google Tasks API",     "Task sync",                       "FREE"],
            ["Open-Meteo",           "Weather forecasts",               "FREE (no key)"],
            ["OSRM + Nominatim",     "Travel time calculation",         "FREE (no key)"],
        ]
    )

    page_break(doc)

    # ── Phase 1 ──────────────────────────────────────────────────
    set_heading(doc, "Phase 1 — Create Your Google Cloud Project")
    add_numbered(doc, "Go to ", "Step 1: ")
    add_code_block(doc, "https://console.cloud.google.com")
    add_numbered(doc, 'Click the project dropdown at the top of the page → click "New Project"', "Step 2: ")
    add_numbered(doc, "Fill in:\n  • Project name: apex-project\n  • Click Create", "Step 3: ")
    add_numbered(doc, "Wait ~30 seconds for the project to be created, then select apex-project from the project dropdown", "Step 4: ")

    # ── Phase 2 ──────────────────────────────────────────────────
    doc.add_paragraph()
    set_heading(doc, "Phase 2 — Enable Billing")
    add_para(doc, "[WARN]️  Billing is required for Cloud Run, but the free tier fully covers this project. You will NOT be charged for normal hackathon/demo usage.", italic=True, color=RGBColor(0xB4, 0x5A, 0x09))
    add_numbered(doc, "Left sidebar → Billing → Link a billing account → Add your card", "Step 5: ")
    add_para(doc, "Free tier includes: 2 million Cloud Run requests/month, 120 Cloud Build minutes/day, 1GB Firestore storage.", indent=True)

    # ── Phase 3 ──────────────────────────────────────────────────
    doc.add_paragraph()
    set_heading(doc, "Phase 3 — Enable All Required APIs")
    add_numbered(doc, "Click the Cloud Shell button (the terminal icon >_ ) in the top-right of the console", "Step 6: ")
    add_numbered(doc, "In Cloud Shell, run this single command:", "Step 7: ")
    add_code_block(doc,
        "gcloud services enable \\\n"
        "  run.googleapis.com \\\n"
        "  cloudbuild.googleapis.com \\\n"
        "  containerregistry.googleapis.com \\\n"
        "  firestore.googleapis.com \\\n"
        "  firebase.googleapis.com \\\n"
        "  secretmanager.googleapis.com \\\n"
        "  calendar-json.googleapis.com \\\n"
        "  gmail.googleapis.com \\\n"
        "  tasks.googleapis.com \\\n"
        "  --project=$(gcloud config get-value project)"
    )
    add_para(doc, "Wait approximately 2 minutes for all APIs to enable.", indent=True, italic=True)

    # ── Phase 4 ──────────────────────────────────────────────────
    doc.add_paragraph()
    set_heading(doc, "Phase 4 — Get Your Free Gemini API Key")
    add_numbered(doc, "Open a new browser tab and go to https://aistudio.google.com", "Step 8: ")
    add_numbered(doc, 'Click "Get API Key" → "Create API key" → Select your apex-project', "Step 9: ")
    add_numbered(doc, "Copy the generated key and save it — you will need it in Phase 8", "Step 10: ")

    # ── Phase 5 ──────────────────────────────────────────────────
    doc.add_paragraph()
    set_heading(doc, "Phase 5 — Set Up Firebase (Free Spark Plan)")
    add_numbered(doc, "Open a new tab → go to https://console.firebase.google.com", "Step 11: ")
    add_numbered(doc, 'Click "Add project" → Select your existing apex-project → Click Continue', "Step 12: ")
    add_numbered(doc, 'Disable Google Analytics (optional) → Click "Add Firebase"', "Step 13: ")

    set_heading(doc, "Enable Firestore Database", level=2)
    add_numbered(doc, "In Firebase Console → Left menu → Build → Firestore Database", "Step 14: ")
    add_numbered(doc, 'Click "Create database" → Select "Start in production mode" → Choose location: us-central → Click Enable', "Step 15: ")

    set_heading(doc, "Enable Firebase Authentication", level=2)
    add_numbered(doc, 'Left menu → Build → Authentication → "Get started"', "Step 16: ")
    add_numbered(doc, "Click Google provider → Toggle Enable → Add your email as support email → Save", "Step 17: ")

    set_heading(doc, "Download Service Account Key", level=2)
    add_numbered(doc, "Click the ⚙️ gear icon → Project settings → Service accounts tab", "Step 18: ")
    add_numbered(doc, 'Click "Generate new private key" → "Generate key"', "Step 19: ")
    add_numbered(doc, "A JSON file will download. Rename it to: firebase-service-account.json and keep it safe", "Step 20: ")

    # ── Phase 6 ──────────────────────────────────────────────────
    page_break(doc)
    set_heading(doc, "Phase 6 — Set Up Google OAuth (Calendar, Gmail, Tasks)")
    add_numbered(doc, "Return to https://console.cloud.google.com", "Step 21: ")
    add_numbered(doc, "Left menu → APIs & Services → OAuth consent screen", "Step 22: ")
    add_numbered(doc, "Select External → Click Create", "Step 23: ")
    add_numbered(doc, "Fill in:\n  • App name: APEX\n  • User support email: your email\n  • Developer contact: your email\n  • Click Save and Continue", "Step 24: ")
    add_numbered(doc, "On Scopes page → Click 'Add or Remove Scopes' → Add these three scopes:\n"
                      "  • https://www.googleapis.com/auth/calendar\n"
                      "  • https://www.googleapis.com/auth/gmail.readonly\n"
                      "  • https://www.googleapis.com/auth/tasks\n"
                      "  Click Update → Save and Continue", "Step 25: ")
    add_numbered(doc, "On Test users page → Add your Gmail address → Save and Continue", "Step 26: ")

    set_heading(doc, "Create OAuth Client ID", level=2)
    add_numbered(doc, "Left menu → APIs & Services → Credentials", "Step 27: ")
    add_numbered(doc, 'Click "+ Create Credentials" → OAuth client ID', "Step 28: ")
    add_numbered(doc, "Fill in:\n  • Application type: Web application\n  • Name: APEX Web Client\n"
                      "  • Authorized redirect URIs → Add:\n"
                      "    - http://localhost:8000/auth/google/callback\n"
                      "    - https://YOUR-CLOUD-RUN-URL/auth/google/callback (add after Step 45)", "Step 29: ")
    add_numbered(doc, "Click Create → Copy the Client ID and Client Secret — save both", "Step 30: ")

    # ── Phase 7 ──────────────────────────────────────────────────
    doc.add_paragraph()
    set_heading(doc, "Phase 7 — Upload Your Code to Cloud Shell")
    add_numbered(doc, "Return to Cloud Shell (click the >_ icon in GCP Console)", "Step 31: ")
    add_numbered(doc, "Upload your code using one of these options:", "Step 32: ")
    add_para(doc, "Option A — Cloud Shell Editor:", bold=True, indent=True)
    add_para(doc, "Click pencil icon → Open Editor → File → Upload Files → select APEX folder", indent=True)
    add_para(doc, "Option B — GitHub (recommended):", bold=True, indent=True)
    add_code_block(doc, "git clone https://github.com/YOUR_USERNAME/apex.git && cd apex")
    add_para(doc, "Option C — Zip upload:", bold=True, indent=True)
    add_code_block(doc, "# Click ⋮ in Cloud Shell → Upload → select APEX.zip\nunzip APEX.zip && cd APEX")

    # ── Phase 8 ──────────────────────────────────────────────────
    page_break(doc)
    set_heading(doc, "Phase 8 — Store Secrets in Secret Manager")
    add_numbered(doc, "In Cloud Shell, run these commands (replace values with your actual keys):", "Step 33: ")
    add_code_block(doc,
        "PROJECT_ID=$(gcloud config get-value project)\n\n"
        "# Helper to create secrets\n"
        "create_secret() {\n"
        "  echo -n \"$2\" | gcloud secrets create \"$1\" --data-file=- \\\n"
        "    --project=$PROJECT_ID 2>/dev/null || \\\n"
        "  echo -n \"$2\" | gcloud secrets versions add \"$1\" \\\n"
        "    --data-file=- --project=$PROJECT_ID\n"
        "}\n\n"
        "create_secret \"GEMINI_API_KEY\"       \"YOUR_GEMINI_API_KEY\"\n"
        "create_secret \"GOOGLE_CLIENT_ID\"     \"YOUR_OAUTH_CLIENT_ID\"\n"
        "create_secret \"GOOGLE_CLIENT_SECRET\" \"YOUR_OAUTH_CLIENT_SECRET\"\n"
        "create_secret \"SECRET_KEY\"           \"$(python3 -c 'import secrets; print(secrets.token_hex(32))')\""
    )
    add_numbered(doc, "Upload firebase-service-account.json via Cloud Shell ⋮ → Upload, then:", "Step 34: ")
    add_code_block(doc, "mv firebase-service-account.json ~/APEX/backend/")
    add_numbered(doc, "Create the .env file:", "Step 35: ")
    add_code_block(doc,
        "cd ~/APEX/backend\n\n"
        "cat > .env << EOF\n"
        "GEMINI_API_KEY=$(gcloud secrets versions access latest --secret=GEMINI_API_KEY)\n"
        "GEMINI_MODEL=gemini-2.5-flash-preview-04-17\n"
        "GOOGLE_PROJECT_ID=$PROJECT_ID\n"
        "GOOGLE_CLIENT_ID=$(gcloud secrets versions access latest --secret=GOOGLE_CLIENT_ID)\n"
        "GOOGLE_CLIENT_SECRET=$(gcloud secrets versions access latest --secret=GOOGLE_CLIENT_SECRET)\n"
        "GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback\n"
        "FIREBASE_CREDENTIALS_PATH=./firebase-service-account.json\n"
        "SECRET_KEY=$(gcloud secrets versions access latest --secret=SECRET_KEY)\n"
        "DEBUG=false\n"
        "EOF"
    )

    # ── Phase 9 ──────────────────────────────────────────────────
    doc.add_paragraph()
    set_heading(doc, "Phase 9 — Deploy Backend to Cloud Run")
    add_numbered(doc, "Set project variables:", "Step 36: ")
    add_code_block(doc, "PROJECT_ID=$(gcloud config get-value project)\nREGION=\"us-central1\"\necho \"Project: $PROJECT_ID\"")
    add_numbered(doc, "Build Docker image using Cloud Build (takes 3–5 minutes):", "Step 37: ")
    add_code_block(doc, "cd ~/APEX\ngcloud builds submit ./backend \\\n  --tag gcr.io/$PROJECT_ID/apex-backend \\\n  --project=$PROJECT_ID")
    add_numbered(doc, "Deploy to Cloud Run:", "Step 38: ")
    add_code_block(doc,
        "gcloud run deploy apex-backend \\\n"
        "  --image gcr.io/$PROJECT_ID/apex-backend \\\n"
        "  --region $REGION \\\n"
        "  --platform managed \\\n"
        "  --allow-unauthenticated \\\n"
        "  --memory 512Mi \\\n"
        "  --cpu 1 \\\n"
        "  --min-instances 0 \\\n"
        "  --max-instances 10 \\\n"
        "  --port 8080 \\\n"
        "  --set-env-vars \"GOOGLE_PROJECT_ID=$PROJECT_ID\" \\\n"
        "  --set-secrets \"GEMINI_API_KEY=GEMINI_API_KEY:latest,SECRET_KEY=SECRET_KEY:latest\" \\\n"
        "  --project=$PROJECT_ID"
    )
    add_numbered(doc, "Get and test your Cloud Run URL:", "Step 39: ")
    add_code_block(doc,
        "BACKEND_URL=$(gcloud run services describe apex-backend \\\n"
        "  --region $REGION --format \"value(status.url)\")\n\n"
        "echo \"Backend URL: $BACKEND_URL\"\n"
        "curl $BACKEND_URL/health\n"
        "# Expected: {\"status\":\"ok\",\"timestamp\":\"...\"}"
    )

    # ── Phase 10 ──────────────────────────────────────────────────
    page_break(doc)
    set_heading(doc, "Phase 10 — Update OAuth Redirect URI")
    add_numbered(doc, "Copy your BACKEND_URL from the previous step", "Step 40: ")
    add_numbered(doc, "Go to GCP Console → APIs & Services → Credentials → Click APEX Web Client", "Step 41: ")
    add_numbered(doc, "Under Authorized redirect URIs → Add URI:\n  https://YOUR-CLOUD-RUN-URL/auth/google/callback", "Step 42: ")
    add_numbered(doc, "Click Save, then update Cloud Run env var:", "Step 43: ")
    add_code_block(doc,
        "gcloud run services update apex-backend \\\n"
        "  --region $REGION \\\n"
        "  --update-env-vars \\\n"
        "  \"GOOGLE_REDIRECT_URI=$BACKEND_URL/auth/google/callback\" \\\n"
        "  --project=$PROJECT_ID"
    )

    # ── Phase 11 ──────────────────────────────────────────────────
    doc.add_paragraph()
    set_heading(doc, "Phase 11 — Deploy Frontend to Firebase Hosting")
    add_numbered(doc, "Install and build frontend:", "Step 44: ")
    add_code_block(doc,
        "cd ~/APEX/frontend\n"
        "npm install\n"
        "echo \"REACT_APP_API_URL=$BACKEND_URL\" > .env.production\n"
        "npm run build"
    )
    add_numbered(doc, "Update .firebaserc with your project ID:", "Step 45: ")
    add_code_block(doc, "echo '{\"projects\":{\"default\":\"'$PROJECT_ID'\"}}' > .firebaserc")
    add_numbered(doc, "Deploy to Firebase Hosting:", "Step 46: ")
    add_code_block(doc,
        "npm install -g firebase-tools\n"
        "firebase login --no-localhost\n"
        "firebase deploy --only hosting --project=$PROJECT_ID"
    )

    # ── Phase 12 ──────────────────────────────────────────────────
    doc.add_paragraph()
    set_heading(doc, "Phase 12 — Verification")
    add_code_block(doc,
        "echo \"Backend health:\"\n"
        "curl -s $BACKEND_URL/health\n\n"
        "echo \"Frontend: https://$PROJECT_ID.web.app\"\n"
        "echo \"API Docs: $BACKEND_URL/docs\""
    )

    doc.add_paragraph()
    set_heading(doc, "Quick Reference — All URLs After Deployment")
    add_table(doc,
        ["Resource", "URL"],
        [
            ["Frontend App",    "https://YOUR_PROJECT_ID.web.app"],
            ["Backend API",     "https://apex-backend-xxxx-uc.a.run.app"],
            ["API Docs",        "https://apex-backend-xxxx-uc.a.run.app/docs"],
            ["Health Check",    "https://apex-backend-xxxx-uc.a.run.app/health"],
            ["Google Login",    "https://apex-backend-xxxx-uc.a.run.app/auth/google"],
        ]
    )

    doc.add_paragraph()
    set_heading(doc, "Troubleshooting")
    add_table(doc,
        ["Problem", "Fix"],
        [
            ["Build fails",                   "Check Cloud Build logs in GCP Console → Cloud Build → History"],
            ["403 Forbidden on API",          "Re-run gcloud services enable command from Phase 3"],
            ["OAuth redirect mismatch",       "Ensure redirect URI in GCP Console matches exactly (no trailing slash)"],
            ["Firestore permission denied",   "Verify firebase-service-account.json is uploaded to backend folder"],
            ["Secrets not found",             "Re-run create_secret commands from Phase 8"],
            ["Frontend can't reach backend",  "Check REACT_APP_API_URL in .env.production matches Cloud Run URL"],
        ]
    )

    out = "C:/Users/HISHAH0/Documents/Resumes/projects/APEX/APEX_Deployment_Guide.docx"
    doc.save(out)
    print(f"[OK] Saved: {out}")


# ════════════════════════════════════════════════════════════════════
#  DOCUMENT 2 — CODE EXPLANATION (INTERVIEW GUIDE)
# ════════════════════════════════════════════════════════════════════

def build_code_explanation_doc():
    doc = Document()

    section = doc.sections[0]
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    # ── Title ────────────────────────────────────────────────────
    title = doc.add_heading("APEX — Code Architecture & Interview Guide", 0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.runs[0].font.color.rgb = RGBColor(0x1E, 0x40, 0xAF)

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub.add_run("Complete code walkthrough with design decisions and interview talking points")
    r.font.size = Pt(12)
    r.italic = True
    r.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    page_break(doc)

    # ════════════════════════════════════════════════════════════
    # SECTION 1 — WHAT IS APEX
    # ════════════════════════════════════════════════════════════
    set_heading(doc, "1. What is APEX — The Big Picture")

    add_para(doc, "APEX (Autonomous Predictive Executive) is a multi-agent AI system that combines two core ideas into one closed loop:", bold=False)
    add_bullet(doc, "NEXUS — Real-time execution: monitors your calendar, manages tasks, extracts commitments from emails, and responds to natural language commands.", bold_prefix="NEXUS: ")
    add_bullet(doc, "SimWeek — Predictive simulation: every Sunday night, APEX simulates your entire upcoming week, finds conflicts before they happen, proposes fixes, and monitors against the plan throughout the week.", bold_prefix="SimWeek: ")

    doc.add_paragraph()
    add_para(doc, "The Closed Intelligence Loop:", bold=True)
    add_code_block(doc, "PREDICT (Sunday)  →  EXECUTE (Mon–Fri)  →  LEARN (Friday)  →  repeat")
    add_para(doc, "This is what makes APEX unique: most AI assistants only react. APEX predicts, acts, and improves automatically every week.")

    doc.add_paragraph()
    add_para(doc, "Interview Talking Point:", bold=True, color=RGBColor(0x06, 0x6F, 0x4B))
    add_para(doc, '"APEX addresses a universal human problem — people are reactive with their time. My system inverts that by running a simulation before the week starts, so problems are solved before they become real. The closed predict→execute→learn loop means the system gets smarter every week without any manual input."', italic=True, indent=True)

    page_break(doc)

    # ════════════════════════════════════════════════════════════
    # SECTION 2 — ARCHITECTURE
    # ════════════════════════════════════════════════════════════
    set_heading(doc, "2. System Architecture")

    add_para(doc, "APEX uses a hierarchical multi-agent architecture powered by Google Gemini 2.5 Flash:", bold=False)

    add_code_block(doc,
        "User Message\n"
        "     │\n"
        "     ▼\n"
        "Orchestrator  ←── Master agent: routes requests to sub-agents\n"
        "     │\n"
        "     ├── SchedAgent    ←── Google Calendar read/write\n"
        "     ├── TaskAgent     ←── Google Tasks + Gmail commitment extraction\n"
        "     ├── IntelAgent    ←── Gemini Search Grounding (free web search)\n"
        "     │\n"
        "     ├── SimOrchestrator  ←── Sunday simulation pipeline\n"
        "     │       ├── ConflictDetector   (finds problems)\n"
        "     │       ├── ResolutionAgent    (proposes fixes)\n"
        "     │       └── PatternAgent       (reads learned patterns)\n"
        "     │\n"
        "     ├── ProactiveMonitor  ←── Runs every 15 min, detects deviations\n"
        "     └── RetroAgent        ←── Friday: compare plan vs reality"
    )

    doc.add_paragraph()
    add_para(doc, "Why this architecture?", bold=True)
    add_bullet(doc, "Single Responsibility: each agent does exactly one thing well. This makes the system debuggable and extensible.")
    add_bullet(doc, "Streaming: every agent streams events via WebSocket, so the user sees real-time agent activity — a key demo differentiator.")
    add_bullet(doc, "Lazy initialisation: sub-agents are only created when needed, keeping memory usage low on Cloud Run.")

    page_break(doc)

    # ════════════════════════════════════════════════════════════
    # SECTION 3 — TECH STACK DECISIONS
    # ════════════════════════════════════════════════════════════
    set_heading(doc, "3. Tech Stack — Why Each Choice Was Made")

    add_table(doc,
        ["Technology", "Why It Was Chosen", "Alternative Considered"],
        [
            ["Gemini 2.5 Flash",  "Free tier (1M tokens/day), built-in Google Search grounding, function calling support for multi-agent tool use", "GPT-4o (paid), Claude (paid)"],
            ["FastAPI",           "Native async support needed for WebSocket streaming + concurrent agent calls. Auto-generates OpenAPI docs for judges.", "Flask (no native async), Django (too heavy)"],
            ["Google Firestore",  "Free Spark plan, native async Python client, perfect for document-based agent memory (blueprints, patterns, tasks)", "PostgreSQL (needs managed instance = cost), SQLite (no cloud sync)"],
            ["Firebase Auth",     "Free, integrates natively with Firestore, handles Google OAuth token management securely", "Auth0 (paid tier), Cognito (AWS)"],
            ["Cloud Run",         "Scales to zero (free when idle), managed containers, auto-scales for demo traffic spikes", "App Engine (less flexible), GKE (overkill)"],
            ["APScheduler",       "Lightweight in-process scheduler for SimWeek cron and ProactiveMonitor. No separate queue needed.", "Celery+Redis (too heavy), Cloud Scheduler (extra infra)"],
            ["Open-Meteo",        "Completely free weather API, no API key required, perfect for hackathon", "OpenWeatherMap (paid tier), Tomorrow.io (paid)"],
            ["OSRM + Nominatim",  "Free OpenStreetMap-based geocoding and routing. No credit card, no rate limit issues.", "Google Maps API (billing required)"],
            ["React + TypeScript","Type safety prevents runtime bugs in complex streaming state. TypeScript catches agent event type mismatches at compile time.", "Vue (smaller ecosystem), plain JS (no type safety)"],
            ["WebSocket",         "Required for streaming agent events in real time. REST would require polling, which is slow and wastes API quota.", "Server-Sent Events (one-directional), REST polling"],
        ]
    )

    page_break(doc)

    # ════════════════════════════════════════════════════════════
    # SECTION 4 — BACKEND FILES
    # ════════════════════════════════════════════════════════════
    set_heading(doc, "4. Backend — File by File Explanation")

    # config.py
    set_heading(doc, "4.1  app/config.py — Application Settings", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Centralises all configuration using pydantic-settings, which reads from environment variables or a .env file automatically.")
    add_para(doc, "Why it was implemented this way:", bold=True)
    add_bullet(doc, "Pydantic validates every setting at startup — if GEMINI_API_KEY is missing, the app fails immediately with a clear error rather than crashing mid-request.")
    add_bullet(doc, "The @lru_cache decorator ensures settings are loaded only once and reused everywhere — zero performance overhead.")
    add_bullet(doc, "No secrets are hardcoded anywhere. All sensitive values come from environment variables or Google Secret Manager on Cloud Run.")
    add_para(doc, "Interview Talking Point:", bold=True, color=RGBColor(0x06, 0x6F, 0x4B))
    add_para(doc, '"I used pydantic-settings instead of plain os.getenv() because it gives me type validation, default values, and clear error messages all in one place. It also makes testing easier — I can override any setting in tests without touching the real environment."', italic=True, indent=True)

    doc.add_paragraph()

    # models
    set_heading(doc, "4.2  app/models/ — Data Models", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Defines the data structures used throughout the system using Pydantic v2 BaseModel.")

    add_para(doc, "Key models:", bold=True)
    add_bullet(doc, "CalendarEvent — represents a Google Calendar event with a computed duration_minutes property", bold_prefix="schedule.py → ")
    add_bullet(doc, "Task — an actionable item with priority, status, and ROI scoring for the Attention Capital feature", bold_prefix="task.py → ")
    add_bullet(doc, "WeekBlueprint — the core SimWeek artifact: stores original events, conflicts, proposed fixes, and retrospective insights", bold_prefix="blueprint.py → ")
    add_bullet(doc, "AgentEvent — what gets streamed to the frontend in real time: which agent is active, what tool it called, what it returned", bold_prefix="agent.py → ")

    add_para(doc, "Why Pydantic v2?", bold=True)
    add_bullet(doc, "model_dump(mode='json') serialises datetime objects correctly for Firestore and WebSocket JSON without manual conversion.")
    add_bullet(doc, "Validation at model creation time catches bad data from Google APIs before it enters the system.")
    add_bullet(doc, "Type hints throughout make the codebase self-documenting and IDE-friendly.")

    doc.add_paragraph()

    # Firestore service
    set_heading(doc, "4.3  app/services/firestore_service.py — Database Layer", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "All Firestore (database) operations in one place: storing blueprints, tasks, patterns, OAuth tokens, and commitments.")
    add_para(doc, "Why structured this way:", bold=True)
    add_bullet(doc, "Repository pattern: routers and agents never write to Firestore directly. They call FirestoreService methods. This means if we switch databases later, only this file changes.")
    add_bullet(doc, "Async client: uses firebase-admin's AsyncClient so all DB calls are non-blocking. FastAPI can handle other requests while waiting for Firestore.")
    add_bullet(doc, "Data layout mirrors the access pattern: users/{uid}/blueprints/{id} allows querying a user's blueprints in one call without scanning the whole collection.")

    add_para(doc, "Firestore Data Structure:", bold=True)
    add_code_block(doc,
        "users/\n"
        "  {user_id}/\n"
        "    tokens/google        ← OAuth tokens for Calendar, Gmail, Tasks\n"
        "    blueprints/{id}      ← Week blueprints (SimWeek output)\n"
        "    tasks/{id}           ← Tasks (synced with Google Tasks)\n"
        "    commitments/{id}     ← Extracted from Gmail\n"
        "    patterns/{id}        ← Learned behavioural patterns\n"
        "    conversations/{ts}   ← Chat history\n"
        "    alerts/{ts}          ← Deviation notifications"
    )

    doc.add_paragraph()

    # Auth service
    set_heading(doc, "4.4  app/services/auth_service.py — Authentication", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Manages the full Google OAuth2 flow and issues our own JWT tokens for API access.")
    add_para(doc, "The OAuth Flow — Step by Step:", bold=True)
    add_code_block(doc,
        "1. User visits /auth/google\n"
        "2. AuthService redirects to Google consent screen\n"
        "3. User grants permissions (Calendar, Gmail, Tasks)\n"
        "4. Google redirects back to /auth/google/callback?code=...\n"
        "5. AuthService exchanges code for access + refresh tokens\n"
        "6. Tokens stored in Firestore (used by agents for API calls)\n"
        "7. APEX issues its own short-lived JWT to the frontend\n"
        "8. Frontend uses JWT for all future API requests"
    )
    add_para(doc, "Why store Google tokens in Firestore?", bold=True)
    add_bullet(doc, "Agents need to call Google Calendar/Gmail on behalf of the user at any time — including during automated SimWeek runs on Sunday night when the user is offline.")
    add_bullet(doc, "The refresh token allows getting new access tokens automatically without re-prompting the user.")
    add_para(doc, "Interview Talking Point:", bold=True, color=RGBColor(0x06, 0x6F, 0x4B))
    add_para(doc, '"I separate the Google OAuth token from our own JWT deliberately. The Google token is an internal secret used by agents to call APIs. The APEX JWT is what the frontend uses — it expires in 60 minutes and can be revoked independently. This separation follows the principle of least privilege."', italic=True, indent=True)

    page_break(doc)

    # ════════════════════════════════════════════════════════════
    # SECTION 5 — TOOLS
    # ════════════════════════════════════════════════════════════
    set_heading(doc, "5. Tools — Google API Wrappers")

    set_heading(doc, "5.1  google_calendar.py", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Wraps the Google Calendar API v3 for reading and writing events.")
    add_para(doc, "Key design decisions:", bold=True)
    add_bullet(doc, "Returns empty list (not exception) on API errors — agents can handle no-data gracefully without crashing.")
    add_bullet(doc, "get_week_events() calculates free blocks automatically — this is what SimWeek uses to find slots for proposed fixes.")
    add_bullet(doc, "_calculate_free_blocks() only considers working hours (09:00–18:00) and enforces a 30-minute minimum block — prevents suggesting a 5-minute gap as a prep slot.")

    doc.add_paragraph()
    set_heading(doc, "5.2  gmail_tool.py — Commitment Extraction", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Reads recent emails from Gmail and returns plain text bodies for the TaskAgent to analyse for implicit commitments.")
    add_para(doc, "Why Gmail for commitment extraction?", bold=True)
    add_bullet(doc, "Email is where most professional commitments are made: 'I'll send that by Friday', 'Let me follow up next week'.")
    add_bullet(doc, "The tool returns raw email text to Gemini — Gemini's language understanding extracts the commitment, making the extraction robust to varied phrasing.")
    add_bullet(doc, "Only requests gmail.readonly scope — the system never sends emails, only reads them. This is the minimum permission needed.")

    doc.add_paragraph()
    set_heading(doc, "5.3  weather_tool.py — Open-Meteo", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Fetches a 7-day weather forecast with zero API key using Open-Meteo's free public API.")
    add_para(doc, "Why weather matters to SimWeek:", bold=True)
    add_bullet(doc, "Bad weather (rain, storms) affects in-person meetings — SimWeek flags these and suggests having a Zoom backup.")
    add_bullet(doc, "is_bad_weather is a computed boolean (weather_code >= 61 means rain or worse) — agents use this to make binary decisions without needing to understand WMO codes.")

    doc.add_paragraph()
    set_heading(doc, "5.4  travel_time.py — OSRM + Nominatim", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Geocodes addresses using Nominatim (OpenStreetMap) and calculates driving time using OSRM — both completely free.")
    add_para(doc, "Why this is powerful for SimWeek:", bold=True)
    add_bullet(doc, "Most calendar apps ignore travel time. APEX automatically adds a travel buffer before any meeting with a location.")
    add_bullet(doc, "Example: 'Your 2PM meeting is 45 min away. Blocking 1:05 PM–1:50 PM for travel.'")
    add_bullet(doc, "The two-step geocode → route pattern mirrors how Google Maps works internally, but using free OSM services.")

    page_break(doc)

    # ════════════════════════════════════════════════════════════
    # SECTION 6 — AGENTS
    # ════════════════════════════════════════════════════════════
    set_heading(doc, "6. Agents — The AI Core")

    set_heading(doc, "6.1  base_agent.py — The Agent Template", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Abstract base class that implements the agentic loop pattern used by all 10 agents.")
    add_para(doc, "The Agentic Loop — How it works:", bold=True)
    add_code_block(doc,
        "1. Send user message to Gemini 2.5 Flash\n"
        "2. Gemini decides: answer directly OR call a tool\n"
        "3. If tool call → execute the real Google API → send result back to Gemini\n"
        "4. Gemini decides again: answer OR call another tool\n"
        "5. Repeat until Gemini produces a final text response\n"
        "6. Stream each step as an AgentEvent to the WebSocket"
    )
    add_para(doc, "Why async generator pattern?", bold=True)
    add_bullet(doc, "The caller (Orchestrator or WebSocket router) can start receiving events immediately rather than waiting for the entire agent to finish.")
    add_bullet(doc, "The frontend shows live agent activity — users see 'SchedAgent → calling get_calendar_events' in real time.")
    add_bullet(doc, "asyncio.to_thread() wraps the synchronous Gemini SDK calls so they don't block the FastAPI event loop.")
    add_para(doc, "Interview Talking Point:", bold=True, color=RGBColor(0x06, 0x6F, 0x4B))
    add_para(doc, '"The agentic loop is the key pattern that makes this a true AI agent rather than just a chatbot. The agent reasons about which tools to call, calls them with the right parameters, interprets the results, and decides whether to call more tools — all autonomously. This mirrors how ReAct (Reasoning + Acting) works in the academic literature."', italic=True, indent=True)

    doc.add_paragraph()
    set_heading(doc, "6.2  orchestrator.py — The Master Router", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Receives every user message, classifies intent using keyword matching, and routes to the right sub-agent(s).")
    add_para(doc, "Why keyword routing instead of a separate classification model?", bold=True)
    add_bullet(doc, "Speed: keyword matching is instant. A classification LLM call would add 1–2 seconds of latency to every message.")
    add_bullet(doc, "Reliability: keywords are predictable and testable. You can write unit tests for routing logic.")
    add_bullet(doc, "The Orchestrator's own Gemini instance handles general questions that don't match any keyword set — best of both worlds.")
    add_bullet(doc, "Sub-agents are lazily initialised: SchedAgent is only created if a schedule-related keyword is detected. This saves memory and API initialisation time.")

    doc.add_paragraph()
    set_heading(doc, "6.3  sim_orchestrator.py — The SimWeek Engine", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Coordinates the full 8-step Sunday simulation pipeline.")
    add_para(doc, "SimWeek Pipeline — Step by Step:", bold=True)
    add_code_block(doc,
        "Step 1: Create blueprint skeleton in Firestore (status=simulating)\n"
        "Step 2: Load learned patterns from PatternAgent\n"
        "Step 3: Fetch week's calendar events from Google Calendar\n"
        "Step 4: Load tasks due this week from Firestore\n"
        "Step 5: Get 7-day weather forecast from Open-Meteo\n"
        "Step 6: Calculate travel times for in-person events via OSRM\n"
        "Step 7: ConflictDetector analyses all data → returns conflicts as JSON\n"
        "Step 8: ResolutionAgent proposes fixes for each conflict\n"
        "Final:  Save blueprint (status=active), NEXUS monitors against it"
    )
    add_para(doc, "Why not a single Gemini call for the whole simulation?", bold=True)
    add_bullet(doc, "Separation of concerns: ConflictDetector is focused only on finding problems. ResolutionAgent is focused only on fixing them. Each is better at its specific task.")
    add_bullet(doc, "Streaming: splitting into steps lets us stream progress events — the frontend shows each step completing in real time.")
    add_bullet(doc, "Testability: each step can be tested independently with mocks.")

    doc.add_paragraph()
    set_heading(doc, "6.4  proactive_monitor.py — The Always-On Watcher", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Runs every 15 minutes Monday–Friday, compares live calendar against the active blueprint, and triggers a mini re-simulation when deviations are detected.")
    add_para(doc, "This is APEX's killer feature:", bold=True)
    add_bullet(doc, "No other productivity tool monitors your schedule against a pre-planned blueprint in real time.")
    add_bullet(doc, "When a new meeting is added mid-week, APEX immediately detects the deviation, runs a mini-simulation for the affected days, and proposes fixes — all without the user asking.")
    add_bullet(doc, "Runs only Mon–Fri 08:00–20:00 UTC to avoid unnecessary API calls at night and weekends.")

    doc.add_paragraph()
    set_heading(doc, "6.5  pattern_agent.py & retro_agent.py — The Learning Loop", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "RetroAgent runs every Friday evening, compares the blueprint (planned) against actual calendar events (reality), and extracts insights. PatternAgent analyses multiple weeks of history to identify recurring patterns and stores them for future simulations.")
    add_para(doc, "Why this matters:", bold=True)
    add_bullet(doc, "Without learning, APEX would make the same mistakes every week. The RetroAgent closes the feedback loop.")
    add_bullet(doc, "Patterns examples: 'User overbooks Wednesdays consistently' or 'Tasks before 9 AM are never completed' — these feed directly into next Sunday's simulation to make better predictions.")
    add_bullet(doc, "Each pattern has a confidence score (0–1) and sample count, so early patterns don't over-influence the simulation until they're statistically reliable.")
    add_para(doc, "Interview Talking Point:", bold=True, color=RGBColor(0x06, 0x6F, 0x4B))
    add_para(doc, '"The learning loop is what transforms APEX from a smart tool into an intelligent system. After 4–6 weeks, APEX knows that you never do deep work on Monday mornings, that you always run 15 minutes over in client calls, and that you need 45 minutes to travel to the downtown office. The simulation becomes personalised to you specifically."', italic=True, indent=True)

    page_break(doc)

    # ════════════════════════════════════════════════════════════
    # SECTION 7 — ROUTERS
    # ════════════════════════════════════════════════════════════
    set_heading(doc, "7. API Routers — The Interface Layer")

    set_heading(doc, "7.1  chat.py — WebSocket + REST", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "The WebSocket endpoint is the primary interface. It keeps a persistent connection open for the session and streams AgentEvents as JSON lines in real time.")
    add_para(doc, "Why WebSocket over REST?", bold=True)
    add_bullet(doc, "Agent calls take 3–15 seconds (multiple Gemini calls + tool execution). REST would require the client to wait with no feedback.")
    add_bullet(doc, "WebSocket allows streaming: the frontend shows 'SchedAgent thinking → calling Google Calendar → got 12 events → ResolutionAgent proposing fix' as it happens.")
    add_bullet(doc, "The REST /chat endpoint is a fallback for clients that can't use WebSockets (e.g., simple HTTP testing).")
    add_para(doc, "Conversation persistence:", bold=True)
    add_bullet(doc, "Every turn is saved to Firestore users/{uid}/conversations. This allows future sessions to have context and enables the RetroAgent to reference past interactions.")

    doc.add_paragraph()
    set_heading(doc, "7.2  simulation.py — SimWeek API", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "POST /simulation/run triggers SimWeek and returns events as NDJSON (newline-delimited JSON). GET /simulation/blueprints returns past blueprints. POST /simulation/fixes/approve lets users approve or reject proposed fixes.")
    add_para(doc, "Why NDJSON for simulation streaming?", bold=True)
    add_bullet(doc, "NDJSON (one JSON object per line) works with StreamingResponse in FastAPI — the client reads line by line as events arrive.")
    add_bullet(doc, "This lets the frontend show the simulation progress bar filling up in real time — each step completion triggers a UI update.")

    doc.add_paragraph()
    set_heading(doc, "7.3  security.py — Authentication Dependency", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "A FastAPI dependency (get_current_user) that validates the JWT Bearer token on every protected endpoint.")
    add_para(doc, "Why FastAPI dependency injection?", bold=True)
    add_bullet(doc, "Adding Depends(get_current_user) to any route function automatically protects it — no middleware needed, no forgetting to check auth.")
    add_bullet(doc, "The dependency returns the decoded user payload dict, so routes get the user_id without touching JWT logic themselves.")
    add_bullet(doc, "Shared service instances (_firestore, _auth) are created once and reused — avoids reconnecting to Firestore on every request.")

    page_break(doc)

    # ════════════════════════════════════════════════════════════
    # SECTION 8 — FRONTEND
    # ════════════════════════════════════════════════════════════
    set_heading(doc, "8. Frontend — React + TypeScript")

    set_heading(doc, "8.1  types/index.ts — Shared Type Definitions", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Defines every data structure as a TypeScript interface, shared across all frontend components.")
    add_para(doc, "Why TypeScript?", bold=True)
    add_bullet(doc, "The WebSocket streams 10 different AgentEvent types. TypeScript catches type mismatches at compile time — without it, a renamed field in the backend would cause a silent runtime bug in the frontend.")
    add_bullet(doc, "AgentName and AgentEventType are union types, not plain strings — autocomplete works and typos are caught immediately.")

    doc.add_paragraph()
    set_heading(doc, "8.2  services/websocket.ts — WebSocket Client", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Manages the WebSocket connection with automatic exponential backoff reconnection.")
    add_para(doc, "Why exponential backoff?", bold=True)
    add_bullet(doc, "If the server restarts (e.g., Cloud Run cold start), the client retries after 1s, then 2s, 4s, 8s, 16s — instead of hammering the server repeatedly.")
    add_bullet(doc, "MAX_RETRIES=5 prevents infinite retry loops if the server is genuinely down.")
    add_bullet(doc, "The onStatusChange callback lets the ChatInterface show 'Reconnecting...' to the user rather than silently failing.")

    doc.add_paragraph()
    set_heading(doc, "8.3  ChatInterface.tsx — Main UI", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "The primary user interface. Streams agent events in real time, manages message history, and handles keyboard input.")
    add_para(doc, "Accessibility features (important for scoring):", bold=True)
    add_bullet(doc, "role='log' + aria-live='polite' on the conversation area — screen readers announce new messages automatically.")
    add_bullet(doc, "Skip to main content link at the top — keyboard users can bypass navigation.")
    add_bullet(doc, "All interactive elements have descriptive aria-label attributes.")
    add_bullet(doc, "Send button shows aria-disabled when not connected — screen readers know it's unavailable.")
    add_bullet(doc, "Focus is returned to the input after each assistant response — keyboard users don't lose their place.")
    add_para(doc, "State management design:", bold=True)
    add_bullet(doc, "currentEventsRef is a ref (not state) for the in-progress agent events — prevents re-renders on every streaming event, which would be too slow.")
    add_bullet(doc, "Only setActiveEvents triggers re-renders — batched at the event level, not token level.")

    doc.add_paragraph()
    set_heading(doc, "8.4  AgentStatusPanel.tsx — Live Agent Visibility", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Shows which agents are active right now, what tools they're calling, with pulsing indicators for active agents.")
    add_para(doc, "Why this component is important for the demo:", bold=True)
    add_bullet(doc, "This is what makes APEX look alive. Judges see 'SchedAgent → calling Google Calendar → PatternAgent thinking' happening simultaneously — it demonstrates real multi-agent coordination visually.")
    add_bullet(doc, "getLatestPerAgent() deduplicates to show one card per agent — prevents flooding the UI when an agent makes many tool calls.")

    page_break(doc)

    # ════════════════════════════════════════════════════════════
    # SECTION 9 — INFRASTRUCTURE
    # ════════════════════════════════════════════════════════════
    set_heading(doc, "9. Infrastructure — Deployment Design")

    set_heading(doc, "9.1  Dockerfile — Multi-Stage Build", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Builds the backend container in two stages: a builder stage that installs dependencies, and a slim runtime stage that only includes what's needed to run.")
    add_para(doc, "Why two stages?", bold=True)
    add_bullet(doc, "The builder stage has gcc, pip, and all build tools. The runtime stage doesn't — reducing the final image size by ~60%.")
    add_bullet(doc, "Smaller image = faster Cloud Run cold starts = better user experience.")
    add_bullet(doc, "Non-root user (apex) in the runtime stage — a security best practice. The process can't write to system directories even if exploited.")
    add_bullet(doc, "PORT environment variable is read at runtime — Cloud Run injects its own port, so the container works both locally (8000) and on Cloud Run (8080).")

    doc.add_paragraph()
    set_heading(doc, "9.2  cloudbuild.yaml — CI/CD Pipeline", level=2)
    add_para(doc, "What it does:", bold=True)
    add_para(doc, "Three-step Cloud Build pipeline: build Docker image → push to Container Registry → deploy to Cloud Run.")
    add_para(doc, "Why Cloud Build over GitHub Actions?", bold=True)
    add_bullet(doc, "Cloud Build has native GCP IAM integration — no storing GCP credentials as GitHub secrets.")
    add_bullet(doc, "The free tier (120 build-minutes/day) is more than enough for a hackathon project.")
    add_bullet(doc, "waitFor relationships between steps prevent the push before the build is done — explicit dependency management.")

    doc.add_paragraph()
    set_heading(doc, "9.3  Why Cloud Run?", level=2)
    add_bullet(doc, "Scale to zero: when nobody is using APEX, the container stops. No idle costs.")
    add_bullet(doc, "Scale up automatically: if a demo gets 100 concurrent users, Cloud Run scales to 10 instances automatically.")
    add_bullet(doc, "Managed HTTPS: Cloud Run provides a free SSL certificate and HTTPS endpoint automatically.")
    add_bullet(doc, "Environment variable injection: secrets from Secret Manager are injected as environment variables — no secrets in container images.")

    page_break(doc)

    # ════════════════════════════════════════════════════════════
    # SECTION 10 — TESTING
    # ════════════════════════════════════════════════════════════
    set_heading(doc, "10. Testing Strategy")

    add_para(doc, "APEX has three levels of tests:", bold=True)
    add_table(doc,
        ["Level", "Files", "What They Test", "Why"],
        [
            ["Unit", "test_models.py", "Pydantic model validation, computed properties, defaults", "Fast, no external dependencies, catches data bugs early"],
            ["Unit", "test_tools.py", "Google API wrappers with mocked HTTP clients", "Verifies parsing logic without hitting real APIs (no quota used)"],
            ["Unit", "test_agents.py", "Routing logic, prompt building, JSON parsing", "Agents' non-Gemini logic is deterministic and testable"],
            ["Integration", "test_chat_api.py", "Full FastAPI request/response with mocked services", "Ensures routers, auth, and response format work end-to-end"],
            ["Integration", "test_simulation.py", "SimWeek pipeline with mocked calendar and weather", "Verifies the 8-step simulation flow without real Google calls"],
        ]
    )

    doc.add_paragraph()
    add_para(doc, "Key Testing Decisions:", bold=True)
    add_bullet(doc, "All Google API calls are mocked — tests run without any credentials, making CI/CD simple and free.")
    add_bullet(doc, "pytest-asyncio with asyncio_mode='auto' handles all async test functions — no manual event loop management.")
    add_bullet(doc, "conftest.py provides shared fixtures (mock_firestore, sample_event, mock_token_data) — avoids repeating setup code across test files.")
    add_para(doc, "Interview Talking Point:", bold=True, color=RGBColor(0x06, 0x6F, 0x4B))
    add_para(doc, '"I mock all Google API calls in tests for two reasons: first, hitting real APIs in tests would consume quota and cost money. Second, tests should be deterministic — a real Calendar API might return different data on different days. By mocking, I control exactly what the agent receives and can test edge cases like empty calendars or API errors."', italic=True, indent=True)

    page_break(doc)

    # ════════════════════════════════════════════════════════════
    # SECTION 11 — SECURITY
    # ════════════════════════════════════════════════════════════
    set_heading(doc, "11. Security Design Decisions")

    add_table(doc,
        ["Security Measure", "Where Implemented", "Why"],
        [
            ["JWT tokens (not sessions)", "auth_service.py", "Stateless — Cloud Run has multiple instances, sessions would require shared storage"],
            ["Secret Manager", "cloudbuild.yaml + Cloud Run", "API keys never in code or Docker image — injected at runtime only"],
            ["Non-root Docker user", "Dockerfile", "Process can't write to system directories even if container is compromised"],
            ["Input validation", "All Pydantic models", "Every incoming request field is validated for type and format before processing"],
            ["CORS whitelist", "main.py", "Only the Firebase Hosting domain and localhost are allowed — blocks cross-origin attacks"],
            ["Security headers", "firebase.json", "X-Frame-Options, X-XSS-Protection, X-Content-Type-Options — prevents clickjacking and XSS"],
            ["Minimal OAuth scopes", "auth_service.py", "Only calendar, gmail.readonly, tasks — never requesting write access to Gmail"],
            ["Token refresh flow", "auth_service.py", "Refresh tokens stored encrypted in Firestore — access tokens never logged"],
        ]
    )

    page_break(doc)

    # ════════════════════════════════════════════════════════════
    # SECTION 12 — INTERVIEW Q&A
    # ════════════════════════════════════════════════════════════
    set_heading(doc, "12. Common Interview Questions & Answers")

    questions = [
        (
            "Q: How does the multi-agent coordination work?",
            "The Orchestrator receives every user message and uses keyword detection to determine intent. It then creates and runs the appropriate sub-agent(s). Each agent is an independent Python class that uses Gemini 2.5 Flash with a specific system prompt and a set of function declarations (tools). The base class implements the agentic loop: send message → receive function call → execute tool → send result back → repeat until final response. All events are streamed back via an async generator, so the WebSocket can forward them to the frontend in real time."
        ),
        (
            "Q: Why Gemini 2.5 Flash instead of GPT-4 or Claude?",
            "Three reasons: First, it's completely free via Google AI Studio (1M tokens/day), which was a hard requirement. Second, Gemini has built-in Google Search Grounding — IntelAgent can search the web without a separate search API key. Third, Gemini's function calling API supports multiple tool calls in a single response, which makes the agentic loop more efficient."
        ),
        (
            "Q: How do you handle the case where Gemini makes a tool call with wrong parameters?",
            "The execute_tool method in each agent catches all exceptions and returns {'error': str(exc)} as the tool result. Gemini sees the error and either retries with corrected parameters or includes the error in its final response. The agent never crashes — it degrades gracefully. I also validate all Pydantic models at the boundary, so type errors are caught before they reach Gemini."
        ),
        (
            "Q: How does SimWeek know when to run?",
            "APScheduler registers a cron job at app startup (in main.py lifespan) configured to run every Sunday at 10 PM UTC. This is configurable via environment variables (SIMULATION_CRON_DAY, SIMULATION_CRON_HOUR). APScheduler runs in-process — no separate queue, no Redis, no Celery. For Cloud Run, min-instances=0 means the container might be asleep on Sunday night. A production improvement would be to use Cloud Scheduler to send an HTTP trigger to wake it up."
        ),
        (
            "Q: How does the learning loop work?",
            "Every Friday evening, RetroAgent fetches the actual calendar events from Google Calendar and compares them to what was planned in the WeekBlueprint. It identifies gaps — meetings that ran long, tasks that were skipped, days that were overloaded — and writes insights to the blueprint's retro_insights field. Then PatternAgent analyses the last 8 weeks of blueprints and extracts recurring patterns (e.g., 'Wednesdays are consistently overloaded') with a confidence score. These patterns are stored in Firestore and fed into the next Sunday's SimOrchestrator as context, making the simulation more accurate."
        ),
        (
            "Q: How do you handle data privacy? User emails and calendar data are sensitive.",
            "The system uses minimum necessary permissions: gmail.readonly (never writes email), calendar full access (needed to create events), tasks full access. Google OAuth tokens are stored in Firestore which has Firebase security rules. Email bodies are sent to Gemini for analysis but are not stored in Firestore — only the extracted commitment text is saved. The system never logs email content. On Cloud Run, all traffic is HTTPS. Secret Manager ensures API keys are never in logs or container images."
        ),
        (
            "Q: How would you scale this to thousands of users?",
            "Several areas need changes: First, the ProactiveMonitor currently runs per-user — at scale, you'd use Cloud Pub/Sub to distribute monitoring jobs across worker instances. Second, Firestore scales horizontally automatically. Third, Cloud Run's max-instances=10 would need increasing. Fourth, the Sunday SimWeek for all users would need a queue (Cloud Tasks) to stagger simulations rather than running all simultaneously. The current architecture is designed to make these changes additive — the core agent logic doesn't change."
        ),
        (
            "Q: Why did you use WebSocket instead of Server-Sent Events (SSE)?",
            "Two reasons: First, SSE is one-directional (server to client only) — we need bidirectional communication because the client sends new messages mid-conversation. Second, WebSocket allows multiple messages in a single connection — the user can chat continuously. SSE would require a new connection per message. The reconnect logic with exponential backoff handles Cloud Run cold starts gracefully."
        ),
    ]

    for q, a in questions:
        add_para(doc, q, bold=True, color=RGBColor(0x1E, 0x40, 0xAF))
        add_para(doc, a, indent=True)
        doc.add_paragraph()

    # ════════════════════════════════════════════════════════════
    # SECTION 13 — WORKFLOW SUMMARY
    # ════════════════════════════════════════════════════════════
    page_break(doc)
    set_heading(doc, "13. End-to-End Workflow Summary")

    add_para(doc, "Sunday Night — Automatic Simulation:", bold=True)
    add_code_block(doc,
        "10:00 PM  APScheduler triggers SimOrchestrator\n"
        "10:01 PM  PatternAgent loads 8 weeks of learned patterns\n"
        "10:02 PM  Google Calendar API → fetch next week's events\n"
        "10:03 PM  Firestore → fetch tasks due next week\n"
        "10:04 PM  Open-Meteo → 7-day weather forecast (free, no key)\n"
        "10:05 PM  OSRM → travel times for meetings with locations\n"
        "10:06 PM  ConflictDetector (Gemini) → analyses all data, returns conflicts as JSON\n"
        "10:08 PM  ResolutionAgent (Gemini) → proposes fixes for each conflict\n"
        "10:10 PM  WeekBlueprint saved to Firestore (status=active)\n"
        "10:11 PM  Done. NEXUS begins monitoring against this blueprint."
    )

    doc.add_paragraph()
    add_para(doc, "Monday–Friday — Real-Time Monitoring:", bold=True)
    add_code_block(doc,
        "Every 15 min  ProactiveMonitor checks: live calendar vs blueprint\n"
        "If deviation   → Firestore alert created\n"
        "               → Frontend notified via next WebSocket poll\n"
        "               → Mini-simulation triggered for affected days\n"
        "               → New proposed fixes appear in BlueprintView"
    )

    doc.add_paragraph()
    add_para(doc, "Any Time — Chat Interaction:", bold=True)
    add_code_block(doc,
        "User types    \"Prepare me for my Thursday client meeting\"\n"
        "WebSocket     → Orchestrator receives message\n"
        "              → Detects: intel keyword + schedule keyword\n"
        "              → Runs IntelAgent + SchedAgent in sequence\n"
        "IntelAgent    → Gemini searches web for client company info\n"
        "              → Queries Firestore for notes tagged with client name\n"
        "              → Returns 5-bullet meeting brief\n"
        "SchedAgent    → Google Calendar → finds free slot Thursday morning\n"
        "              → Creates 'Meeting Prep' event\n"
        "WebSocket     → Streams all events to frontend in real time\n"
        "Result        → User sees prep event on calendar + research brief"
    )

    doc.add_paragraph()
    add_para(doc, "Friday Evening — Learning:", bold=True)
    add_code_block(doc,
        "6:00 PM   RetroAgent wakes up\n"
        "          → Fetches actual events from Google Calendar\n"
        "          → Compares to WeekBlueprint (planned)\n"
        "          → Identifies: 3 tasks skipped, Wednesday overloaded again\n"
        "          → Saves insights to blueprint (status=completed)\n"
        "          → Triggers PatternAgent\n"
        "PatternAgent  → Analyses last 8 blueprints\n"
        "              → Updates: 'Wednesday pattern confidence: 0.87'\n"
        "              → Saves to Firestore\n"
        "Next Sunday   Simulation uses updated patterns → more accurate predictions"
    )

    out = "C:/Users/HISHAH0/Documents/Resumes/projects/APEX/APEX_Code_Explanation.docx"
    doc.save(out)
    print(f"[OK] Saved: {out}")


# ── Run both ──────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Generating documents...")
    build_deployment_doc()
    build_code_explanation_doc()
    print("\n[OK] Both documents created in: C:/Users/HISHAH0/Documents/Resumes/projects/APEX/")
