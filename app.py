"""
Streamlit UI Application
Main interface for the Automated Dependency Analysis & Remediation system.
Features:
- Interactive chat with the AI agent
- Dependency graph visualization
- System health dashboard
- Remediation tracker
"""

import streamlit as st
import json
import uuid
from datetime import datetime

from agent import run_agent
from synthetic_data import SERVICES, DEPENDENCIES, VULNERABILITIES, generate_telemetry, generate_incidents
from guardrails import check_input_guardrail

# ============================================================
# PAGE CONFIG
# ============================================================

st.set_page_config(
    page_title="AI Dependency Analyzer",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================
# CUSTOM CSS
# ============================================================

st.markdown("""
<style>
    /* Main theme */
    .main-header {
        font-size: 2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        color: #6b7280;
        font-size: 1rem;
        margin-bottom: 2rem;
    }
    
    /* Metric cards */
    .metric-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        border-radius: 12px;
        padding: 1.2rem;
        text-align: center;
        border: 1px solid #e5e7eb;
    }
    .metric-card h3 {
        margin: 0;
        font-size: 2rem;
        font-weight: 700;
    }
    .metric-card p {
        margin: 0.3rem 0 0;
        color: #6b7280;
        font-size: 0.85rem;
    }
    
    /* Status badges */
    .badge-critical { background-color: #fee2e2; color: #dc2626; padding: 2px 10px; border-radius: 12px; font-size: 0.8rem; font-weight: 600; }
    .badge-high { background-color: #ffedd5; color: #ea580c; padding: 2px 10px; border-radius: 12px; font-size: 0.8rem; font-weight: 600; }
    .badge-medium { background-color: #fef9c3; color: #ca8a04; padding: 2px 10px; border-radius: 12px; font-size: 0.8rem; font-weight: 600; }
    .badge-low { background-color: #dcfce7; color: #16a34a; padding: 2px 10px; border-radius: 12px; font-size: 0.8rem; font-weight: 600; }
    
    /* Chat styling */
    .chat-container {
        max-height: 500px;
        overflow-y: auto;
        padding: 1rem;
    }
    
    /* Service node */
    .service-node {
        display: inline-block;
        padding: 8px 16px;
        border-radius: 8px;
        margin: 4px;
        font-size: 0.85rem;
        font-weight: 500;
    }
    .node-critical { background: #fee2e2; border: 2px solid #dc2626; }
    .node-high { background: #ffedd5; border: 2px solid #ea580c; }
    .node-medium { background: #fef9c3; border: 2px solid #ca8a04; }
    .node-healthy { background: #dcfce7; border: 2px solid #16a34a; }
</style>
""", unsafe_allow_html=True)


# ============================================================
# SESSION STATE
# ============================================================

if "messages" not in st.session_state:
    st.session_state.messages = []
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
if "remediation_log" not in st.session_state:
    st.session_state.remediation_log = []


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.markdown("### 🔍 AI Dependency Analyzer")
    st.markdown("*Automated Impact Analysis & Remediation*")
    st.markdown("---")
    
    # Quick actions
    st.markdown("#### ⚡ Quick Actions")
    
    quick_actions = {
        "🌐 System Overview": "Give me a complete system overview with health status of all services",
        "📊 Analyze Logs": "Analyze the latest logs and telemetry data for anomalies and hidden dependencies",
        "🔴 Error Analysis": "Analyze all ERROR level logs and identify the most critical issues",
        "💥 Blast Radius - DB": "Map the blast radius if postgres-db goes down",
        "💥 Blast Radius - Cache": "Map the blast radius if cache-layer fails",
        "🛡️ Security Scan": "Create remediation plans for all security vulnerabilities",
        "📋 Full Remediation": "Generate a complete remediation plan for all known vulnerabilities",
        "🔧 Execute Safe Fixes": "Execute all auto-approved remediation actions"
    }
    
    for label, prompt in quick_actions.items():
        if st.button(label, use_container_width=True):
            st.session_state.pending_action = prompt
    
    st.markdown("---")
    
    # Service selector for targeted analysis
    st.markdown("#### 🎯 Targeted Analysis")
    selected_service = st.selectbox("Select a service:", list(SERVICES.keys()))
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("📊 Analyze", use_container_width=True):
            st.session_state.pending_action = f"Analyze logs and health metrics for {selected_service}"
    with col2:
        if st.button("💥 Blast", use_container_width=True):
            st.session_state.pending_action = f"Map the blast radius if {selected_service} goes down. Show all affected services and cascading effects."
    
    st.markdown("---")
    
    # Architecture info
    st.markdown("#### 🏗️ Architecture")
    st.markdown("""
    - **LLM**: GPT-4o via TCS GenAI Lab
    - **Agent**: LangGraph with smart routing
    - **Memory**: Conversation-scoped
    - **Guardrails**: Input/Output validation + Risk-based approval
    - **Data**: Synthetic logs & telemetry
    """)
    
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.thread_id = str(uuid.uuid4())
        st.rerun()


# ============================================================
# MAIN CONTENT
# ============================================================

st.markdown('<div class="main-header">🔍 Automated Dependency Analysis & Remediation</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">AI-powered dependency inference, blast radius mapping, and guardrailed autonomous remediation</div>', unsafe_allow_html=True)

# ============================================================
# DASHBOARD METRICS
# ============================================================

telemetry = generate_telemetry()
incidents = generate_incidents()

# Calculate metrics
healthy_count = sum(1 for t in telemetry.values() if t["error_rate_pct"] <= 5 and t["avg_latency_ms"] <= 500)
degraded_count = sum(1 for t in telemetry.values() if 5 < t["error_rate_pct"] <= 15 or 500 < t["avg_latency_ms"] <= 1500)
critical_count = len(telemetry) - healthy_count - degraded_count
critical_vulns = len([v for v in VULNERABILITIES if v["severity"] == "critical"])
open_incidents = len([i for i in incidents if i["status"] in ["Open", "In Progress"]])

col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    st.markdown(f"""<div class="metric-card"><h3>🟢 {healthy_count}</h3><p>Healthy Services</p></div>""", unsafe_allow_html=True)
with col2:
    st.markdown(f"""<div class="metric-card"><h3>🟡 {degraded_count}</h3><p>Degraded</p></div>""", unsafe_allow_html=True)
with col3:
    st.markdown(f"""<div class="metric-card"><h3>🔴 {critical_count}</h3><p>Critical</p></div>""", unsafe_allow_html=True)
with col4:
    st.markdown(f"""<div class="metric-card"><h3>⚠️ {critical_vulns}</h3><p>Critical Vulns</p></div>""", unsafe_allow_html=True)
with col5:
    st.markdown(f"""<div class="metric-card"><h3>🎫 {open_incidents}</h3><p>Open Incidents</p></div>""", unsafe_allow_html=True)

st.markdown("---")

# ============================================================
# TABS: Chat | Dependencies | Vulnerabilities | Incidents
# ============================================================

tab_chat, tab_deps, tab_vulns, tab_incidents = st.tabs(["💬 AI Agent Chat", "🕸️ Dependency Map", "🛡️ Vulnerabilities", "🚨 Incidents"])

# ---- TAB 1: CHAT ----
with tab_chat:
    # Display chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
    
    # Handle pending quick action
    if "pending_action" in st.session_state:
        prompt = st.session_state.pending_action
        del st.session_state.pending_action
        
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)
        
        with st.chat_message("assistant"):
            with st.spinner("🤖 Analyzing..."):
                try:
                    response = run_agent(prompt, st.session_state.thread_id)
                    st.markdown(response)
                    st.session_state.messages.append({"role": "assistant", "content": response})
                except Exception as e:
                    error_msg = f"❌ Error: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})
        st.rerun()
    
    # Chat input
    if prompt := st.chat_input("Ask about dependencies, blast radius, or remediation..."):
        # Input guardrail
        input_check = check_input_guardrail(prompt)
        if not input_check["is_safe"]:
            st.warning(f"⚠️ Input blocked: {', '.join(input_check['warnings'])}")
        else:
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            
            with st.chat_message("assistant"):
                with st.spinner("🤖 Analyzing..."):
                    try:
                        response = run_agent(prompt, st.session_state.thread_id)
                        st.markdown(response)
                        st.session_state.messages.append({"role": "assistant", "content": response})
                    except Exception as e:
                        error_msg = f"❌ Error: {str(e)}"
                        st.error(error_msg)
                        st.session_state.messages.append({"role": "assistant", "content": error_msg})
            st.rerun()


