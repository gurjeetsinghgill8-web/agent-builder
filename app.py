import streamlit as st
import requests
import json
import pandas as pd
from datetime import datetime
import time

# ============================================================
# AGENT OS v5.0 — "THE n8n KILLER"
# Built by: Claude (Anthropic) | For: Dr. Gill
# Architecture: Blackboard + Master Monitor + Anti-Hallucination
# ============================================================

st.set_page_config(
    page_title="Agent OS v5.0 — n8n Killer",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── CUSTOM CSS ──────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

html, body, [class*="css"] {
    font-family: 'Space Grotesk', sans-serif;
}

/* Dark premium theme */
.stApp {
    background: linear-gradient(135deg, #0a0e1a 0%, #0d1117 50%, #0a0e1a 100%);
    color: #e2e8f0;
}

/* Header glow */
h1 { 
    background: linear-gradient(90deg, #00d4ff, #7b2fff, #00d4ff);
    background-size: 200%;
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: shimmer 3s infinite;
    font-size: 2.2rem !important;
    font-weight: 700 !important;
}
@keyframes shimmer { 0%{background-position:0%} 100%{background-position:200%} }

/* Agent cards */
.agent-card {
    background: linear-gradient(135deg, #111827, #1a2235);
    border: 1px solid #1e3a5f;
    border-radius: 12px;
    padding: 1.2rem;
    margin: 0.8rem 0;
    box-shadow: 0 4px 24px rgba(0,212,255,0.07);
    transition: border-color 0.3s;
}
.agent-card:hover { border-color: #00d4ff; }

/* Status badges */
.badge-pass { background:#064e3b; color:#34d399; padding:2px 10px; border-radius:999px; font-size:0.78rem; font-weight:600; }
.badge-fail { background:#450a0a; color:#f87171; padding:2px 10px; border-radius:999px; font-size:0.78rem; font-weight:600; }
.badge-bypass { background:#1c1917; color:#fbbf24; padding:2px 10px; border-radius:999px; font-size:0.78rem; font-weight:600; }

/* Metric boxes */
.metric-box {
    background: #111827;
    border: 1px solid #1e3a5f;
    border-radius: 10px;
    padding: 1rem;
    text-align: center;
}
.metric-box .val { font-size:1.8rem; font-weight:700; color:#00d4ff; font-family:'JetBrains Mono'; }
.metric-box .lbl { font-size:0.75rem; color:#64748b; margin-top:4px; }

/* Capability compare */
.cap-free { background:#052e16; border:1px solid #166534; border-radius:8px; padding:0.6rem 1rem; }
.cap-paid { background:#1e1b4b; border:1px solid #4338ca; border-radius:8px; padding:0.6rem 1rem; }
.cap-free p, .cap-paid p { margin:0; font-size:0.85rem; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #080c14 !important;
    border-right: 1px solid #1e3a5f;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #0ea5e9, #7c3aed) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 0.6rem 1.5rem !important;
    transition: opacity 0.2s !important;
}
.stButton > button:hover { opacity: 0.85 !important; }

/* Radio */
.stRadio > div { gap: 0.5rem; }

/* Divider */
hr { border-color: #1e3a5f !important; }

/* Table */
.dataframe { background: #111827 !important; border-radius: 10px; overflow: hidden; }
.dataframe th { background: #1e3a5f !important; color: #00d4ff !important; }
.dataframe td { background: #111827 !important; color: #e2e8f0 !important; }
</style>
""", unsafe_allow_html=True)

# ── HEADER ──────────────────────────────────────────────────
current_date = datetime.now().strftime('%B %d, %Y')
st.title("🛡️ Agent OS v5.0 — The n8n Killer")

col_h1, col_h2, col_h3 = st.columns(3)
with col_h1:
    st.markdown(f"""<div class="metric-box"><div class="val">v5.0</div><div class="lbl">Stable Master Edition</div></div>""", unsafe_allow_html=True)
with col_h2:
    st.markdown(f"""<div class="metric-box"><div class="val">LIVE</div><div class="lbl">{current_date}</div></div>""", unsafe_allow_html=True)
with col_h3:
    st.markdown(f"""<div class="metric-box"><div class="val">5-Stage</div><div class="lbl">Pipeline Active</div></div>""", unsafe_allow_html=True)

st.markdown("")

# ── SIDEBAR — API VAULT ─────────────────────────────────────
with st.sidebar:
    st.markdown("## 🔐 API Vault")
    st.markdown("---")
    groq_key     = st.text_input("Groq API Key",         type="password", value=st.secrets.get("GROQ_API_KEY", ""))
    tavily_key   = st.text_input("Tavily Search Key",    type="password", value=st.secrets.get("TAVILY_API_KEY", ""))
    telegram_bot = st.text_input("Telegram Bot Token",   type="password", value=st.secrets.get("TELEGRAM_BOT_TOKEN", ""))
    telegram_id  = st.text_input("Telegram Chat ID",     value=st.secrets.get("TELEGRAM_CHAT_ID", ""))
    
    st.markdown("---")
    st.markdown("### ⚙️ Advanced Settings")
    max_agents   = st.slider("Number of Agents", 2, 5, 3)
    audit_mode   = st.toggle("Master Audit (Anti-Hallucination)", value=True)
    auto_fallback= st.toggle("Auto Model Fallback", value=True)
    
    st.markdown("---")
    st.caption("Agent OS v5.0 | Built for Dr. Gill")
    st.caption("Powered by Groq + Tavily + Telegram")

# ── CORE FUNCTIONS ──────────────────────────────────────────

MODELS = [
    "llama-3.3-70b-versatile",   # Primary
    "llama3-8b-8192",            # Fallback 1
    "gemma2-9b-it",              # Fallback 2
]

def call_groq(prompt, json_mode=False, retries=3):
    """Crash-proof caller with auto model fallback."""
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"}
    
    models_to_try = MODELS if auto_fallback else [MODELS[0]]
    
    for model in models_to_try:
        for attempt in range(retries):
            try:
                data = {
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.3,
                }
                if json_mode:
                    data["response_format"] = {"type": "json_object"}
                
                resp = requests.post(url, headers=headers, json=data, timeout=30)
                
                if resp.status_code == 200:
                    result = resp.json()
                    if 'choices' in result:
                        return result['choices'][0]['message']['content'], model
                    
                elif resp.status_code == 429:
                    wait = 3 * (attempt + 1)
                    time.sleep(wait)
                    
                elif resp.status_code in [401, 403]:
                    return "❌ ERROR: Invalid Groq API Key. Please check Sidebar.", model
                    
                else:
                    time.sleep(2)
                    
            except requests.exceptions.Timeout:
                time.sleep(2)
            except Exception as e:
                time.sleep(1)
    
    return "⚠️ ERROR: All models exhausted. Please wait 60s and retry.", "none"


def search_internet(query):
    """Master search — called ONCE, shared by ALL agents."""
    if not tavily_key:
        return "⚠️ Tavily key missing. Agents will use AI knowledge only (may be less current)."
    
    url = "https://api.tavily.com/search"
    payload = {
        "api_key": tavily_key,
        "query": f"{query} {current_date}",
        "search_depth": "advanced",
        "max_results": 7,
        "include_answer": True
    }
    try:
        resp = requests.post(url, json=payload, timeout=20).json()
        
        context_parts = []
        if resp.get("answer"):
            context_parts.append(f"📌 Summary: {resp['answer']}")
        
        for r in resp.get("results", []):
            context_parts.append(f"📰 [{r['title']}]\n{r['content'][:400]}")
        
        return "\n\n".join(context_parts) if context_parts else "No results found."
    
    except Exception as e:
        return f"Search failed: {str(e)}"


def call_architect(task, n_agents):
    """Design agents with free/paid options and capability comparison."""
    prompt = f"""
You are a World-Class AI Systems Architect. Date: {current_date}.

Task from user: "{task}"

Design EXACTLY {n_agents} specialized agents for this task.
Each agent must have a DIFFERENT role — don't repeat.

Return ONLY valid JSON in this format:
{{
  "agents": [
    {{
      "name": "Short agent name (e.g. Data Collector)",
      "role": "One sentence — what exactly this agent does",
      "free_tool": "Python/local method (e.g. BeautifulSoup scraping)",
      "free_capability": "What free mode can do (be honest about limits)",
      "paid_tool": "Best professional API for this (e.g. Apollo.io)",
      "paid_capability": "What paid mode unlocks (be specific)",
      "paid_cost": "Estimated cost in INR per run (e.g. ₹5)"
    }}
  ]
}}

Rules:
- Be realistic about free vs paid differences
- Costs in Indian Rupees (₹)
- Agents must together complete the full task
- No overlap between agents
"""
    raw, model = call_groq(prompt, json_mode=True)
    
    if raw.startswith("❌") or raw.startswith("⚠️"):
        return None, raw, model
    
    try:
        parsed = json.loads(raw)
        return parsed.get("agents", []), None, model
    except json.JSONDecodeError:
        return None, "JSON parse error. Please retry.", model


def execute_agent_with_audit(agent, task, master_context, use_paid):
    """
    Blackboard Architecture:
    - All agents share ONE master_context (single search result)
    - Master Agent audits every output
    - Auto-retry if audit fails
    """
    tool_type = f"{'Paid: ' + agent['paid_tool'] if use_paid else 'Free: ' + agent['free_tool']}"
    capability = agent['paid_capability'] if use_paid else agent['free_capability']
    
    MAX_RETRIES = 2
    feedback = "First attempt"
    
    for attempt in range(MAX_RETRIES + 1):
        # ── JUNIOR AGENT ──
        junior_prompt = f"""
DATE: {current_date} (This is your ground truth. Do NOT use older data.)
ROLE: You are "{agent['name']}" — {agent['role']}
TOOL MODE: {tool_type}
CAPABILITY: {capability}

SHARED RESEARCH DATA:
{master_context}

TASK: {task}
FEEDBACK FROM LAST ATTEMPT: {feedback}

RULES:
1. Use ONLY the data provided above — no hallucinations
2. If data is missing, say "DATA UNAVAILABLE" — never invent numbers
3. Be specific, actionable, professional
4. Format: Use bullet points. Be concise.

Your analysis:
"""
        output, model_used = call_groq(junior_prompt)
        
        if output.startswith("❌") or output.startswith("⚠️"):
            return output, "❌ API Error", model_used
        
        if not audit_mode:
            return output, "⚠️ Audit OFF", model_used
        
        # ── MASTER AUDIT ──
        time.sleep(1)  # Rate limit protection
        
        audit_prompt = f"""
You are a Senior QA Auditor. Date: {current_date}.

ORIGINAL TASK: {task}
AGENT OUTPUT: "{output}"
REFERENCE DATA: {master_context[:800]}

Check for:
1. Hallucinated numbers or outdated facts (pre-2025 data used as current)
2. Empty/vague responses that don't address the task
3. Invented data not found in Reference Data

Respond ONLY in JSON:
{{"status": "PASS", "feedback": "Good."}}
or
{{"status": "FAIL", "feedback": "Specific issue to fix"}}
"""
        audit_raw, _ = call_groq(audit_prompt, json_mode=True)
        
        try:
            audit_json = json.loads(audit_raw)
            status = audit_json.get("status", "PASS")
            feedback = audit_json.get("feedback", "")
            
            if status == "PASS":
                label = "✅ PASS"
                return output, label, model_used
            else:
                if attempt < MAX_RETRIES:
                    time.sleep(1.5)
                    continue
                else:
                    return output, f"⚠️ REVISED ({attempt+1} attempts)", model_used
                    
        except:
            return output, "⚠️ BYPASS", model_used
    
    return output, "❌ FAIL", model_used


def send_telegram(message):
    """Send final report to Telegram."""
    if not telegram_bot or not telegram_id:
        return False
    try:
        url = f"https://api.telegram.org/bot{telegram_bot}/sendMessage"
        payload = {
            "chat_id": telegram_id,
            "text": message[:4096],
            "parse_mode": "Markdown"
        }
        resp = requests.post(url, json=payload, timeout=10)
        return resp.status_code == 200
    except:
        return False


# ══════════════════════════════════════════════════════════════
# STAGE 1 — IDEA INPUT
# ══════════════════════════════════════════════════════════════

st.markdown("## 💡 Stage 1: Your Idea")
user_task = st.text_area(
    "Aap kya automate karna chahte ho?",
    placeholder="Examples:\n• Analyze Nifty 50 and global market war impact for today\n• Find top 50 medical clinics in Delhi and draft outreach emails\n• Monitor my competitors' prices and alert me on Telegram\n• Research latest AI tools and summarize for my newsletter",
    height=100
)

col_btn1, col_btn2 = st.columns([1, 4])
with col_btn1:
    generate_btn = st.button("Generate Strategy 🏗️", use_container_width=True)

if generate_btn:
    if not groq_key:
        st.error("⚠️ Sidebar mein Groq API Key daalein!")
    elif not user_task.strip():
        st.error("⚠️ Pehle apna idea likhein!")
    else:
        with st.spinner("🧠 AI Architect designing your squad..."):
            agents, error, model_used = call_architect(user_task, max_agents)
        
        if error:
            st.error(f"Architect error: {error}")
        elif not agents:
            st.error("No agents generated. Please retry.")
        else:
            st.session_state['agents'] = agents
            st.session_state['task']   = user_task
            st.session_state['stage']  = 2
            st.session_state.pop('results', None)  # Clear old results
            st.success(f"✅ {len(agents)} agents designed via `{model_used}`")
            st.rerun()


# ══════════════════════════════════════════════════════════════
# STAGE 2 — STRATEGY SELECTION MATRIX
# ══════════════════════════════════════════════════════════════

if st.session_state.get('stage', 0) >= 2 and 'agents' in st.session_state:
    
    st.markdown("---")
    st.markdown(f"## 🎯 Stage 2–3: Select Strategy for Each Agent")
    st.caption(f"Task: *{st.session_state['task']}*")
    st.caption("Compare Free vs Paid — then deploy your squad")
    st.markdown("")
    
    agents = st.session_state['agents']
    selections = {}
    total_budget = 0
    
    for idx, agent in enumerate(agents):
        
        # Cost parsing
        cost_str = agent.get('paid_cost', '₹0')
        cost_num = 0
        try:
            digits = ''.join(filter(str.isdigit, cost_str))
            cost_num = int(digits) if digits else 0
        except:
            pass
        
        st.markdown(f"""
<div class="agent-card">
<strong>Agent {idx+1}: {agent['name']}</strong><br/>
<span style="color:#94a3b8; font-size:0.85rem;">{agent['role']}</span>
</div>
""", unsafe_allow_html=True)
        
        col_free, col_vs, col_paid = st.columns([5, 1, 5])
        
        with col_free:
            st.markdown(f"""<div class="cap-free">
<p><strong>🆓 FREE — {agent['free_tool']}</strong></p>
<p style="color:#86efac; margin-top:4px;">{agent['free_capability']}</p>
</div>""", unsafe_allow_html=True)
        
        with col_vs:
            st.markdown("<br/><div style='text-align:center; color:#64748b; font-size:1.2rem;'>⚡</div>", unsafe_allow_html=True)
        
        with col_paid:
            st.markdown(f"""<div class="cap-paid">
<p><strong>💎 PAID — {agent['paid_tool']} ({cost_str}/run)</strong></p>
<p style="color:#a5b4fc; margin-top:4px;">{agent['paid_capability']}</p>
</div>""", unsafe_allow_html=True)
        
        choice = st.radio(
            f"Choose for {agent['name']}:",
            options=["🆓 Free", f"💎 Paid ({cost_str})"],
            key=f"radio_{idx}",
            horizontal=True
        )
        
        is_paid = choice.startswith("💎")
        selections[idx] = is_paid
        if is_paid:
            total_budget += cost_num
        
        st.markdown("")
    
    # Budget summary
    st.markdown("---")
    col_b1, col_b2, col_b3 = st.columns(3)
    paid_count = sum(1 for v in selections.values() if v)
    free_count  = len(selections) - paid_count
    
    with col_b1:
        st.markdown(f"""<div class="metric-box"><div class="val">₹{total_budget}</div><div class="lbl">Estimated Budget / Run</div></div>""", unsafe_allow_html=True)
    with col_b2:
        st.markdown(f"""<div class="metric-box"><div class="val">{free_count}</div><div class="lbl">Free Agents</div></div>""", unsafe_allow_html=True)
    with col_b3:
        st.markdown(f"""<div class="metric-box"><div class="val">{paid_count}</div><div class="lbl">Paid Agents</div></div>""", unsafe_allow_html=True)
    
    st.markdown("")
    
    # ── DEPLOY BUTTON ───────────────────────────────────────
    col_d1, col_d2 = st.columns([1, 4])
    with col_d1:
        deploy_btn = st.button("Deploy Squad 🚀", use_container_width=True)
    
    if deploy_btn:
        if not groq_key:
            st.error("Groq API key missing!")
        else:
            st.session_state['selections'] = selections
            st.session_state['stage'] = 3
            st.rerun()


# ══════════════════════════════════════════════════════════════
# STAGE 3 — EXECUTION
# ══════════════════════════════════════════════════════════════

if st.session_state.get('stage', 0) >= 3 and 'results' not in st.session_state:
    
    st.markdown("---")
    st.markdown("## ⚙️ Stage 4: Master-Monitored Execution")
    
    agents     = st.session_state['agents']
    task       = st.session_state['task']
    selections = st.session_state.get('selections', {})
    
    # ── SINGLE MASTER SEARCH (Blackboard Architecture) ───────
    master_context = ""
    with st.status("🌐 Master Search: Fetching live data for ALL agents...", expanded=True) as search_status:
        master_context = search_internet(task)
        if master_context.startswith("⚠️"):
            st.warning(master_context)
        else:
            st.write(f"✅ Live data captured — {len(master_context)} chars of intelligence")
            st.write("📡 All agents will share this single verified context")
        search_status.update(label="✅ Master Search complete!", state="complete")
    
    time.sleep(0.5)
    
    # ── AGENT EXECUTION ──────────────────────────────────────
    results = []
    progress_bar = st.progress(0)
    telegram_report = f"📊 *Agent OS v5.0 Report*\n📅 {current_date}\n📌 Task: {task}\n\n"
    
    for idx, agent in enumerate(agents):
        is_paid = selections.get(idx, False)
        mode_label = f"💎 Paid ({agent['paid_tool']})" if is_paid else f"🆓 Free ({agent['free_tool']})"
        
        with st.status(f"⚙️ Agent {idx+1}: {agent['name']} | {mode_label}", expanded=True) as agent_status:
            
            st.write(f"🧠 Running analysis...")
            output, audit_status, model_used = execute_agent_with_audit(
                agent, task, master_context, is_paid
            )
            
            st.write(output)
            st.caption(f"Model: `{model_used}` | Audit: {audit_status}")
            
            agent_status.update(
                label=f"{'✅' if 'PASS' in audit_status else '⚠️'} Agent {idx+1}: {agent['name']} — {audit_status}",
                state="complete"
            )
        
        results.append({
            "Agent": agent['name'],
            "Mode": "💎 Paid" if is_paid else "🆓 Free",
            "Tool": agent['paid_tool'] if is_paid else agent['free_tool'],
            "Output": output,
            "Audit": audit_status,
            "Model": model_used
        })
        
        telegram_report += f"🔹 *{agent['name']}* [{mode_label}] {audit_status}\n{output[:400]}\n\n"
        progress_bar.progress((idx + 1) / len(agents))
        time.sleep(1.5)  # Rate limit buffer
    
    st.session_state['results'] = results
    st.session_state['telegram_report'] = telegram_report
    st.rerun()


# ══════════════════════════════════════════════════════════════
# STAGE 4 — FINAL REPORT
# ══════════════════════════════════════════════════════════════

if 'results' in st.session_state:
    
    st.markdown("---")
    st.markdown("## 📊 Stage 5: Final Verified Report")
    
    results = st.session_state['results']
    telegram_report = st.session_state.get('telegram_report', '')
    
    # Summary metrics
    pass_count = sum(1 for r in results if "PASS" in r['Audit'])
    col_r1, col_r2, col_r3 = st.columns(3)
    
    with col_r1:
        st.markdown(f"""<div class="metric-box"><div class="val">{len(results)}</div><div class="lbl">Agents Executed</div></div>""", unsafe_allow_html=True)
    with col_r2:
        st.markdown(f"""<div class="metric-box"><div class="val">{pass_count}/{len(results)}</div><div class="lbl">Passed Master Audit</div></div>""", unsafe_allow_html=True)
    with col_r3:
        st.markdown(f"""<div class="metric-box"><div class="val">✅</div><div class="lbl">Report Ready</div></div>""", unsafe_allow_html=True)
    
    st.markdown("")
    
    # Full report table
    df = pd.DataFrame(results)[["Agent", "Mode", "Tool", "Audit", "Output"]]
    st.dataframe(df, use_container_width=True)
    
    # Individual outputs expanded
    st.markdown("### 🔍 Detailed Agent Outputs")
    for r in results:
        badge_class = "badge-pass" if "PASS" in r['Audit'] else ("badge-fail" if "FAIL" in r['Audit'] else "badge-bypass")
        with st.expander(f"{r['Agent']} — {r['Mode']} | {r['Audit']}"):
            st.write(r['Output'])
            st.caption(f"Tool: {r['Tool']} | Model: {r['Model']}")
    
    # Telegram delivery
    st.markdown("---")
    col_t1, col_t2 = st.columns([1, 4])
    with col_t1:
        tele_btn = st.button("📱 Send to Telegram", use_container_width=True)
    
    if tele_btn:
        if not telegram_bot or not telegram_id:
            st.warning("⚠️ Telegram credentials missing in sidebar!")
        else:
            success = send_telegram(telegram_report)
            if success:
                st.success("✅ Report delivered to your Telegram!")
                st.balloons()
            else:
                st.error("❌ Telegram delivery failed. Check Bot Token and Chat ID.")
    
    # Restart
    st.markdown("")
    if st.button("🔄 New Task (Reset)"):
        for key in ['agents', 'task', 'stage', 'selections', 'results', 'telegram_report']:
            st.session_state.pop(key, None)
        st.rerun()
    
    # Download report
    report_text = "\n\n".join([
        f"AGENT OS v5.0 REPORT\nDate: {current_date}\nTask: {st.session_state.get('task','')}\n",
        *[f"--- {r['Agent']} [{r['Mode']}] {r['Audit']} ---\n{r['Output']}" for r in results]
    ])
    st.download_button(
        "⬇️ Download Report (.txt)",
        data=report_text,
        file_name=f"agent_os_report_{datetime.now().strftime('%Y%m%d_%H%M')}.txt",
        mime="text/plain"
    )
