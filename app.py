import streamlit as st
import requests
import json
import time
import sqlite3
import hashlib
import re
import urllib.parse
from datetime import datetime

# ============================================================
# AGENT OS v12.1 — BUG FIXED (SQLite column name error)
# Fix: template_json → plan_json column name corrected
# ============================================================

st.set_page_config(
    page_title="Agent OS v12.1",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded"
)

current_date = datetime.now().strftime('%B %d, %Y')

# ── PREMIUM CSS ──────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');
*, *::before, *::after { font-family: 'Syne', sans-serif !important; box-sizing: border-box; }
.stApp { background: #02040a; color: #e2e8f0; }
h1 { font-size: 2.4rem !important; font-weight: 800 !important;
     background: linear-gradient(135deg, #22d3ee, #818cf8, #f472b6);
     -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
.orchestrator-box { background: linear-gradient(135deg, #0c1425, #111827);
    border: 2px solid #22d3ee; border-radius: 14px; padding: 1.5rem; margin: 1rem 0;
    box-shadow: 0 0 30px rgba(34,211,238,0.1); }
.worker-box { background: #0f172a; border: 1px solid #1e293b;
    border-left: 4px solid #818cf8; border-radius: 10px;
    padding: 1.2rem 1.5rem; margin: 0.5rem 0; }
.react-step { background: #030712; border: 1px solid #1e293b;
    border-radius: 8px; padding: 0.8rem 1rem; margin: 0.3rem 0;
    font-family: 'JetBrains Mono', monospace; font-size: 0.82rem; }
.think-step { border-left: 3px solid #fbbf24; color: #fde68a; }
.act-step   { border-left: 3px solid #34d399; color: #a7f3d0; }
.obs-step   { border-left: 3px solid #818cf8; color: #c4b5fd; }
.final-step { border-left: 3px solid #f472b6; color: #fbcfe8; }
.metric-card { background:#0f172a; border:1px solid #1e293b; border-radius:10px; padding:1rem; text-align:center; }
.metric-val  { font-size:1.8rem; font-weight:800; color:#22d3ee; font-family:'JetBrains Mono'; }
.metric-lbl  { font-size:0.72rem; color:#64748b; margin-top:4px; }
.final-output-box { background: linear-gradient(135deg, #052e16, #0a1628);
    border: 2px solid #34d399; border-radius: 14px; padding: 1.5rem; margin: 1rem 0;
    white-space: pre-wrap; font-size: 0.95rem; line-height: 1.7; }
.stButton > button { background: linear-gradient(135deg, #0ea5e9, #6366f1) !important;
    color: white !important; border: none !important; border-radius: 10px !important;
    font-weight: 700 !important; font-size: 1rem !important; padding: 0.65rem 1.5rem !important; }
section[data-testid="stSidebar"] { background: #010409 !important; border-right: 1px solid #1e293b; }
.stTextArea textarea { background: #0f172a !important; color: #e2e8f0 !important; border: 1px solid #1e3a5f !important; border-radius: 10px !important; }
.stTextInput input   { background: #0f172a !important; color: #e2e8f0 !important; border: 1px solid #1e3a5f !important; border-radius: 8px !important; }
hr { border-color: #1e293b !important; }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════
# DATABASE — FIXED: DROP OLD TABLE, RECREATE WITH CORRECT COLS
# ══════════════════════════════════════════════════════════════

def init_db():
    conn = sqlite3.connect('agent_os.db')
    c = conn.cursor()

    # Users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT
        )
    ''')

    # ── FIX: Check if history table has correct columns ──────
    # If old table exists with wrong column, drop and recreate
    c.execute("PRAGMA table_info(history)")
    cols = [row[1] for row in c.fetchall()]

    if cols and 'plan_json' not in cols:
        # Old table with wrong column name — recreate it
        c.execute('DROP TABLE IF EXISTS history')

    c.execute('''
        CREATE TABLE IF NOT EXISTS history (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            username     TEXT,
            task         TEXT,
            date         TEXT,
            plan_json    TEXT
        )
    ''')

    conn.commit()
    conn.close()


def make_hash(p):
    return hashlib.sha256(p.encode()).hexdigest()


def add_user(u, p):
    conn = sqlite3.connect('agent_os.db')
    c = conn.cursor()
    c.execute('INSERT INTO users VALUES (?,?)', (u, make_hash(p)))
    conn.commit()
    conn.close()


def login_user(u, p):
    conn = sqlite3.connect('agent_os.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE username=? AND password=?', (u, make_hash(p)))
    d = c.fetchall()
    conn.close()
    return d


def save_history(username, task, plan):
    try:
        conn = sqlite3.connect('agent_os.db')
        c = conn.cursor()
        c.execute(
            'INSERT INTO history (username, task, date, plan_json) VALUES (?,?,?,?)',
            (username, task, current_date, json.dumps(plan))
        )
        conn.commit()
        conn.close()
    except Exception as e:
        pass  # History save fail hone pe app crash nahi hoga


def get_history(username):
    try:
        conn = sqlite3.connect('agent_os.db')
        c = conn.cursor()
        c.execute(
            'SELECT id, task, date, plan_json FROM history WHERE username=? ORDER BY id DESC LIMIT 5',
            (username,)
        )
        d = c.fetchall()
        conn.close()
        return d
    except Exception:
        return []   # ← MAIN FIX: Error aaye to empty list return karo, crash nahi


# Initialize DB
init_db()


def extract_json(text):
    match = re.search(r'\{.*\}', text, re.DOTALL)
    return match.group(0) if match else "{}"


# ── LOGIN ────────────────────────────────────────────────────
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False

if not st.session_state['logged_in']:
    _, col, _ = st.columns([1, 2, 1])
    with col:
        st.title("🧠 Agent OS v12.1")
        st.caption("The True n8n Killer — Fixed & Stable")
        st.markdown("")
        mode = st.selectbox("", ["Login", "Sign Up"])
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        if mode == "Sign Up" and st.button("Create Account"):
            try:
                add_user(u, p)
                st.success("✅ Account created! Please login.")
            except Exception:
                st.error("Username already taken.")
        elif mode == "Login" and st.button("Login →"):
            if login_user(u, p):
                st.session_state.update({'logged_in': True, 'username': u})
                st.rerun()
            else:
                st.error("Wrong credentials.")
    st.stop()

# ══════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown(f"## 👤 {st.session_state['username']}")
    if st.button("Logout"):
        st.session_state['logged_in'] = False
        st.rerun()

    st.markdown("---")
    st.markdown("## 🧠 AI Engine")
    engine = st.selectbox("Choose Engine:", [
        "🆓 Groq FREE (Llama-3.3-70b)",
        "🆓 Claude Sonnet (FREE tier)",
        "💎 Claude Opus (PAID — Best quality)"
    ])

    st.markdown("---")
    st.markdown("## 🔑 API Keys")
    groq_key_1   = st.text_input("Groq Key 1",      type="password", value=st.secrets.get("GROQ_API_KEY",      ""))
    groq_key_2   = st.text_input("Groq Key 2",      type="password", value=st.secrets.get("GROQ_API_KEY_2",    ""))
    claude_key   = st.text_input("Claude API Key",  type="password", value=st.secrets.get("ANTHROPIC_API_KEY", ""))
    tavily_key   = st.text_input("Tavily (Search)", type="password", value=st.secrets.get("TAVILY_KEY",        ""))
    telegram_bot = st.text_input("Telegram Bot",    type="password", value=st.secrets.get("TELEGRAM_BOT_TOKEN",""))
    telegram_id  = st.text_input("Telegram ID",                      value=st.secrets.get("TELEGRAM_CHAT_ID",  ""))

    st.markdown("---")
    n_workers = st.slider("Number of Worker Agents", 2, 8, 3)

    st.markdown("---")
    st.markdown("## 📂 History")
    history = get_history(st.session_state['username'])
    if history:
        for hid, task, date, plan_json in history:
            with st.expander(f"📅 {date[:6]} — {task[:20]}..."):
                if st.button("Load", key=f"h_{hid}"):
                    try:
                        st.session_state.update({
                            'plan': json.loads(plan_json),
                            'stage': 2
                        })
                        st.session_state.pop('results', None)
                        st.rerun()
                    except Exception:
                        st.error("Could not load this history item.")
    else:
        st.caption("No history yet.")

# ══════════════════════════════════════════════════════════════
# AI CALLERS
# ══════════════════════════════════════════════════════════════

def call_groq(prompt, json_mode=False):
    keys   = [k for k in [groq_key_1, groq_key_2] if k]
    models = ["llama-3.3-70b-versatile", "llama3-8b-8192", "gemma2-9b-it"]
    if not keys: return "ERROR: No Groq key."
    for model in models:
        for key in keys:
            for _ in range(2):
                try:
                    data = {
                        "model": model, "max_tokens": 2000,
                        "messages": [{"role": "user", "content": prompt}]
                    }
                    if json_mode: data["response_format"] = {"type": "json_object"}
                    r = requests.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                        json=data, timeout=40
                    ).json()
                    if 'choices' in r:
                        time.sleep(0.8)
                        return r['choices'][0]['message']['content']
                    if 'error' in r and 'rate' in str(r['error']).lower():
                        time.sleep(5)
                except Exception:
                    time.sleep(1)
    return "ERROR: Groq exhausted."


def call_claude(prompt, use_opus=False):
    if not claude_key:
        return "ERROR: No Claude key. Get free at console.anthropic.com"
    model = "claude-opus-4-5-20251001" if use_opus else "claude-sonnet-4-6"
    for _ in range(3):
        try:
            r = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": claude_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json"
                },
                json={
                    "model": model, "max_tokens": 2000,
                    "messages": [{"role": "user", "content": prompt}]
                },
                timeout=60
            ).json()
            if 'content' in r: return r['content'][0]['text']
            if 'error'   in r:
                if 'rate' in str(r['error']).lower(): time.sleep(5)
                else: return f"Claude error: {r['error'].get('message','unknown')}"
        except Exception:
            time.sleep(2)
    return "ERROR: Claude unavailable."


def call_ai(prompt, json_mode=False):
    if "Opus" in engine:
        out = call_claude(prompt, use_opus=True)
        return extract_json(out) if json_mode else out
    elif "Sonnet" in engine:
        out = call_claude(prompt, use_opus=False)
        return extract_json(out) if json_mode else out
    else:
        return call_groq(prompt, json_mode)


def search_web(query):
    if not tavily_key:
        return "(No Tavily key — AI uses trained knowledge)"
    try:
        r = requests.post("https://api.tavily.com/search", json={
            "api_key": tavily_key,
            "query": f"{query} {current_date}",
            "search_depth": "advanced",
            "max_results": 6,
            "include_answer": True
        }, timeout=20).json()
        parts = []
        if r.get("answer"): parts.append(f"📌 Summary: {r['answer']}")
        for res in r.get("results", [])[:5]:
            parts.append(f"[{res['title']}]: {res['content'][:350]}")
        return "\n\n".join(parts) if parts else "No results."
    except Exception as e:
        return f"Search failed: {e}"

# ══════════════════════════════════════════════════════════════
# ORCHESTRATOR
# ══════════════════════════════════════════════════════════════

def run_orchestrator(user_task, n_workers):
    prompt = f"""
You are a Master Orchestrator AI.
Date: {current_date}
USER GOAL: "{user_task}"

Design EXACTLY {n_workers} specialized Worker Agents as a CHAIN.
Each worker passes output to next. Last worker produces COMPLETE FINAL DELIVERABLE.

Return ONLY valid JSON:
{{
  "orchestrator_plan": "One sentence plan",
  "final_deliverable": "Exact description of final output",
  "workers": [
    {{
      "id": 1,
      "specialty": "Expert in X",
      "name": "Worker name",
      "task": "Exactly what to produce — be specific",
      "input_from": "User goal",
      "output_produces": "What this produces",
      "needs_search": true,
      "free_tool": "Specific free tool",
      "paid_tool": "Real API name",
      "paid_cost": "₹X",
      "paid_benefit": "Why paid is better"
    }}
  ]
}}

RULES:
1. Last worker MUST write COMPLETE ready-to-use content (full blogs, full scripts — not outlines)
2. Workers must be genuinely specialized — not all doing same thing
3. Each worker builds on previous worker's output
"""
    raw = call_ai(prompt, json_mode=True)
    try:
        parsed = json.loads(extract_json(raw))
        # Add total_workers reference to each worker
        workers = parsed.get('workers', [])
        for w in workers:
            w['total_workers'] = len(workers)
        parsed['workers'] = workers
        return parsed
    except Exception:
        return None

# ══════════════════════════════════════════════════════════════
# WORKER REACT LOOP
# ══════════════════════════════════════════════════════════════

def run_worker_react(worker, task, prev_output, live_data, is_paid):
    tool    = worker['paid_tool'] if is_paid else worker['free_tool']
    is_last = worker['id'] == worker.get('total_workers', 99)
    steps   = []

    # THINK
    think_prompt = f"""
DATE: {current_date}
YOU ARE: {worker['name']} — {worker['specialty']}
YOUR TASK: {worker['task']}
PREVIOUS WORKER OUTPUT: {prev_output[:800] if prev_output else 'None — you are first'}
ORIGINAL GOAL: {task}

THINK: What key elements do you need to produce? Write 3-4 specific bullet points.
"""
    thinking = call_ai(think_prompt)
    steps.append(("THINK 🧠", thinking, "think-step"))
    time.sleep(0.7)

    # ACT
    action_prompt = f"""
DATE: {current_date}
YOU ARE: {worker['name']} — {worker['specialty']}
TOOL: {tool}
TASK: {worker['task']}
YOUR THINKING: {thinking[:500]}
LIVE DATA: {live_data[:800] if live_data else 'None'}
PREVIOUS OUTPUT: {prev_output[:800] if prev_output else 'None'}

ACT: {"Write the COMPLETE FINAL DELIVERABLE. Full content, full paragraphs. Ready to copy-paste. No outlines, no 'etc.'" if is_last else "Write your specialized analysis. Be specific, use real data."}
"""
    action_out = call_ai(action_prompt)
    steps.append(("ACT ⚡", action_out, "act-step"))
    time.sleep(0.7)

    # OBSERVE
    observe_prompt = f"""
TASK: {task}
WORKER: {worker['name']}
DRAFT: {action_out[:600]}

Check: Is this specific (not generic)? Complete? Uses real data?
Reply ONLY: "QUALITY: GOOD" OR "QUALITY: NEEDS IMPROVEMENT: [fix this]"
"""
    observation = call_ai(observe_prompt)
    steps.append(("OBSERVE 👁️", observation, "obs-step"))
    time.sleep(0.7)

    # FIX if needed
    if "NEEDS IMPROVEMENT" in observation:
        fix = observation.split("NEEDS IMPROVEMENT:")[-1].strip() if "NEEDS IMPROVEMENT:" in observation else "improve quality"
        fix_prompt = f"""
DATE: {current_date}
YOU ARE: {worker['name']}
ORIGINAL DRAFT: {action_out[:800]}
FIX NEEDED: {fix}
LIVE DATA: {live_data[:500] if live_data else 'None'}

Write the IMPROVED COMPLETE final output. Full content, ready to use.
"""
        final_output = call_ai(fix_prompt)
    else:
        final_output = action_out

    steps.append(("FINAL ✅", final_output, "final-step"))
    return final_output, steps


def send_telegram_files(results, task):
    if not telegram_bot or not telegram_id: return False
    try:
        requests.post(
            f"https://api.telegram.org/bot{telegram_bot}/sendMessage",
            json={"chat_id": telegram_id,
                  "text": f"🧠 *Agent OS v12.1*\n📅 {current_date}\n💡 {task}",
                  "parse_mode": "Markdown"}, timeout=10
        )
        for r in results:
            content = f"# {r['name']}\n\n{r['output']}".encode('utf-8')
            requests.post(
                f"https://api.telegram.org/bot{telegram_bot}/sendDocument",
                data={'chat_id': telegram_id, 'caption': r['name']},
                files={'document': (f"{r['name'].replace(' ','_')}.md", content)},
                timeout=15
            )
        return True
    except Exception:
        return False

# ══════════════════════════════════════════════════════════════
# MAIN APP
# ══════════════════════════════════════════════════════════════

st.title("🧠 Agent OS v12.1")
engine_short = "Groq FREE" if "Groq" in engine else ("Claude Opus" if "Opus" in engine else "Claude Sonnet")

c1, c2, c3, c4 = st.columns(4)
for col, val, lbl in [
    (c1, "v12.1",       "Version — Fixed"),
    (c2, current_date,  "Date"),
    (c3, engine_short,  "AI Engine"),
    (c4, f"{n_workers}x","Workers")
]:
    col.markdown(f'<div class="metric-card"><div class="metric-val">{val}</div><div class="metric-lbl">{lbl}</div></div>', unsafe_allow_html=True)

st.markdown("")

# ── STAGE 1 ──────────────────────────────────────────────────
st.markdown("## 💡 Stage 1: Apna Idea Likho")
st.caption("Kuch bhi — blogs, scripts, leads, analysis — system khud banayega")

user_task = st.text_area("", height=120, placeholder=(
    "Examples:\n"
    "• Viral Instagram video script aur 2 detailed GMB blogs banao cardiologist ke liye\n"
    "• Delhi ke top 50 clinics dhundho aur outreach emails likho\n"
    "• Nifty 50 ka detailed market analysis karo\n"
    "• Competitor pricing research karo aur report banao"
))

c1, _ = st.columns([1, 5])
with c1:
    go = st.button("🏗️ Design Agent Chain", use_container_width=True)

if go:
    if not (groq_key_1 or claude_key):
        st.error("⚠️ Koi bhi ek API key sidebar mein daalein!")
    elif not user_task.strip():
        st.error("⚠️ Pehle idea likho!")
    else:
        with st.spinner("🧠 Orchestrator planning your agent chain..."):
            plan = run_orchestrator(user_task, n_workers)
        if not plan or not plan.get('workers'):
            st.error("Planning failed. Please retry.")
        else:
            st.session_state.update({
                'plan': plan, 'task': user_task,
                'stage': 2, 'results': None
            })
            save_history(st.session_state['username'], user_task, plan)
            st.rerun()

# ── STAGE 2 ──────────────────────────────────────────────────
if st.session_state.get('stage', 0) >= 2 and 'plan' in st.session_state:
    plan    = st.session_state['plan']
    workers = plan.get('workers', [])
    task    = st.session_state.get('task', '')

    st.markdown("---")
    st.markdown("## 🎯 Stage 2: Orchestrator Plan")

    st.markdown(f"""
<div class="orchestrator-box">
<div style="color:#22d3ee;font-weight:800;font-size:1.1rem;margin-bottom:8px;">🧠 Orchestrator Analysis</div>
<div style="color:#e2e8f0;margin-bottom:6px;"><strong>Plan:</strong> {plan.get('orchestrator_plan','')}</div>
<div style="color:#34d399;"><strong>Final Deliverable:</strong> {plan.get('final_deliverable','')}</div>
</div>
""", unsafe_allow_html=True)

    st.markdown("### ⚙️ Configure Workers")
    selections = {}
    total_cost = 0

    for i, w in enumerate(workers):
        is_last  = (i == len(workers) - 1)
        cost_num = 0
        try:
            digits = ''.join(filter(str.isdigit, w.get('paid_cost', '0')))
            cost_num = int(digits) if digits else 0
        except Exception:
            pass

        st.markdown(f"""
<div class="worker-box">
<span style="color:#818cf8;font-size:0.75rem;font-weight:700;">WORKER {w['id']}</span>
{"<span style='background:#052e16;color:#34d399;padding:2px 8px;border-radius:999px;font-size:0.7rem;margin-left:8px;'>FINAL</span>" if is_last else ""}
<div style="color:#f0f4ff;font-weight:700;font-size:1.05rem;margin-top:2px;">{w['name']}</div>
<div style="color:#94a3b8;font-size:0.82rem;">{w['specialty']}</div>
<div style="color:#cbd5e1;font-size:0.88rem;margin-top:6px;"><strong>Task:</strong> {w['task']}</div>
<div style="color:#4ade80;font-size:0.82rem;margin-top:4px;">📤 {w['output_produces']}</div>
</div>
""", unsafe_allow_html=True)

        col_free, _, col_paid = st.columns([5, 1, 5])
        with col_free:
            st.markdown(f'<div style="background:#052e16;border:1px solid #166534;border-radius:8px;padding:0.7rem;"><div style="color:#4ade80;font-weight:700;font-size:0.82rem;">🆓 FREE — {w["free_tool"]}</div></div>', unsafe_allow_html=True)
        with col_paid:
            st.markdown(f'<div style="background:#1e1b4b;border:1px solid #4338ca;border-radius:8px;padding:0.7rem;"><div style="color:#a5b4fc;font-weight:700;font-size:0.82rem;">💎 PAID — {w["paid_tool"]} ({w["paid_cost"]})</div><div style="color:#c4b5fd;font-size:0.76rem;margin-top:3px;">{w["paid_benefit"]}</div></div>', unsafe_allow_html=True)

        choice = st.radio("", [
            f"🆓 Free ({w['free_tool']})",
            f"💎 Paid ({w['paid_tool']} — {w['paid_cost']})"
        ], key=f"w_{i}", horizontal=True)

        is_paid = "Paid" in choice
        selections[i] = is_paid
        if is_paid:
            total_cost += cost_num
            url = f"https://www.google.com/search?q={urllib.parse.quote(w['paid_tool'] + ' API signup')}"
            st.markdown(f"[🔗 Get {w['paid_tool']}]({url})")

        if not is_last:
            st.markdown("<div style='text-align:center;font-size:1.5rem;color:#818cf8;margin:4px 0;'>↓</div>", unsafe_allow_html=True)

    st.markdown("---")
    c1, c2, c3 = st.columns(3)
    c1.markdown(f'<div class="metric-card"><div class="metric-val">₹{total_cost}</div><div class="metric-lbl">Cost/Run</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="metric-card"><div class="metric-val">{sum(1 for v in selections.values() if not v)}</div><div class="metric-lbl">Free Workers</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="metric-card"><div class="metric-val">{sum(1 for v in selections.values() if v)}</div><div class="metric-lbl">Paid Workers</div></div>', unsafe_allow_html=True)

    if total_cost == 0:
        st.success("✅ 100% FREE run!")

    st.markdown("")
    c1, _ = st.columns([1, 5])
    with c1:
        if st.button("🚀 Run Agent Chain!", use_container_width=True):
            st.session_state.update({'selections': selections, 'stage': 3})
            st.session_state.pop('results', None)
            st.rerun()

# ── STAGE 3 ──────────────────────────────────────────────────
if st.session_state.get('stage', 0) >= 3 and st.session_state.get('results') is None:
    plan       = st.session_state['plan']
    workers    = plan.get('workers', [])
    task       = st.session_state['task']
    selections = st.session_state.get('selections', {})

    st.markdown("---")
    st.markdown("## ⚙️ Stage 3: ReAct Chain Running...")

    with st.status("🌐 Master Search...", expanded=False) as ss:
        live_data = search_web(task)
        ss.update(label=f"✅ Live data ready ({len(live_data)} chars)", state="complete")

    progress    = st.progress(0)
    prev_output = ""
    results     = []
    tele_msg    = f"🧠 *Agent OS v12.1*\n📅 {current_date}\n💡 {task}\n\n"

    for i, worker in enumerate(workers):
        is_paid = selections.get(i, False)
        tool    = worker['paid_tool'] if is_paid else worker['free_tool']
        is_last = (i == len(workers) - 1)

        with st.status(f"⚙️ Worker {worker['id']}: {worker['name']} ({tool})", expanded=True) as ws:
            final_output, react_steps = run_worker_react(
                worker, task, prev_output, live_data, is_paid
            )
            for step_name, step_content, step_class in react_steps:
                truncated = step_content[:300] + "..." if len(step_content) > 300 else step_content
                st.markdown(f'<div class="react-step {step_class}"><strong>{step_name}</strong><br/><span style="font-size:0.8rem;">{truncated}</span></div>', unsafe_allow_html=True)
            ws.update(label=f"✅ Worker {worker['id']}: {worker['name']} — Done", state="complete")

        results.append({
            "id": worker['id'], "name": worker['name'],
            "specialty": worker['specialty'], "tool": tool,
            "is_last": is_last, "output": final_output,
            "react_steps": react_steps
        })
        prev_output = final_output
        tele_msg   += f"*Worker {worker['id']}: {worker['name']}*\n{final_output[:300]}...\n\n"
        progress.progress((i + 1) / len(workers))
        time.sleep(1.0)

    st.session_state['results']  = results
    st.session_state['tele_msg'] = tele_msg
    st.rerun()

# ── STAGE 4 ──────────────────────────────────────────────────
if st.session_state.get('results'):
    results  = st.session_state['results']
    plan     = st.session_state.get('plan', {})
    task     = st.session_state.get('task', '')
    tele_msg = st.session_state.get('tele_msg', '')

    st.markdown("---")
    st.markdown(f"## 🎯 Final Output: {plan.get('final_deliverable','Complete Result')}")

    final_r = [r for r in results if r['is_last']]
    if final_r:
        st.markdown(f"### ✅ {final_r[0]['name']} — Complete Deliverable")
        st.markdown(f'<div class="final-output-box">{final_r[0]["output"]}</div>', unsafe_allow_html=True)

    st.markdown("### 🔗 All Worker Outputs")
    for r in results:
        label = "🎯 FINAL — " if r['is_last'] else ""
        with st.expander(f"Worker {r['id']}: {label}{r['name']} ({r['tool']})"):
            st.markdown(r['output'])

    st.markdown("---")
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("📱 Telegram", use_container_width=True):
            ok = send_telegram_files(results, task)
            if ok: st.success("✅ Sent!"); st.balloons()
            else:  st.error("❌ Failed — check Telegram keys")
    with c2:
        full = f"AGENT OS v12.1\nTask: {task}\nDate: {current_date}\n\n"
        full += "\n\n".join([f"=== Worker {r['id']}: {r['name']} ===\n{r['output']}" for r in results])
        st.download_button("⬇️ Download", data=full,
            file_name=f"agent_os_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
            mime="text/plain", use_container_width=True)
    with c3:
        if st.button("🔄 New Task", use_container_width=True):
            for k in ['plan','task','stage','selections','results','tele_msg']:
                st.session_state.pop(k, None)
            st.rerun()