# ---- TAB 2: DEPENDENCY MAP ----
with tab_deps:
    st.markdown("### 🕸️ Service Dependency Map")
    st.markdown("Visual representation of all service dependencies (direct, indirect, and hidden)")
    
    # Generate Mermaid-style dependency graph using streamlit
    view_mode = st.radio("View Mode:", ["All Dependencies", "By Service"], horizontal=True)
    
    if view_mode == "By Service":
        svc = st.selectbox("Select service to explore:", list(DEPENDENCIES.keys()), key="dep_svc")
        deps = DEPENDENCIES.get(svc, {})
        svc_info = SERVICES.get(svc, {})
        
        st.markdown(f"**{svc}** ({svc_info.get('type', '')} | {svc_info.get('language', '')} | Criticality: {svc_info.get('criticality', '')})")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("**🔵 Direct Dependencies**")
            for d in deps.get("direct", []):
                crit = SERVICES.get(d, {}).get("criticality", "")
                st.markdown(f"- `{d}` ({crit})")
            if not deps.get("direct"):
                st.markdown("*None*")
        
        with col2:
            st.markdown("**🟡 Indirect Dependencies**")
            for d in deps.get("indirect", []):
                crit = SERVICES.get(d, {}).get("criticality", "")
                st.markdown(f"- `{d}` ({crit})")
            if not deps.get("indirect"):
                st.markdown("*None*")
        
        with col3:
            st.markdown("**🔴 Hidden Dependencies**")
            for d in deps.get("hidden", []):
                crit = SERVICES.get(d, {}).get("criticality", "")
                st.markdown(f"- `{d}` ({crit})")
            if not deps.get("hidden"):
                st.markdown("*None*")
        
        # Show reverse deps (who depends on this service)
        st.markdown("---")
        st.markdown(f"**📥 Services that depend on `{svc}`:**")
        reverse_deps = []
        for s, d in DEPENDENCIES.items():
            all_deps = d.get("direct", []) + d.get("indirect", []) + d.get("hidden", [])
            if svc in all_deps:
                dep_type = "direct" if svc in d.get("direct", []) else ("indirect" if svc in d.get("indirect", []) else "hidden")
                reverse_deps.append(f"- `{s}` ({dep_type})")
        
        if reverse_deps:
            for rd in reverse_deps:
                st.markdown(rd)
        else:
            st.markdown("*No services depend on this one*")
    
    else:
        # Full dependency matrix
        st.markdown("#### Dependency Matrix")
        
        import pandas as pd
        
        svc_list = list(DEPENDENCIES.keys())
        matrix_data = []
        for svc in svc_list:
            row = {"Service": svc}
            deps = DEPENDENCIES.get(svc, {})
            all_deps = deps.get("direct", []) + deps.get("indirect", []) + deps.get("hidden", [])
            for target in list(SERVICES.keys()):
                if target in deps.get("direct", []):
                    row[target] = "🔵"
                elif target in deps.get("indirect", []):
                    row[target] = "🟡"
                elif target in deps.get("hidden", []):
                    row[target] = "🔴"
                else:
                    row[target] = ""
            matrix_data.append(row)
        
        df = pd.DataFrame(matrix_data)
        df = df.set_index("Service")
        st.dataframe(df, use_container_width=True, height=420)
        
        st.markdown("**Legend:** 🔵 Direct | 🟡 Indirect | 🔴 Hidden (discovered from logs)")


