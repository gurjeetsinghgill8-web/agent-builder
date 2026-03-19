import streamlit as st
import requests
import json
import time
from datetime import datetime

# ============================================================
# AGENT OS v6.0 — "THOUGHT → OUTPUT"
# Har agent apna output agले agent ko deta hai
# Koi restriction nahi — video, email, report, kuch bhi
# ============================================================

st.set_page_config(
    page_title="Agent OS v6.0 — Thought to Output",
    page_icon="🧠",
    layout="wide"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;700;800&family=JetBrains+Mono&display=swap');

* { font-family: 'Syne', sans-serif; }
.stApp { background: #050810; color: #f0f4ff; }

h1 {
    font-size: 2.4rem !important;
    font-weight: 800 !important;
    background: linear-gradient(90deg, #38bdf8, #818cf8, #f472b6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.chain-box {
    background: #0f172a;
    border: 1px solid #1e293b;
    border-left: 4px solid #38bdf8;
    border-radius: 10px;
    padding: 1.2rem 1.5rem;
    margin: 0.6rem 0;
}
.chain-arrow {
    text-align: center;
    font-size: 1.5rem;
    color: #38bdf8;
    margin: 0.2rem 0;
}
.output-box {
    background: #0a1628;
    border: 1px solid #1e3a5f;
    border-radius: 10px;
    padding: 1.2rem;
    margin: 0.5rem 0;
    font-family: 'JetBrains Mono', monospace;
    font-size: 0.85rem;
    white-space: pre-wrap;
    color: #bae6fd;
}
.final-output {
    background: linear-gradient(135deg, #052e16, #0a1628);
    border: 2px solid #34d399;
    border-radius: 14px;
    padding: 1.5rem;
    margin: 1rem 0;
}
.agent-name {
    color: #38bdf8;
    font-weight: 700;
    font-size: 1.1rem;
}
.tool-badge-free {
    background: #052e16;
    color: #4ade80;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 700;
}
.tool-badge-paid {
    background: #1e1b4b;
    color: #a5b4fc;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 700;
}
.stButton > button {
    background: linear-gradient(135deg, #0ea5e9, #6366f1) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    font-size: 1rem !important;
    padding: 0.7rem 2rem !important;
}
section[data-testid="stSidebar"] {
    background: #030711 !important;
    border-right: 1px solid #1e293b;
}
.stTextArea textarea {
    background: #0f172a !important;
    color: #f0f4ff !important;
    border: 1px solid #1e3a5f !important;
    border-radius: 10px !important;
    font-size: 1rem !important;
}
</style>
""", unsafe_allow_html=True)

# ── HEADER ──────────────────────────────────────────────────
st.title("🧠 Agent OS v6.0")
st.markdown(f"**Thought → Agents → Output** &nbsp;|&nbsp; {datetime.now().strftime('%B %d, %Y')} &nbsp;|&nbsp; *Koi restriction nahi*")
st.markdown("---")

# ── SIDEBAR ─────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🔐 API Keys")
    groq_key     = st.text_input("Groq API Key",       type="password", value=st.secrets.get("GROQ_API_KEY", ""))
    tavily_key   = st.text_input("Tavily Search Key",  type="password", value=st.secrets.get("TAVILY_API_KEY", ""))
    telegram_bot = st.text_input("Telegram Bot Token", type="password", value=st.secrets.get("TELEGRAM_BOT_TOKEN", ""))
    telegram_id  = st.text_input("Telegram Chat ID",   value=st.secrets.get("TELEGRAM_CHAT_ID", ""))
    st.markdown("---")
    n_agents = st.slider("Kitne agents chahiye?", 2, 6, 3)
    st.markdown("---")
    st.caption("Agent OS v6.0 | Dr. Gill ke liye")

# ── CORE FUNCTIONS ───────────────────────────────────────────

def call_groq(prompt, json_mode=False, model="llama-3.3-70b-versatile"):
    """Stable Groq caller with fallback."""
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"}
    data = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.4,
    }
    if json_mode:
        data["response_format"] = {"type": "json_object"}

    for attempt in range(3):
        try:
            resp = requests.post(url, headers=headers, json=data, timeout=45)
            if resp.status_code == 200:
                result = resp.json()
                if "choices" in result:
                    return result["choices"][0]["message"]["content"]
            elif resp.status_code == 429:
                time.sleep(4)
            elif resp.status_code in [401, 403]:
                return "❌ Invalid API Key"
        except Exception as e:
            time.sleep(2)

    # Auto fallback to smaller model
    if model == "llama-3.3-70b-versatile":
        return call_groq(prompt, json_mode, model="llama3-8b-8192")
    return "⚠️ API unavailable. Please retry."


def search_web(query):
    """Live internet search via Tavily."""
    if not tavily_key:
        return "(No Tavily key — using AI knowledge only)"
    try:
        url = "https://api.tavily.com/search"
        payload = {
            "api_key": tavily_key,
            "query": f"{query} {datetime.now().strftime('%B %Y')}",
            "search_depth": "advanced",
            "max_results": 6,
            "include_answer": True
        }
        resp = requests.post(url, json=payload, timeout=20).json()
        parts = []
        if resp.get("answer"):
            parts.append(f"SUMMARY: {resp['answer']}")
        for r in resp.get("results", [])[:5]:
            parts.append(f"[{r['title']}]: {r['content'][:350]}")
        return "\n\n".join(parts) if parts else "No results."
    except Exception as e:
        return f"Search failed: {e}"


def send_telegram(text):
    if not telegram_bot or not telegram_id:
        return False
    try:
        url = f"https://api.telegram.org/bot{telegram_bot}/sendMessage"
        resp = requests.post(url, json={
            "chat_id": telegram_id,
            "text": text[:4096],
            "parse_mode": "Markdown"
        }, timeout=10)
        return resp.status_code == 200
    except:
        return False


# ══════════════════════════════════════════════════════════════
# STEP 1 — USER KA IDEA
# ══════════════════════════════════════════════════════════════

st.markdown("## 💡 Step 1: Apna Idea Likho")
st.caption("Kuch bhi likho — video banana, leads dhundhna, market analyze karna, email likhna — kuch bhi")

user_idea = st.text_area(
    "",
    placeholder=(
        "Misal ke taur par:\n"
        "• War news ke viral trends dekho aur 3 short video scripts banao\n"
        "• Delhi mein top 50 clinics dhundho aur unhe outreach email likho\n"
        "• Aaj ke Nifty 50 ka analysis karo aur Telegram pe bhejo\n"
        "• Mere competitor ki pricing dekho aur comparison report banao"
    ),
    height=130
)

col1, col2 = st.columns([1, 5])
with col1:
    plan_btn = st.button("🏗️ Agent Squad Banao", use_container_width=True)

if plan_btn:
    if not groq_key:
        st.error("⚠️ Groq API Key sidebar mein daalein!")
    elif not user_idea.strip():
        st.error("⚠️ Pehle apna idea likho!")
    else:
        # ── ARCHITECT: Auto-design agents ─────────────────────
        with st.spinner("🧠 AI Architect soch raha hai — agents design ho rahe hain..."):

            architect_prompt = f"""
You are a world-class AI Systems Architect. Date: {datetime.now().strftime('%B %d, %Y')}.

User's idea: "{user_idea}"

Design EXACTLY {n_agents} agents that work as a CHAIN — each agent passes its output to the next.
The last agent must produce the FINAL DELIVERABLE (video script, email, report, analysis — whatever fits the idea).

For EACH agent, also decide:
- Does it need internet search? (needs_search: true/false)
- Free tool option (Python/local)
- Paid tool option (real API name)
- Cost estimate in INR

IMPORTANT: Be creative. If the task needs video scripts — last agent writes them.
If it needs emails — last agent writes them. No restrictions.

Return ONLY valid JSON:
{{
  "task_summary": "One line — what this chain will produce",
  "final_output_type": "What the last agent will produce (e.g. 'Video Scripts', 'Email drafts', 'Market Report')",
  "agents": [
    {{
      "step": 1,
      "name": "Agent name",
      "role": "Exactly what this agent does",
      "input_from": "User idea" or "Agent N output",
      "output": "What this agent produces (passed to next)",
      "needs_search": true,
      "free_tool": "Python/local method",
      "paid_tool": "Real API name",
      "paid_cost": "₹X"
    }}
  ]
}}
"""
            raw = call_groq(architect_prompt, json_mode=True)

        if raw.startswith("❌") or raw.startswith("⚠️"):
            st.error(raw)
        else:
            try:
                plan = json.loads(raw)
                st.session_state['plan'] = plan
                st.session_state['idea'] = user_idea
                st.session_state['step'] = 2
                st.session_state.pop('executed', None)
                st.rerun()
            except:
                st.error("Plan generate nahi hua. Dobara try karo.")


# ══════════════════════════════════════════════════════════════
# STEP 2 — AGENT CHAIN DIKHAAO + SELECTION
# ══════════════════════════════════════════════════════════════

if st.session_state.get('step', 0) >= 2 and 'plan' in st.session_state:

    plan   = st.session_state['plan']
    agents = plan.get('agents', [])

    st.markdown("---")
    st.markdown("## ⛓️ Step 2: Agent Chain — Free ya Paid?")
    st.markdown(f"**Goal:** {plan.get('task_summary', '')}")
    st.markdown(f"**Final Output:** `{plan.get('final_output_type', 'Complete deliverable')}`")
    st.markdown("")

    # Show chain visually
    selections = {}
    total_cost = 0

    for i, agent in enumerate(agents):
        is_last = (i == len(agents) - 1)
        arrow_color = "#34d399" if is_last else "#38bdf8"

        # Cost
        cost_num = 0
        try:
            digits = ''.join(filter(str.isdigit, agent.get('paid_cost', '0')))
            cost_num = int(digits) if digits else 0
        except:
            pass

        col_info, col_choice = st.columns([3, 1])

        with col_info:
            search_badge = "🌐 Live Search" if agent.get('needs_search') else "🧠 AI Logic"
            st.markdown(f"""
<div class="chain-box">
<span class="agent-name">Step {agent['step']}: {agent['name']}</span>
&nbsp;&nbsp;<span style="color:#94a3b8; font-size:0.8rem;">{search_badge}</span><br/>
<span style="color:#94a3b8; font-size:0.88rem;">📥 Input: {agent['input_from']}</span><br/>
<span style="color:#e2e8f0; font-size:0.9rem; margin-top:4px; display:block;">{agent['role']}</span><br/>
<span style="color:#34d399; font-size:0.85rem;">📤 Output: {agent['output']}</span>
</div>
""", unsafe_allow_html=True)

        with col_choice:
            st.markdown("<br/>", unsafe_allow_html=True)
            choice = st.radio(
                f"Agent {agent['step']}:",
                [f"🆓 Free\n{agent['free_tool']}", f"💎 Paid ₹{cost_num}\n{agent['paid_tool']}"],
                key=f"sel_{i}",
                label_visibility="collapsed"
            )
            is_paid = "Paid" in choice
            selections[i] = is_paid
            if is_paid:
                total_cost += cost_num

        if not is_last:
            st.markdown(f"<div class='chain-arrow'>↓</div>", unsafe_allow_html=True)
        else:
            st.markdown(f"<div class='chain-arrow' style='color:#34d399; font-size:2rem;'>⬇️</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='text-align:center; color:#34d399; font-weight:700; font-size:1.1rem;'>🎯 FINAL OUTPUT: {plan.get('final_output_type','')}</div>", unsafe_allow_html=True)

    st.markdown("")
    st.markdown(f"**Estimated Cost per Run: ₹{total_cost}**")
    st.markdown("")

    col_r1, col_r2 = st.columns([1, 5])
    with col_r1:
        run_btn = st.button("🚀 Run Chain!", use_container_width=True)

    if run_btn:
        st.session_state['selections'] = selections
        st.session_state['step'] = 3
        st.rerun()


# ══════════════════════════════════════════════════════════════
# STEP 3 — CHAIN EXECUTION (Agent → Agent → Final Output)
# ══════════════════════════════════════════════════════════════

if st.session_state.get('step', 0) >= 3 and 'executed' not in st.session_state:

    plan       = st.session_state['plan']
    agents     = plan.get('agents', [])
    idea       = st.session_state['idea']
    selections = st.session_state.get('selections', {})

    st.markdown("---")
    st.markdown("## ⚙️ Step 3: Chain Chal Rahi Hai...")

    progress = st.progress(0)
    chain_outputs = {}   # Har agent ka output yahan save hoga
    all_results = []
    telegram_msg = f"🧠 *Agent OS v6.0 Report*\n📅 {datetime.now().strftime('%B %d, %Y')}\n💡 Task: {idea}\n\n"

    for i, agent in enumerate(agents):
        is_paid  = selections.get(i, False)
        is_last  = (i == len(agents) - 1)
        tool_str = f"{'Paid: ' + agent['paid_tool'] if is_paid else 'Free: ' + agent['free_tool']}"

        with st.status(f"⚙️ Step {agent['step']}: {agent['name']}...", expanded=True) as status:

            # Gather input — previous agent's output if exists
            if i == 0:
                prev_output = f"User's original idea: {idea}"
            else:
                prev_output = chain_outputs.get(i - 1, "No previous output.")

            # Live search if needed
            live_data = ""
            if agent.get('needs_search') and tavily_key:
                st.write("🌐 Live data fetch ho rahi hai...")
                live_data = search_web(idea)
                st.write(f"✅ {len(live_data)} chars of live data captured")

            time.sleep(0.8)

            # Agent prompt — chain-aware
            agent_prompt = f"""
DATE: {datetime.now().strftime('%B %d, %Y')}
YOU ARE: {agent['name']}
YOUR JOB: {agent['role']}
TOOL: {tool_str}

INPUT FROM PREVIOUS STEP:
{prev_output}

LIVE RESEARCH DATA:
{live_data if live_data else "(Using AI knowledge — no live search for this step)"}

ORIGINAL USER GOAL: {idea}

{"THIS IS THE FINAL STEP. Produce the complete final deliverable: " + plan.get('final_output_type', '') if is_last else "Produce your output clearly. The next agent will use this."}

Rules:
- Be specific and actionable
- No hallucinated facts — if data not available, say so
- {"Produce the COMPLETE final output. Make it professional, detailed, and ready to use." if is_last else "Keep it structured so the next agent can use it easily."}
"""
            st.write(f"🤖 {agent['name']} processing...")
            output = call_groq(agent_prompt)

            st.write(output)
            chain_outputs[i] = output
            all_results.append({
                "step": agent['step'],
                "name": agent['name'],
                "output": output,
                "tool": tool_str
            })

            telegram_msg += f"*Step {agent['step']}: {agent['name']}*\n{output[:300]}...\n\n"

            status.update(
                label=f"✅ Step {agent['step']}: {agent['name']} — Done",
                state="complete"
            )

        progress.progress((i + 1) / len(agents))
        time.sleep(1.5)

    st.session_state['results']  = all_results
    st.session_state['telegram'] = telegram_msg
    st.session_state['executed'] = True
    st.rerun()


# ══════════════════════════════════════════════════════════════
# STEP 4 — FINAL OUTPUT
# ══════════════════════════════════════════════════════════════

if st.session_state.get('executed') and 'results' in st.session_state:

    results = st.session_state['results']
    plan    = st.session_state.get('plan', {})
    idea    = st.session_state.get('idea', '')
    telegram_msg = st.session_state.get('telegram', '')

    st.markdown("---")
    st.markdown(f"## 🎯 Final Output: `{plan.get('final_output_type', 'Complete Result')}`")

    # Show FINAL agent output prominently
    if results:
        final = results[-1]
        st.markdown(f"""
<div class="final-output">
<div style="color:#34d399; font-weight:700; font-size:1.1rem; margin-bottom:0.8rem;">
✅ {final['name']} — Final Deliverable
</div>
<div style="color:#e2e8f0; font-size:0.95rem; white-space:pre-wrap;">{final['output']}</div>
</div>
""", unsafe_allow_html=True)

    # Show all chain steps
    st.markdown("### 🔗 Full Chain Trace")
    for r in results[:-1]:
        with st.expander(f"Step {r['step']}: {r['name']} ({r['tool']})"):
            st.write(r['output'])

    # Actions
    st.markdown("---")
    col_a, col_b, col_c = st.columns(3)

    with col_a:
        if st.button("📱 Telegram pe bhejo", use_container_width=True):
            ok = send_telegram(telegram_msg)
            if ok:
                st.success("✅ Report Telegram pe pahunch gayi!")
                st.balloons()
            else:
                st.error("❌ Telegram nahi gaya — keys check karo")

    with col_b:
        full_text = "\n\n".join([
            f"=== Step {r['step']}: {r['name']} ===\n{r['output']}"
            for r in results
        ])
        st.download_button(
            "⬇️ Download Report",
            data=f"Agent OS v6.0 Report\nTask: {idea}\nDate: {datetime.now().strftime('%B %d, %Y')}\n\n{full_text}",
            file_name=f"agent_report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
            mime="text/plain",
            use_container_width=True
        )

    with col_c:
        if st.button("🔄 Naya Idea", use_container_width=True):
            for k in ['plan','idea','step','selections','results','executed','telegram']:
                st.session_state.pop(k, None)
            st.rerun()
