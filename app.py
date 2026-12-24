import streamlit as st
import json
import os
import time
import datetime
import requests
import base64
import grader
import pdf_generator

# Page Config
st.set_page_config(
    page_title="STA334 R Practice Portal",
    page_icon="📊",
    layout="centered",
    initial_sidebar_state="auto"
)

# Workspace Paths
WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(WORKSPACE_DIR, "config.json")
DATA_PATH = os.path.join(WORKSPACE_DIR, "practice_sets.json")

# Load configuration (like Google Apps Script URL)
def get_secret(name):
    try:
        return str(st.secrets.get(name, "")).strip()
    except Exception:  # no secrets file
        return ""

def load_config():
    # On Streamlit Cloud the URL is kept in the app's Secrets
    if get_secret("google_apps_script_url"):
        return {"google_apps_script_url": get_secret("google_apps_script_url")}
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return {"google_apps_script_url": ""}

def save_config(config):
    try:
        with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
    except Exception as e:
        st.error(f"Failed to save config: {e}")

# Load Practice Sets Data
def load_practice_data():
    if os.path.exists(DATA_PATH):
        try:
            with open(DATA_PATH, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            st.error(f"Error loading questions data: {e}")
    return []

# Frosted-glass design: cream background, soft colour glows, glossy ball
def inject_custom_css():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');

        .stApp {
            background:
                radial-gradient(60vw 55vh at 28% -8%, rgba(168, 238, 242, 0.95), transparent 70%),
                radial-gradient(65vw 60vh at 88% 108%, rgba(255, 214, 153, 0.95), transparent 70%),
                #ebe8e1;
            color: #2b2a27;
        }
        .stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp button,
        .stApp h1, .stApp h2, .stApp h3, .stApp h4, .glass, .glass div, a.gloss,
        [data-baseweb="select"] div, .dataframe {
            font-family: 'Outfit', 'Segoe UI', -apple-system, sans-serif;
        }
        h1, h2, h3, h4 { color: #2b2a27 !important; letter-spacing: -0.02em; }
        h1 { font-weight: 400 !important; }
        h2, h3, h4 { font-weight: 500 !important; }
        header[data-testid="stHeader"] { background: transparent !important; }
        [data-testid="stMainBlockContainer"] { position: relative; z-index: 1; max-width: 820px; }

        /* Glossy balls that stay behind the glass */
        [data-testid="stAppViewContainer"]::before,
        [data-testid="stAppViewContainer"]::after {
            content: ""; position: fixed; border-radius: 50%; pointer-events: none; z-index: 0;
        }
        [data-testid="stAppViewContainer"]::before {
            width: min(380px, 62vw); height: min(380px, 62vw);
            right: max(-60px, calc(50vw - 590px)); top: 150px;
            background:
                radial-gradient(circle at 70% 17%, rgba(255,255,255,0.95) 0 5%, rgba(255,255,255,0.35) 9%, transparent 16%),
                radial-gradient(circle at 62% 30%, #ffe45c 0%, #ffd21f 32%, #fdb913 58%, #ee8d0a 82%, #d97706 100%);
            box-shadow: inset -10px 12px 30px rgba(255,255,255,0.55), inset 14px -22px 44px rgba(190,84,0,0.45),
                        0 60px 60px -30px rgba(120, 90, 30, 0.35);
        }
        [data-testid="stAppViewContainer"]::after {
            width: 150px; height: 150px; left: max(-50px, calc(50vw - 500px)); bottom: 60px;
            background:
                radial-gradient(circle at 68% 18%, rgba(255,255,255,0.95) 0 6%, transparent 16%),
                radial-gradient(circle at 60% 30%, #c9fbff 0%, #7fe3ea 45%, #35b6c4 85%, #2496a5 100%);
            box-shadow: inset -6px 8px 16px rgba(255,255,255,0.6), 0 34px 34px -16px rgba(40, 110, 120, 0.35);
        }

        /* Glass panels */
        [data-testid="stForm"], .glass, [class*="st-key-glass"], [class*="st-key-res_"] {
            background: linear-gradient(135deg, rgba(255,255,255,0.72), rgba(255,255,255,0.36)) !important;
            -webkit-backdrop-filter: blur(26px) saturate(160%);
            backdrop-filter: blur(26px) saturate(160%);
            border: 1.5px solid rgba(255,255,255,0.85) !important;
            border-radius: 28px !important;
            padding: 28px !important;
            box-shadow: inset 0 0 22px rgba(255,255,255,0.6), 0 24px 50px -18px rgba(96, 78, 40, 0.28);
        }
        [class*="st-key-subq"] {
            background: rgba(255,255,255,0.42);
            border: 1px solid rgba(255,255,255,0.8);
            border-radius: 20px;
            padding: 20px;
        }
        [class*="st-key-res_correct"]   { border-left: 7px solid #18a06b !important; }
        [class*="st-key-res_partial"]   { border-left: 7px solid #f0a400 !important; }
        [class*="st-key-res_incorrect"] { border-left: 7px solid #e05252 !important; }

        section[data-testid="stSidebar"] {
            background: rgba(255,255,255,0.42) !important;
            -webkit-backdrop-filter: blur(24px) saturate(150%);
            backdrop-filter: blur(24px) saturate(150%);
            border-right: 1.5px solid rgba(255,255,255,0.8) !important;
        }

        /* Inputs */
        [data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"],
        [data-baseweb="select"] > div {
            background: rgba(255,255,255,0.62) !important;
            border-radius: 16px !important;
            border-color: rgba(255,255,255,0.95) !important;
        }
        [data-baseweb="input"] [data-baseweb="base-input"],
        [data-baseweb="textarea"] [data-baseweb="base-input"] { background: transparent !important; }
        [data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {
            box-shadow: inset 0 1px 6px rgba(120, 100, 60, 0.16);
        }
        [data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within,
        [data-baseweb="select"] > div:focus-within { border-color: #b87900 !important; }
        /* Newer Streamlit versions */
        [data-testid="stTextInputRootElement"], [data-testid="stTextAreaRootElement"],
        [data-testid="stSelectbox"] [role="group"] {
            background: rgba(255,255,255,0.62) !important;
            border-radius: 16px !important;
            border-color: rgba(255,255,255,0.95) !important;
            box-shadow: inset 0 1px 6px rgba(120, 100, 60, 0.16);
        }
        [data-testid="stTextInputRootElement"]:focus-within, [data-testid="stTextAreaRootElement"]:focus-within,
        [data-testid="stSelectbox"] [role="group"]:focus-within { border-color: #b87900 !important; }
        input::placeholder { color: #6b675e !important; opacity: 1; }
        textarea { color: #2b2a27 !important; font-family: 'Fira Code', Consolas, 'Courier New', monospace !important; }

        /* Glossy yellow buttons */
        .stButton > button, .stDownloadButton > button, .stFormSubmitButton > button, a.gloss {
            display: inline-block;
            background: linear-gradient(180deg, #ffe873 0%, #ffd02b 45%, #fdb515 100%) !important;
            color: #3a2600 !important;
            font-weight: 600 !important;
            border: 1px solid rgba(255,255,255,0.8) !important;
            border-radius: 999px !important;
            padding: 11px 26px !important;
            text-decoration: none !important;
            box-shadow: inset 0 2px 3px rgba(255,255,255,0.85), inset 0 -4px 8px rgba(214,120,0,0.35),
                        0 10px 20px -8px rgba(190, 120, 0, 0.55) !important;
            transition: transform 0.2s ease;
        }
        .stButton > button:hover, .stDownloadButton > button:hover,
        .stFormSubmitButton > button:hover, a.gloss:hover { transform: translateY(-2px); }
        .stButton > button:focus-visible, .stFormSubmitButton > button:focus-visible, a.gloss:focus-visible {
            outline: 3px solid #7a4f00 !important; outline-offset: 2px;
        }

        /* Tables, code, messages */
        .dataframe { width: 100% !important; border-collapse: separate !important; border-spacing: 0;
            background: rgba(255,255,255,0.6) !important; border: 1px solid rgba(255,255,255,0.9) !important;
            border-radius: 14px; overflow: hidden; font-size: 14px !important; }
        .dataframe th { background: rgba(255, 214, 64, 0.38) !important; color: #2b2a27 !important;
            padding: 9px 12px !important; border: none !important; text-align: left !important; font-weight: 600; }
        .dataframe td { padding: 9px 12px !important; border: none !important;
            border-top: 1px solid rgba(120, 100, 60, 0.14) !important; color: #2b2a27 !important; }
        [data-testid="stCode"], [data-testid="stCode"] pre { background: rgba(255,255,255,0.62) !important; border-radius: 14px !important; }
        [data-testid="stAlertContainer"] { border-radius: 18px; }
        [data-testid="stImage"] img { border-radius: 16px; }
        [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: #57534a !important; opacity: 1 !important; }
        [class*="st-key-glass_head"] h1 { padding-top: 0; }
        .marks { color: #855200; font-weight: 600; }

        .hero { text-align: center; padding: 6px 0 14px; }
        .hero h1 { font-size: clamp(2.1rem, 6vw, 3.3rem); font-weight: 300 !important; padding: 0; }
        .hero p, .muted { color: #57534a; }
        .score { text-align: center; margin-bottom: 12px; }
        .score .num { font-size: 64px; font-weight: 300; line-height: 1.15; }
        .score .num span { font-size: 24px; color: #57534a; }
        .score .pct { font-size: 20px; font-weight: 600; color: #855200; }
        .credit { text-align: center; margin-top: 34px; padding: 18px !important; font-size: 14px; line-height: 1.55; color: #45423b; }
        .credit b { font-size: 16px; font-weight: 600; color: #2b2a27; }

        .phone-tip { display: none; }
        @media (max-width: 767px) { .phone-tip { display: block; margin: 0; color: #57534a; } }
        @media (max-width: 640px) {
            [data-testid="stAppViewContainer"]::before { width: 210px; height: 210px; right: -80px; top: 250px; }
            [class*="st-key-glass_head"] h1 { font-size: 2rem; }
            [data-testid="stForm"], .glass, [class*="st-key-glass"], [class*="st-key-res_"] { padding: 18px !important; border-radius: 22px !important; }
            [class*="st-key-subq"] { padding: 14px; }
        }
        @media (prefers-reduced-motion: reduce) { .stApp * { transition: none !important; } }
        </style>
    """, unsafe_allow_html=True)

def render_credit():
    st.markdown("""<div class="glass credit">Designed and developed by<br>
<b>Dr. Mohammad Nasir Abdullah</b><br>Senior Lecturer in Statistics<br>
Faculty of Computer and Mathematical Sciences<br>Universiti Teknologi MARA (UiTM)</div>""", unsafe_allow_html=True)

def render_drive_link():
    st.markdown("""<a class="gloss" href="https://drive.google.com/drive/folders/1BaEn7x30pS3TG2GOcjbBTil-oJldIt0x?usp=sharing" target="_blank">Open Google Drive Folder</a>
<p class="muted" style="margin-top:12px;font-size:14px;">Download the PDF above, then drag and drop it into the folder.</p>""", unsafe_allow_html=True)

# Initialize Session State Variables
if "student_name" not in st.session_state:
    st.session_state.student_name = ""
if "student_id" not in st.session_state:
    st.session_state.student_id = ""
if "selected_set_idx" not in st.session_state:
    st.session_state.selected_set_idx = None
if "session_active" not in st.session_state:
    st.session_state.session_active = False
if "session_finished" not in st.session_state:
    st.session_state.session_finished = False
if "start_time" not in st.session_state:
    st.session_state.start_time = None
if "current_question_idx" not in st.session_state:
    st.session_state.current_question_idx = 0
if "answers" not in st.session_state:
    st.session_state.answers = {} # key: (q_no, sub_no), value: text
if "grading_results" not in st.session_state:
    st.session_state.grading_results = {} # key: (q_no, sub_no), value: dict(score, max_marks, feedback)
if "elapsed_time" not in st.session_state:
    st.session_state.elapsed_time = 0
if "pdf_path" not in st.session_state:
    st.session_state.pdf_path = ""
if "upload_status" not in st.session_state:
    st.session_state.upload_status = ""

# Load configurations
config = load_config()
practice_data = load_practice_data()

# Inject styling
inject_custom_css()

# Timer: 60 minutes unless the practice set has its own limit
def time_limit_seconds():
    s = next((s for s in practice_data if s['practice_set'] == st.session_state.selected_set_idx), {})
    return s.get("time_limit_minutes", 60) * 60

# Render Timer component in sidebar
def render_timer():
    if st.session_state.session_active and st.session_state.start_time:
        elapsed = time.time() - st.session_state.start_time
        time_left = max(0, int(time_limit_seconds() - elapsed))
        
        # Check for auto-submit
        if time_left <= 0:
            st.session_state.elapsed_time = time_limit_seconds()
            st.session_state.session_active = False
            st.session_state.session_finished = True
            submit_quiz()
            st.rerun()
            
        # JS-based ticking timer
        with st.sidebar:
            st.components.v1.html(f"""
                <div style="background: linear-gradient(135deg, rgba(255,255,255,0.85), rgba(255,255,255,0.5));
                    border: 1.5px solid #fff; border-radius: 20px; padding: 9px; text-align: center;
                    font-family: Outfit, 'Segoe UI', -apple-system, sans-serif;">
                    <div style="font-size: 12px; color: #57534a; margin-bottom: 2px;">Time remaining</div>
                    <div id="countdown" style="font-size: 25px; font-weight: 600; color: #0f7a53; font-variant-numeric: tabular-nums;">--:--</div>
                </div>
                
                <script>
                    (function() {{
                        var timeLeft = {time_left};
                        var countdownEl = document.getElementById('countdown');
                        if (!countdownEl) return;
                        
                        function updateTimer() {{
                            if (timeLeft <= 0) {{
                                countdownEl.innerHTML = "00:00";
                                countdownEl.style.color = "#c81e1e";
                                clearInterval(timerInterval);
                                return;
                            }}
                            var mins = Math.floor(timeLeft / 60);
                            var secs = timeLeft % 60;
                            countdownEl.innerHTML = 
                                (mins < 10 ? "0" + mins : mins) + ":" + 
                                (secs < 10 ? "0" + secs : secs);
                            
                            if (timeLeft <= 300) {{ // less than 5 mins
                                countdownEl.style.color = "#c81e1e";
                            }} else if (timeLeft <= 900) {{ // less than 15 mins
                                countdownEl.style.color = "#a85400";
                            }} else {{
                                countdownEl.style.color = "#0f7a53";
                            }}
                            timeLeft--;
                        }}
                        
                        updateTimer();
                        var timerInterval = setInterval(updateTimer, 1000);
                    }})();
                </script>
            """, height=84)

        
        # Display student info in sidebar
        st.sidebar.markdown("---")
        st.sidebar.markdown(f"**Student Name:** {st.session_state.student_name}")
        st.sidebar.markdown(f"**Student ID:** {st.session_state.student_id}")
        st.sidebar.markdown(f"**Practice Set:** Set {st.session_state.selected_set_idx}")
        
        if st.sidebar.button("Submit & Finish Now"):
            st.session_state.elapsed_time = int(time.time() - st.session_state.start_time)
            st.session_state.session_active = False
            st.session_state.session_finished = True
            submit_quiz()
            st.rerun()

# Grade all questions and generate PDF
def submit_quiz():
    set_idx = st.session_state.selected_set_idx
    set_data = next((s for s in practice_data if s['practice_set'] == set_idx), None)
    if not set_data:
        return
        
    results = {}
    for q in set_data['questions']:
        q_no = q['question_no']
        for sq in q['subquestions']:
            sub_no = sq['sub_no']
            ans = st.session_state.answers.get((q_no, sub_no), "")
            score, max_m, feedback = grader.grade_question(set_idx, q_no, sub_no, ans)
            results[(q_no, sub_no)] = {
                "score": score,
                "max_marks": max_m,
                "feedback": feedback
            }
            
    st.session_state.grading_results = results
    
    # Generate PDF
    pdf_path = pdf_generator.generate_student_pdf(
        student_name=st.session_state.student_name,
        student_id=st.session_state.student_id,
        set_idx=set_idx,
        questions_data=set_data['questions'],
        student_answers=st.session_state.answers,
        grading_results=results,
        output_dir=WORKSPACE_DIR
    )
    st.session_state.pdf_path = pdf_path
    
    # Try Auto-Upload
    upload_url = config.get("google_apps_script_url", "").strip()
    if upload_url:
        try:
            with open(pdf_path, 'rb') as f:
                pdf_data = f.read()
                
            base64_pdf = base64.b64encode(pdf_data).decode('utf-8')
            filename = os.path.basename(pdf_path)
            
            payload = {
                "filename": filename,
                "mimeType": "application/pdf",
                "base64": base64_pdf
            }
            
            # Send file to Google Apps Script Web App
            response = requests.post(upload_url, json=payload, timeout=20)
            if response.status_code == 200:
                res_json = response.json()
                if res_json.get("success"):
                    st.session_state.upload_status = "SUCCESS"
                else:
                    st.session_state.upload_status = f"FAILED: {res_json.get('error')}"
            else:
                st.session_state.upload_status = f"FAILED: Server returned status {response.status_code}"
        except Exception as e:
            st.session_state.upload_status = f"FAILED: {str(e)}"
    else:
        st.session_state.upload_status = "NOT_CONFIGURED"

# Render Table Helper
def render_table(asset_table):
    headers = asset_table['headers']
    rows = asset_table['rows']
    
    # Render using st.markdown HTML for beautiful styling
    html = '<table class="dataframe"><thead><tr>'
    for h in headers:
        html += f'<th>{h}</th>'
    html += '</tr></thead><tbody>'
    for r in rows:
        html += '<tr>'
        for cell in r:
            html += f'<td>{cell}</td>'
        html += '</tr>'
    html += '</tbody></table>'
    st.markdown(html, unsafe_allow_html=True)


# ==========================================
# MAIN WORKFLOW
# ==========================================

# 1. REGISTRATION PAGE
if not st.session_state.session_active and not st.session_state.session_finished:
    st.markdown("<div class='hero'><h1>STA334 R Practice Portal</h1><p>Enter your details and choose a practice set to begin.</p></div>", unsafe_allow_html=True)
    
    with st.form("registration_form"):
        st.subheader("Student Details")
        
        name = st.text_input("Full Name (as in Identity Card):", placeholder="e.g. AHMAD BIN ABDULLAH").upper()
        student_id = st.text_input("Student ID Number:", placeholder="e.g. 2024123456")
        
        st.subheader("Select Practice Exercise")
        # Build practice set options from parsed JSON
        options = {}
        for s in practice_data:
            s_idx = s['practice_set']
            options[s_idx] = f"Practice Set {s_idx} - {s['focus'].replace('Focus: ', '')}"
            
        selected_set = st.selectbox(
            "Choose Practice Set:",
            options=list(options.keys()),
            format_func=lambda x: options[x]
        )
        
        
        # Submit Button
        submitted = st.form_submit_button("Start Practice Set")
        if submitted:
            if not name or not student_id:
                st.error("Please fill in both Name and Student ID before starting.")
            else:
                st.session_state.student_name = name
                st.session_state.student_id = student_id
                st.session_state.selected_set_idx = selected_set
                st.session_state.session_active = True
                st.session_state.start_time = time.time()
                st.session_state.current_question_idx = 0
                st.session_state.answers = {}
                st.session_state.grading_results = {}
                st.session_state.session_finished = False
                st.rerun()

    # Admin Configurations in Sidebar / Expander
    # Needs admin_password in the app's Secrets, so students cannot change
    # where the reports are sent.
    admin_password = get_secret("admin_password")
    if admin_password:
        st.markdown("---")
        with st.expander("Lecturer Admin & Upload Setup"):
            entered = st.text_input("Lecturer password:", type="password")
            if entered and entered != admin_password:
                st.error("Wrong password.")
            elif entered:
                st.markdown("Configure the **Google Apps Script Web App URL** to send student reports to your Google Drive folder.")
                new_url = st.text_input(
                    "Google Apps Script Web App URL:",
                    value=config.get("google_apps_script_url", ""),
                    placeholder="https://script.google.com/macros/s/.../exec"
                )
                if st.button("Save Admin Configuration"):
                    config["google_apps_script_url"] = new_url.strip()
                    save_config(config)
                    st.success("Google Apps Script URL saved successfully!")

# 2. QUIZ SESSION PAGE
elif st.session_state.session_active:
    render_timer()
    
    set_idx = st.session_state.selected_set_idx
    set_data = next((s for s in practice_data if s['practice_set'] == set_idx), None)
    
    if set_data:
        with st.container(key="glass_head"):
            st.title(set_data['title'])
            st.caption(f"{set_data['course']} | {set_data['focus']}")
            st.info(set_data['info'])
            st.markdown("<p class='phone-tip'>Tap » at the top left to see the timer.</p>", unsafe_allow_html=True)
        
        questions = set_data['questions']
        q_idx = st.session_state.current_question_idx
        q = questions[q_idx]
        
        with st.container(key=f"glass_q{q['question_no']}"):
            st.subheader(f"Question {q['question_no']} ({q['total_marks']} Marks)")
        
            # Render question context
            if q['context']:
                if q.get('context_md'):
                    st.markdown(q['context_md'])
                else:
                    st.markdown(f"<div style='font-style: italic; color: #45423b; line-height: 1.5; margin-bottom: 15px;'>{q['context']}</div>", unsafe_allow_html=True)
            
            # Render question level assets (Tables)
            for asset in q.get('assets', []):
                if asset['type'] == 'table':
                    st.write("**Reference Table/Dataset:**")
                    render_table(asset)
                    st.markdown("<br>", unsafe_allow_html=True)
                
            # Render subquestions
            for sq in q['subquestions']:
                sub_no = sq['sub_no']
                key = (q['question_no'], sub_no)
            
                # Introduction and dataset shared by a group of parts (a, b, c)
                if sq.get('stem'):
                    st.markdown(sq['stem'])
                    for asset in sq.get('stem_assets', []):
                        st.write(f"**{asset.get('label', 'Dataset:')}**")
                        render_table(asset)
                        st.markdown("<br>", unsafe_allow_html=True)
            
                with st.container(key=f"subq_{sub_no}"):
                    mark_word = "mark" if sq['marks'] == 1 else "marks"
                    if sq.get('text_md'):
                        st.markdown(f"**{sub_no})** {sq['text_md']}")
                        st.markdown(f"<span class='marks'>({sq['marks']} {mark_word})</span>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"**{sub_no}) {sq['text']}** <span class='marks'>({sq['marks']} {mark_word})</span>", unsafe_allow_html=True)
            
                    # Subquestion assets (e.g., expected output tables or charts/plots)
                    for asset in sq.get('assets', []):
                        if asset['type'] == 'table':
                            st.write("**Expected Output Table:**")
                            render_table(asset)
                        elif asset['type'] == 'image':
                            # Load and display local extracted image
                            img_p = os.path.join(WORKSPACE_DIR, asset['path'])
                            if os.path.exists(img_p):
                                st.image(img_p, caption="Reference Plot/Chart")
            
                    # Answer input
                    val = st.text_area(
                        "Type your R code or answer below:",
                        value=st.session_state.answers.get(key, ""),
                        key=f"input_{q['question_no']}_{sub_no}"
                    )
                    st.session_state.answers[key] = val
            
        
        # Navigation Buttons
        col1, col2, col3 = st.columns([1, 2, 1])
        with col1:
            if q_idx > 0:
                if st.button("← Previous Question"):
                    st.session_state.current_question_idx -= 1
                    st.rerun()
        with col3:
            if q_idx < len(questions) - 1:
                if st.button("Next Question →"):
                    st.session_state.current_question_idx += 1
                    st.rerun()
            else:
                if st.button("Finish Practice"):
                    st.session_state.elapsed_time = int(time.time() - st.session_state.start_time)
                    st.session_state.session_active = False
                    st.session_state.session_finished = True
                    submit_quiz()
                    st.rerun()

# 3. RESULTS & FEEDBACK REVIEW PAGE
elif st.session_state.session_finished:
    st.balloons()
    
    set_idx = st.session_state.selected_set_idx
    set_data = next((s for s in practice_data if s['practice_set'] == set_idx), None)
    
    st.markdown("<div class='hero'><h1>Practice Completed</h1><p>Your answers have been marked. Review your report below.</p></div>", unsafe_allow_html=True)
    
    # Calculate Score
    results = st.session_state.grading_results
    total_score = sum(res['score'] for res in results.values())
    total_max = sum(res['max_marks'] for res in results.values())
    pct = (total_score / total_max * 100) if total_max > 0 else 0.0
    
    # Score Card
    st.markdown(f"""<div class="glass score"><div class="muted">Overall score</div>
<div class="num">{total_score:.1f} <span>/ {total_max:.1f} marks</span></div>
<div class="pct">{pct:.1f}%</div>
<div class="muted">Time taken: {st.session_state.elapsed_time // 60}m {st.session_state.elapsed_time % 60}s</div></div>""", unsafe_allow_html=True)
    
    # PDF Download Section
    with st.container(key="glass_report"):
        st.subheader("Performance Report PDF & Submission")
    
        # Load PDF file for download button
        pdf_filename = os.path.basename(st.session_state.pdf_path)
        if os.path.exists(st.session_state.pdf_path):
            with open(st.session_state.pdf_path, "rb") as f:
                pdf_bytes = f.read()
            
            st.download_button(
                label="Download Official PDF Report",
                data=pdf_bytes,
                file_name=pdf_filename,
                mime="application/pdf"
            )
        else:
            st.warning("PDF file could not be generated. Please consult the lecturer.")
        
        st.markdown("<br>", unsafe_allow_html=True)
    
        # Google Drive upload status box
        if st.session_state.upload_status == "SUCCESS":
            st.success("✅ Success! Your PDF report has been automatically uploaded to the Lecturer's Google Drive.")
        elif st.session_state.upload_status == "NOT_CONFIGURED":
            st.info("ℹ️ Automated upload is disabled (Lecturer Google Apps Script URL is not set). Please submit manually.")
            render_drive_link()
        else:
            st.error(f"❌ Automated upload failed ({st.session_state.upload_status}). Please submit manually.")
            render_drive_link()
        
    
    # Review Question Details
    st.subheader("Review Question Details & Answers")
    if set_data:
        for q in set_data['questions']:
            q_no = q['question_no']
            st.markdown(f"### Question {q_no}")
            
            for sq in q['subquestions']:
                sub_no = sq['sub_no']
                key = (q_no, sub_no)
                res = results.get(key, {"score": 0.0, "max_marks": 0, "feedback": ""})
                
                score = res['score']
                max_m = res['max_marks']
                student_ans = st.session_state.answers.get(key, "").strip()
                ref_ans = sq.get('reference_answer', "").strip()
                
                # Choose styling card based on grade
                card_class = "correct-card" if score == max_m else ("partial-card" if score > 0 else "incorrect-card")
                status_icon = "✔" if score == max_m else ("⚠" if score > 0 else "✘")
                
                with st.container(key=f"res_{card_class}_{q_no}_{sub_no}"):
                    if sq.get('text_md'):
                        st.markdown(f"**{status_icon} Part {sub_no})** {sq['text_md']}")
                    else:
                        st.markdown(f"**{status_icon} Part {sub_no}) {sq['text']}**", unsafe_allow_html=True)
                
                    # Show answers side-by-side or stacked
                    st.write("**Your Answer:**")
                    st.code(student_ans if student_ans else "(Left blank)", language="R", wrap_lines=True)
                
                    # If wrong or partial, show reference answer
                    if score < max_m:
                        st.write("**Reference Answer:**")
                        st.code(ref_ans, language="R", wrap_lines=True)
                    
                    st.markdown(f"**Marks:** {score:.1f} / {max_m:.1f} &nbsp;&nbsp;|&nbsp;&nbsp; **Feedback:** {res['feedback'].replace('$', chr(92) + '$').replace('*', chr(92) + '*').replace('<', '&lt;')}", unsafe_allow_html=True)
                
    st.markdown("---")
    if st.button("Practice Another Set"):
        # Reset session state except configuration
        st.session_state.session_active = False
        st.session_state.session_finished = False
        st.session_state.selected_set_idx = None
        st.session_state.answers = {}
        st.session_state.grading_results = {}
        st.session_state.current_question_idx = 0
        st.session_state.elapsed_time = 0
        st.session_state.pdf_path = ""
        st.session_state.upload_status = ""
        st.rerun()

render_credit()