# ---- TAB 3: VULNERABILITIES ----
with tab_vulns:
    st.markdown("### 🛡️ Known Vulnerabilities")
    
    # Filters
    col1, col2 = st.columns(2)
    with col1:
        sev_filter = st.multiselect("Severity:", ["critical", "high", "medium", "low"], default=["critical", "high", "medium", "low"])
    with col2:
        type_filter = st.multiselect("Type:", ["security", "performance", "reliability", "configuration", "dependency"], 
                                      default=["security", "performance", "reliability", "configuration", "dependency"])
    
    filtered_vulns = [v for v in VULNERABILITIES if v["severity"] in sev_filter and v["type"] in type_filter]
    
    for vuln in filtered_vulns:
        severity = vuln["severity"]
        badge_class = f"badge-{severity}"
        
        with st.expander(f"{vuln['id']} | {vuln['title']} | {vuln['service']}"):
            col1, col2, col3 = st.columns(3)
            with col1:
                st.markdown(f"**Severity:** <span class='{badge_class}'>{severity.upper()}</span>", unsafe_allow_html=True)
            with col2:
                st.markdown(f"**Type:** {vuln['type']}")
            with col3:
                st.markdown(f"**Service:** `{vuln['service']}`")
            
            st.markdown(f"**Description:** {vuln['description']}")
            st.markdown(f"**Remediation:** {vuln['remediation']}")
            if vuln.get("cve"):
                st.markdown(f"**CVE:** {vuln['cve']}")
            
            if st.button(f"🤖 AI Remediate {vuln['id']}", key=f"rem_{vuln['id']}"):
                st.session_state.pending_action = f"Create a detailed remediation plan for {vuln['id']}: {vuln['title']} in {vuln['service']}"
                st.rerun()


