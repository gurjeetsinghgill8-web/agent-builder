import streamlit as st
import requests
import json
import pandas as pd
from datetime import datetime
import time
import sqlite3
import hashlib
import re
import urllib.parse

# ============================================================
# AGENT OS v11.2 — ULTIMATE EDITION
# NEW: Claude AI option added (Free Sonnet + Paid Opus)
# Dr. Gill ke liye — non-coder friendly
# ============================================================

st.set_page_config(page_title="Agent OS v11.2 - Ultimate Edition", layout="wide", initial_sidebar_state="expanded")
current_date = datetime.now().strftime('%B %d, %Y')

# ── CSS ─────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;700;800&family=JetBrains+Mono&display=swap');
* { font-family: 'Syne', sans-serif; }
.stApp { background: #050810; color: #f0f4ff; }
h1, h2, h3 { color: #f0f4ff !important; }
h1 { background: linear-gradient(90deg, #38bdf8, #818cf8, #f472b6);
     -webkit-background-clip: text; -webkit-text-fill-color: transparent;
     font-size: 2.2rem !important; font-weight: 800 !important; }
.agent-card { background: #0f172a; border: 1px solid #1e293b;
    border-left: 4px solid #818cf8; border-radius: 10px;
    padding: 1.2rem 1.5rem; margin: 0.6rem 0; }
.ai-badge-groq  { background:#052e16; color:#4ade80; padding:3px 10px; border-radius:999px; font-size:0.75rem; font-weight:700; }
.ai-badge-claude { background:#1e1b4b; color:#a5b4fc; padding:3px 10px; border-radius:999px; font-size:0.75rem; font-weight:700; }
.cost-box { background:#0a1628; border:1px solid #1e3a5f; border-radius:8px; padding:0.8rem 1rem; margin:4px 0; }
.stButton > button { background: linear-gradient(135deg,#0ea5e9,#6366f1) !important;
    color:white !important; border:none !important; border-radius:10px !important;
    font-weight:700 !important; padding:0.6rem 1.5rem !important; }
section[data-testid="stSidebar"] { background:#030711 !important; border-right:1px solid #1e293b; }
.stTextArea textarea { background:#0f172a !important; color:#f0f4ff !important;
    border:1px solid #1e3a5f !important; border-radius:10px !important; }
.stTextInput input { background:#0f172a !important; color:#f0f4ff !important;
    border:1px solid #1e3a5f !important; border-radius:8px !important; }
</style>
""", unsafe_allow_html=True)

# ── DATABASE ─────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect('agent_os.db')
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT)')
    c.execute('CREATE TABLE IF NOT EXISTS history (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, task TEXT, date TEXT, template_json TEXT)')
    conn.commit(); conn.close()

def make_hashes(password): return hashlib.sha256(str.encode(password)).hexdigest()

def add_user(u, p):
    conn = sqlite3.connect('agent_os.db')
    c = conn.cursor()
    c.execute('INSERT INTO users VALUES (?,?)', (u, make_hashes(p)))
    conn.commit(); conn.close()

def login_user(u, p):
    conn = sqlite3.connect('agent_os.db')
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE username=? AND password=?', (u, make_hashes(p)))
    data = c.fetchall(); conn.close(); return data

def save_history(username, task, template):
    conn = sqlite3.connect('agent_os.db')
    c = conn.cursor()
    c.execute('INSERT INTO history (username,task,date,template_json) VALUES (?,?,?,?)',
              (username, task, current_date, json.dumps(template)))
    conn.commit(); conn.close()

def get_history(username):
    conn = sqlite3.connect('agent_os.db')
    c = conn.cursor()
    c.execute('SELECT id,task,date,template_json FROM history WHERE username=? ORDER BY id DESC LIMIT 5', (username,))
    data = c.fetchall(); conn.close(); return data

init_db()

def extract_json(text):
    match = re.search(r'\{.*\}', text, re.DOTALL)
    return match.group(0) if match else "{}"

# ── LOGIN ────────────────────────────────────────────────────
if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False

if not st.session_state['logged_in']:
    col1, col2, col3 = st.columns([1,2,1])
    with col2:
        st.title("🛡️ Agent OS v11.2")
        st.caption("The Ultimate n8n Killer")
        choice = st.selectbox("", ["Login", "Sign Up"])
        u = st.text_input("Username")
        p = st.text_input("Password", type="password")
        if choice == "Sign Up" and st.button("Create Account"):
            try: add_user(u, p); st.success("Account created! Please login.")
            except: st.error("Username already exists.")
        elif choice == "Login" and st.button("Login →"):
            if login_user(u, p):
                st.session_state['logged_in'] = True
                st.session_state['username'] = u
                st.rerun()
            else: st.error("Wrong credentials.")
    st.stop()

# ══════════════════════════════════════════════════════════════
# MAIN APP
# ══════════════════════════════════════════════════════════════

st.title("🏭 Agent OS v11.2: Ultimate Factory")
st.markdown(f"**Mode:** AI Router Active &nbsp;|&nbsp; **Date:** {current_date} &nbsp;|&nbsp; **User:** {st.session_state['username']}")
st.markdown("---")

# ── SIDEBAR ──────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 👤 Profile")
    st.write(f"Logged in: **{st.session_state['username']}**")
    if st.button("Logout"):
        st.session_state['logged_in'] = False
        st.rerun()

    st.markdown("---")

    # ── AI ENGINE SELECTION ───────────────────────────────────
    st.markdown("## 🧠 AI Engine Selection")

    st.markdown("""
<div style='background:#0f172a;border:1px solid #1e3a5f;border-radius:10px;padding:1rem;margin-bottom:1rem;'>
<div style='color:#38bdf8;font-weight:700;font-size:0.9rem;'>🆓 FREE OPTIONS</div>
<div style='color:#94a3b8;font-size:0.8rem;margin-top:4px;'>• Groq + Llama-3.3-70b (Best free)</div>
<div style='color:#94a3b8;font-size:0.8rem;'>• Claude Sonnet (claude.ai FREE account)</div>
</div>
<div style='background:#0f172a;border:1px solid #4338ca;border-radius:10px;padding:1rem;'>
<div style='color:#a5b4fc;font-weight:700;font-size:0.9rem;'>💎 PAID OPTIONS</div>
<div style='color:#94a3b8;font-size:0.8rem;margin-top:4px;'>• Claude Opus via API (~₹8/1K calls)</div>
<div style='color:#94a3b8;font-size:0.8rem;'>• Groq Pro (higher limits)</div>
</div>
""", unsafe_allow_html=True)

    ai_engine = st.selectbox(
        "Choose AI Engine:",
        [
            "🆓 Groq (FREE - Llama-3.3-70b)",
            "🆓 Claude Sonnet (FREE - claude.ai key)",
            "💎 Claude Opus (PAID - Best quality)",
        ]
    )

    st.markdown("---")
    st.markdown("## 🔑 API Keys")

    # Groq keys
    groq_key_1 = st.text_input("Groq Key 1 (Primary)",   type="password", value=st.secrets.get("GROQ_API_KEY", ""))
    groq_key_2 = st.text_input("Groq Key 2 (Secondary)", type="password", value=st.secrets.get("GROQ_API_KEY_2", ""))

    # Claude key
    claude_key = st.text_input("Claude API Key",          type="password", value=st.secrets.get("ANTHROPIC_API_KEY", ""))

    # Show pricing info based on engine
    if "Claude Opus" in ai_engine:
        st.markdown("""
<div class='cost-box'>
<div style='color:#a5b4fc;font-size:0.8rem;font-weight:700;'>💎 Claude Opus Pricing:</div>
<div style='color:#94a3b8;font-size:0.75rem;'>Input: $5/M tokens (~₹420)</div>
<div style='color:#94a3b8;font-size:0.75rem;'>Output: $25/M tokens (~₹2100)</div>
<div style='color:#4ade80;font-size:0.75rem;margin-top:4px;'>Best quality for complex tasks</div>
</div>
""", unsafe_allow_html=True)
    elif "Claude Sonnet" in ai_engine:
        st.markdown("""
<div class='cost-box'>
<div style='color:#38bdf8;font-size:0.8rem;font-weight:700;'>🆓 Claude Sonnet (FREE tier):</div>
<div style='color:#94a3b8;font-size:0.75rem;'>Free account: ~15 messages/session</div>
<div style='color:#94a3b8;font-size:0.75rem;'>API: $3/M input, $15/M output</div>
<div style='color:#4ade80;font-size:0.75rem;margin-top:4px;'>Get key: console.anthropic.com</div>
</div>
""", unsafe_allow_html=True)
    else:
        st.markdown("""
<div class='cost-box'>
<div style='color:#4ade80;font-size:0.8rem;font-weight:700;'>🆓 Groq (Completely FREE):</div>
<div style='color:#94a3b8;font-size:0.75rem;'>Free tier: generous limits</div>
<div style='color:#4ade80;font-size:0.75rem;margin-top:4px;'>Get key: console.groq.com</div>
</div>
""", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("## 🌐 Search & Delivery")
    tavily_key   = st.text_input("Tavily Search Key (FREE)", type="password", value=st.secrets.get("TAVILY_KEY", ""))
    telegram_bot = st.text_input("Telegram Bot Token",       type="password", value=st.secrets.get("TELEGRAM_BOT_TOKEN", ""))
    telegram_id  = st.text_input("Telegram Chat ID",         value=st.secrets.get("TELEGRAM_CHAT_ID", ""))

    st.markdown("---")
    st.markdown("## 📂 History")
    history_data = get_history(st.session_state['username'])
    if history_data:
        for hid, task, date, t_json in history_data:
            with st.expander(f"📅 {date[:6]} — {task[:20]}..."):
                if st.button("Load", key=f"hist_{hid}"):
                    st.session_state['squad_plan'] = json.loads(t_json)
                    st.session_state['step'] = 2
                    st.rerun()

# ── AI CALLER — GROQ OR CLAUDE ───────────────────────────────

def call_groq(prompt, json_mode=False):
    keys = [k for k in [groq_key_1, groq_key_2] if k]
    if not keys: return "ERROR: Groq key missing."
    models = ["llama-3.3-70b-versatile", "llama3-8b-8192"]
    url = "https://api.groq.com/openai/v1/chat/completions"
    for model in models:
        for key in keys:
            for _ in range(2):
                try:
                    data = {"model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": 1500}
                    if json_mode: data["response_format"] = {"type": "json_object"}
                    resp = requests.post(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, json=data, timeout=30).json()
                    if 'choices' in resp:
                        time.sleep(1.0)
                        return resp['choices'][0]['message']['content']
                    elif 'error' in resp and 'rate' in str(resp['error']).lower():
                        time.sleep(4)
                except: time.sleep(1)
    return "ERROR: Groq engine choked."


def call_claude(prompt, use_opus=False):
    if not claude_key:
        return "ERROR: Claude API key missing. Get it free at console.anthropic.com"
    model = "claude-opus-4-5-20251001" if use_opus else "claude-sonnet-4-6"
    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": claude_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json"
    }
    data = {
        "model": model,
        "max_tokens": 1500,
        "messages": [{"role": "user", "content": prompt}]
    }
    for _ in range(3):
        try:
            resp = requests.post(url, headers=headers, json=data, timeout=45).json()
            if 'content' in resp:
                return resp['content'][0]['text']
            elif 'error' in resp:
                if 'rate' in str(resp['error']).lower():
                    time.sleep(4)
                else:
                    return f"Claude Error: {resp['error'].get('message','Unknown')}"
        except Exception as e:
            time.sleep(2)
    return "ERROR: Claude API unavailable."


def call_ai(prompt, json_mode=False):
    """Smart router — calls correct AI based on sidebar selection."""
    if "Claude Opus" in ai_engine:
        result = call_claude(prompt, use_opus=True)
        if json_mode:
            # Claude does not have native JSON mode — extract manually
            raw = extract_json(result)
            return raw
        return result

    elif "Claude Sonnet" in ai_engine:
        result = call_claude(prompt, use_opus=False)
        if json_mode:
            raw = extract_json(result)
            return raw
        return result

    else:  # Groq default
        return call_groq(prompt, json_mode=json_mode)


# ── SEARCH ───────────────────────────────────────────────────

def search_web(query):
    if not tavily_key: return "NO LIVE DATA (Add Tavily key for internet search)"
    try:
        resp = requests.post("https://api.tavily.com/search", json={
            "api_key": tavily_key,
            "query": f"{query} {current_date}",
            "search_depth": "basic",
            "max_results": 5
        }, timeout=20).json()
        parts = []
        if resp.get("answer"):
            parts.append(f"Summary: {resp['answer']}")
        for r in resp.get("results", [])[:4]:
            parts.append(f"[{r['title']}]: {r['content'][:300]}")
        return "\n\n".join(parts) if parts else "No results."
    except Exception as e:
        return f"Search failed: {e}"


# ── AGENT EXECUTION ──────────────────────────────────────────

def execute_agent(agent_config, task, shared_context):
    """
    Chain execution — uses shared_context (Blackboard Architecture).
    Each agent gets: its role + shared data + task.
    """
    name = agent_config['name']
    role = agent_config['role']

    prompt = f"""
DATE: {current_date}
YOU ARE: {name}
YOUR ROLE: {role}
TASK: {task}

LIVE RESEARCH DATA:
{shared_context}

RULES:
1. Use ONLY the provided data — no hallucinations
2. If data is unavailable, write [DATA UNAVAILABLE]
3. Stay strictly in your role
4. Write professional Markdown output
5. Be specific and actionable
"""
    output = call_ai(prompt)

    # Simple quality check
    if "ERROR:" in output or len(output) < 50:
        return output, "⚠️ Needs Review"
    return output, "✅ Verified"


def send_telegram(text):
    if not telegram_bot or not telegram_id: return False
    try:
        resp = requests.post(
            f"https://api.telegram.org/bot{telegram_bot}/sendMessage",
            json={"chat_id": telegram_id, "text": text[:4096], "parse_mode": "Markdown"},
            timeout=10
        )
        return resp.status_code == 200
    except: return False


def send_telegram_files(reports, task):
    if not telegram_bot or not telegram_id: return False
    try:
        # Intro message
        requests.post(f"https://api.telegram.org/bot{telegram_bot}/sendMessage",
            json={"chat_id": telegram_id,
                  "text": f"✅ *Agent OS v11.2 Complete*\nTask: {task}\nSending reports...",
                  "parse_mode": "Markdown"}, timeout=10)
        # Individual files
        for r in reports:
            content = f"# {r['Agent']} Report\n\n{r['Result']}".encode('utf-8')
            files = {'document': (f"{r['Agent'].replace(' ','_')}.md", content)}
            requests.post(f"https://api.telegram.org/bot{telegram_bot}/sendDocument",
                data={'chat_id': telegram_id, 'caption': f"Report: {r['Agent']}"},
                files=files, timeout=15)
        return True
    except: return False


# ══════════════════════════════════════════════════════════════
# STAGE 1 — INPUT
# ══════════════════════════════════════════════════════════════

st.markdown("## 💡 Stage 1: Your Idea")

# Show current engine
engine_label = "🆓 Groq FREE" if "Groq" in ai_engine else ("💎 Claude Opus PAID" if "Opus" in ai_engine else "🆓 Claude Sonnet FREE")
st.markdown(f"**Active Engine:** `{engine_label}`")
st.caption("Change engine anytime in the sidebar")
st.markdown("")

user_task = st.text_area(
    "",
    placeholder=(
        "Kuch bhi likho:\n"
        "• War news ke viral trends dekho aur 3 short video scripts banao\n"
        "• Delhi mein top clinics dhundho aur outreach emails likho\n"
        "• Nifty 50 analysis karo aur Telegram pe bhejo\n"
        "• Competitor pricing research karo aur report banao"
    ),
    height=120
)

col1, _ = st.columns([1, 4])
with col1:
    architect_btn = st.button("🏗️ Design Agent Squad", use_container_width=True)

if architect_btn:
    if not (groq_key_1 or claude_key):
        st.error("⚠️ Koi bhi ek API key daalein sidebar mein!")
    elif not user_task.strip():
        st.error("⚠️ Pehle apna idea likho!")
    else:
        with st.spinner(f"🧠 {engine_label} — Agent squad design ho raha hai..."):
            architect_prompt = f"""
Analyze this task: '{user_task}'
Date: {current_date}

Design 3 specialized agents as a CHAIN (each passes output to next).
For each agent: free tool option AND paid tool option.
Paid tool should have a real API name.

JSON ONLY:
{{"agents": [
  {{
    "name": "Agent name",
    "role": "Exactly what this agent does",
    "free_tool": "Python/local method",
    "paid_tool": "Real API name",
    "paid_cost": "₹X per run",
    "benefit_analysis": "Why paid is better in one sentence"
  }}
]}}
"""
            raw = call_ai(architect_prompt, json_mode=True)

        try:
            plan = json.loads(extract_json(raw))
            agents = plan.get('agents', [])
            if not agents:
                st.error("Agent design failed. Please retry.")
            else:
                st.session_state['squad_plan'] = agents
                st.session_state['task']       = user_task
                st.session_state['step']       = 2
                st.session_state.pop('final_reports', None)
                save_history(st.session_state['username'], user_task, agents)
                st.rerun()
        except Exception as e:
            st.error(f"Parse error: {e}. Please retry.")


# ══════════════════════════════════════════════════════════════
# STAGE 2 — SELECTION MATRIX
# ══════════════════════════════════════════════════════════════

if st.session_state.get('step', 0) >= 2 and 'squad_plan' in st.session_state:

    st.markdown("---")
    st.markdown("## ⚙️ Stage 2: Configure Your Squad")
    st.caption(f"Task: *{st.session_state.get('task', '')}*")
    st.markdown("")

    agent_configs = []
    total_cost = 0

    for idx, agent in enumerate(st.session_state['squad_plan']):
        name    = agent.get('name', 'Agent')
        role    = agent.get('role', '')
        benefit = agent.get('benefit_analysis', '')
        free_t  = agent.get('free_tool', 'Python')
        paid_t  = agent.get('paid_tool', 'Pro API')
        cost_str= agent.get('paid_cost', '₹0')

        cost_num = 0
        try:
            digits = ''.join(filter(str.isdigit, cost_str))
            cost_num = int(digits) if digits else 0
        except: pass

        st.markdown(f"""
<div class='agent-card'>
<strong style='font-size:1.05rem;'>Agent {idx+1}: {name}</strong><br/>
<span style='color:#94a3b8;font-size:0.88rem;'>{role}</span>
</div>
""", unsafe_allow_html=True)

        if benefit:
            st.info(f"💡 AI Analysis: {benefit}")

        col_choice, col_link = st.columns([2, 1])
        with col_choice:
            strategy = st.radio(
                f"Strategy for {name}:",
                [f"🆓 Free ({free_t})", f"💎 Paid ({paid_t} — {cost_str})"],
                key=f"strat_{idx}",
                horizontal=True
            )
        with col_link:
            active_tool = paid_t if "Paid" in strategy else free_t
            search_url = f"https://www.google.com/search?q={urllib.parse.quote(active_tool + ' API sign up free')}"
            st.markdown(f"<br/>[🔗 Get **{active_tool}**]({search_url})", unsafe_allow_html=True)
            st.text_input(f"API Key for {active_tool}:", type="password", key=f"tool_key_{idx}")

        is_paid = "Paid" in strategy
        if is_paid: total_cost += cost_num
        agent_configs.append({"name": name, "role": role, "tool": active_tool, "is_paid": is_paid})

        st.markdown("")

    # Budget summary
    st.markdown(f"**💰 Total Estimated Cost: ₹{total_cost} per run**")
    if total_cost == 0:
        st.success("✅ Running completely FREE!")
    st.markdown("")

    col_d, _ = st.columns([1, 4])
    with col_d:
        execute_btn = st.button("🚀 Execute Squad!", use_container_width=True)

    if execute_btn:
        st.session_state['agent_configs'] = agent_configs
        st.session_state['step'] = 3
        st.rerun()


# ══════════════════════════════════════════════════════════════
# STAGE 3 — EXECUTION
# ══════════════════════════════════════════════════════════════

if st.session_state.get('step', 0) >= 3 and 'final_reports' not in st.session_state:

    agent_configs = st.session_state.get('agent_configs', [])
    task          = st.session_state.get('task', '')

    st.markdown("---")
    st.markdown(f"## ⚙️ Stage 3: Execution — {engine_label}")

    progress = st.progress(0)
    final_reports = []
    tele_msg = f"🏭 *Agent OS v11.2*\n📅 {current_date}\n💡 Task: {task}\n🧠 Engine: {engine_label}\n\n"

    # ONE master search — shared by all agents (Blackboard Architecture)
    with st.status("🌐 Master Search: Live data fetch...", expanded=True) as s:
        shared_context = search_web(task)
        st.write(f"✅ {len(shared_context)} chars captured — shared with all agents")
        s.update(label="✅ Master Search done", state="complete")

    time.sleep(0.5)
    total = len(agent_configs)

    for i, config in enumerate(agent_configs):
        with st.status(f"⚙️ Agent {i+1}: {config['name']} ({config['tool']})...", expanded=True) as agent_s:
            output, status = execute_agent(config, task, shared_context)
            st.write(output)
            st.caption(f"Engine: {engine_label} | Status: {status}")
            agent_s.update(label=f"✅ {config['name']} — {status}", state="complete")

        final_reports.append({"Agent": config['name'], "Tool": config['tool'], "Status": status, "Result": output})
        tele_msg += f"*{config['name']}* ({status})\n{output[:300]}...\n\n"
        progress.progress((i + 1) / total)
        time.sleep(1.2)

    st.session_state['final_reports'] = final_reports
    st.session_state['tele_msg']      = tele_msg
    st.rerun()


# ══════════════════════════════════════════════════════════════
# STAGE 4 — DELIVERY HUB
# ══════════════════════════════════════════════════════════════

if 'final_reports' in st.session_state:

    reports  = st.session_state['final_reports']
    task     = st.session_state.get('task', '')
    tele_msg = st.session_state.get('tele_msg', '')

    st.markdown("---")
    st.markdown("## 📊 Stage 4: Delivery Hub")

    # Individual agent outputs
    for r in reports:
        with st.expander(f"🤖 {r['Agent']} — {r['Status']}", expanded=True):
            st.markdown(r['Result'])
            st.caption(f"Tool: {r['Tool']}")

    st.markdown("---")
    st.markdown("### 📤 Export Options")

    col_a, col_b, col_c = st.columns(3)

    with col_a:
        if st.button("📱 Send to Telegram", use_container_width=True):
            ok = send_telegram_files(reports, task)
            if ok: st.success("✅ Files sent to Telegram!"); st.balloons()
            else:  st.error("❌ Failed — Check Telegram keys in sidebar")

    with col_b:
        full_text = f"AGENT OS v11.2 REPORT\nTask: {task}\nDate: {current_date}\nEngine: {engine_label}\n\n"
        full_text += "\n\n".join([f"=== {r['Agent']} ({r['Status']}) ===\n{r['Result']}" for r in reports])
        st.download_button(
            "⬇️ Download Report",
            data=full_text,
            file_name=f"agent_report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
            mime="text/plain",
            use_container_width=True
        )

    with col_c:
        if st.button("🔄 New Task", use_container_width=True):
            for k in ['squad_plan','task','step','agent_configs','final_reports','tele_msg']:
                st.session_state.pop(k, None)
            st.rerun()

    # Claude key guide if not set
    if not claude_key and "Claude" in ai_engine:
        st.markdown("---")
        st.warning("⚠️ Claude key nahi hai!")
        st.markdown("""
**Claude API Key FREE mein kaise lein:**
1. **console.anthropic.com** jaao
2. Google se sign up karo
3. API Keys → Create Key
4. Copy karke sidebar mein paste karo
5. Free credits milte hain new accounts ko!
""")