# ---- TAB 4: INCIDENTS ----
with tab_incidents:
    st.markdown("### 🚨 Recent Incidents")
    
    incidents = generate_incidents()
    
    for inc in incidents:
        status_icon = {"Open": "🔴", "In Progress": "🟡", "Resolved": "🟢", "Closed": "⚪"}.get(inc["status"], "⚪")
        
        with st.expander(f"{status_icon} {inc['id']} | {inc['title']}"):
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.markdown(f"**Severity:** {inc['severity']}")
            with col2:
                st.markdown(f"**Status:** {inc['status']}")
            with col3:
                st.markdown(f"**Service:** `{inc['affected_service']}`")
            with col4:
                st.markdown(f"**Team:** {inc['assigned_team']}")
            
            st.markdown(f"**Root Cause:** {inc['root_cause']}")
            st.markdown(f"**Impact:** {inc['impact']}")
            
            if inc.get("related_services"):
                st.markdown(f"**Related Services:** {', '.join(inc['related_services'])}")
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button(f"💥 Blast Radius", key=f"blast_{inc['id']}"):
                    st.session_state.pending_action = f"Map the blast radius for {inc['affected_service']} failure. Context: {inc['title']}"
                    st.rerun()
            with col2:
                if st.button(f"🔧 Remediate", key=f"fix_{inc['id']}"):
                    st.session_state.pending_action = f"Create remediation plan for incident {inc['id']}: {inc['title']} affecting {inc['affected_service']}. Root cause: {inc['root_cause']}"
                    st.rerun()


# ============================================================
# FOOTER
# ============================================================

st.markdown("---")
st.markdown(
    """<div style='text-align: center; color: #9ca3af; font-size: 0.8rem;'>
    AI Friday Season 2 Hackathon | Automated Dependency & Impact Analysis with Autonomous Remediation<br>
    Built with LangGraph + GPT-4o + Streamlit | Guardrailed Autonomous Remediation
    </div>""",
    unsafe_allow_html=True
)
