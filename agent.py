"""
LangGraph Agent Module
Implements the AI agent with:
- Conditional routing (analyze → assess → remediate)
- Memory (conversation history)
- Tool integration
- Guardrail enforcement
"""

import os
import json
from typing import Annotated, TypedDict, Sequence
from dotenv import load_dotenv

from langchain_openai import ChatOpenAI
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver

from tools import ALL_TOOLS
from guardrails import check_input_guardrail, check_output_guardrail

load_dotenv()

# ============================================================
# LLM CONFIGURATION
# ============================================================

def get_llm():
    """Initialize the LLM with TCS GenAI Lab gateway."""
    import httpx
    
    http_client = httpx.Client(verify=False)
    
    return ChatOpenAI(
        model=os.getenv("MODEL_NAME", "azure/genailab-maas-gpt-4o"),
        api_key=os.getenv("OPENAI_API_KEY"),
        base_url=os.getenv("OPENAI_API_BASE", "https://genailab.tcs.in"),
        temperature=0.1,
        max_tokens=4096,
        http_client=http_client,
    )


# ============================================================
# AGENT STATE
# ============================================================

class AgentState(TypedDict):
    """State maintained across the agent graph."""
    messages: Annotated[Sequence[BaseMessage], lambda x, y: list(x) + list(y)]
    current_phase: str  # analyze, assess, remediate, complete
    guardrail_status: str  # safe, warning, blocked


# ============================================================
# SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = """You are an AI-powered Dependency Analysis and Remediation Agent for enterprise application portfolios.

Your capabilities:
1. **Analyze Logs & Telemetry**: Parse application logs to discover hidden dependencies, anomalies, and error patterns.
2. **Map Blast Radius**: Calculate the cascading impact when a service fails - showing direct, indirect, and hidden dependencies.
3. **Create Remediation Plans**: Generate prioritized backlog items with effort estimates, team assignments, and guardrail assessments.
4. **Execute Remediations**: Safely execute approved fixes with pre-flight checks, backups, and monitoring.
5. **System Overview**: Provide a dashboard view of all services, health status, and risk posture.

Guidelines:
- Always start by understanding the user's concern before diving into analysis.
- When analyzing, look for HIDDEN dependencies that aren't in the official service catalog.
- When mapping blast radius, consider cascading (second-order) effects.
- For remediation, ALWAYS run guardrail checks. Clearly communicate what's auto-approved vs needs human approval vs blocked.
- Present findings in a clear, structured way with risk levels and priorities.
- If a remediation action is blocked by guardrails, explain WHY and what manual steps are needed.

The ecosystem has 59 services across 8 layers: edge (edge-cdn, load-balancer-primary, load-balancer-secondary, waf-gateway), api (api-gateway-v2, api-gateway-internal, service-mesh-istio, graphql-gateway), business (user-service, auth-service, session-service, order-service, payment-service, payment-gateway-adapter, inventory-service, catalog-service, pricing-service, search-service, recommendation-service, notification-service, email-renderer, shipping-service, returns-service, loyalty-service, review-service, cms-service, fraud-detection-service, audit-service, report-service, file-upload-service), middleware (kafka-cluster, rabbitmq-cluster, redis-cache-primary, redis-cache-replica, elasticsearch-cluster, celery-workers), data (postgres-primary, postgres-replica-1, postgres-replica-2, mongodb-cluster, dynamodb-sessions, s3-storage, data-warehouse), platform (kubernetes-cluster, vault-secrets, consul-discovery, config-server, ci-cd-pipeline, terraform-controller, dns-service), monitoring (prometheus-server, grafana-dashboards, elk-stack, jaeger-tracing, pagerduty-integration, statuspage-service), integration (stripe-integration, sendgrid-integration, twilio-integration).

IMPORTANT: Keep responses concise. Use short tables or bullet summaries. Maximum 10-15 lines unless the user explicitly asks for detail. No long lists - summarize counts and highlight only critical items."""

# ============================================================
# GRAPH NODES
# ============================================================

def agent_node(state: AgentState):
    """Main agent reasoning node - calls LLM with tools."""
    llm = get_llm()
    llm_with_tools = llm.bind_tools(ALL_TOOLS)
    
    messages = list(state["messages"])
    
    # Add system prompt if not already present
    if not messages or not isinstance(messages[0], SystemMessage):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + messages
    
    response = llm_with_tools.invoke(messages)
    
    return {
        "messages": [response],
        "current_phase": state.get("current_phase", "analyze"),
        "guardrail_status": state.get("guardrail_status", "safe")
    }


def guardrail_node(state: AgentState):
    """Check guardrails on the latest message."""
    messages = list(state["messages"])
    last_msg = messages[-1] if messages else None
    
    if last_msg and isinstance(last_msg, AIMessage) and last_msg.content:
        output_check = check_output_guardrail(last_msg.content)
        if not output_check["is_safe"]:
            return {
                "messages": [AIMessage(content=output_check["output"])],
                "guardrail_status": "blocked",
                "current_phase": state.get("current_phase", "analyze")
            }
    
    return {
        "messages": [],
        "guardrail_status": "safe",
        "current_phase": state.get("current_phase", "analyze")
    }


# ============================================================
# ROUTING LOGIC
# ============================================================

def should_continue(state: AgentState) -> str:
    """Determine the next step based on the last message."""
    messages = state["messages"]
    last_message = messages[-1]
    
    # If guardrail blocked, end
    if state.get("guardrail_status") == "blocked":
        return "end"
    
    # If the LLM wants to call tools, route to tools
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "tools"
    
    # Otherwise, check guardrails then end
    return "guardrail"


def after_guardrail(state: AgentState) -> str:
    """After guardrail check, either end or continue."""
    if state.get("guardrail_status") == "blocked":
        return "end"
    return "end"


# ============================================================
# BUILD GRAPH
# ============================================================

def create_agent():
    """Build and return the LangGraph agent."""
    
    # Create tool node
    tool_node = ToolNode(ALL_TOOLS)
    
    # Build graph
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)
    workflow.add_node("guardrail", guardrail_node)
    
    # Set entry point
    workflow.set_entry_point("agent")
    
    # Add routing edges
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "guardrail": "guardrail",
            "end": END
        }
    )
    
    # After tools, go back to agent
    workflow.add_edge("tools", "agent")
    
    # After guardrail, decide
    workflow.add_conditional_edges(
        "guardrail",
        after_guardrail,
        {
            "end": END
        }
    )
    
    # Compile with memory
    memory = MemorySaver()
    app = workflow.compile(checkpointer=memory)
    
    return app


def run_agent(user_input: str, thread_id: str = "default"):
    """
    Run the agent with a user input message.
    Returns the agent's response.
    """
    # Input guardrail
    input_check = check_input_guardrail(user_input)
    if not input_check["is_safe"]:
        return f"⚠️ Input blocked by guardrails: {', '.join(input_check['warnings'])}"
    
    agent = create_agent()
    
    config = {"configurable": {"thread_id": thread_id}}
    
    result = agent.invoke(
        {
            "messages": [HumanMessage(content=user_input)],
            "current_phase": "analyze",
            "guardrail_status": "safe"
        },
        config=config
    )
    
    # Extract final response
    messages = result["messages"]
    for msg in reversed(messages):
        if isinstance(msg, AIMessage) and msg.content and not msg.tool_calls:
            return msg.content
    
    return "I completed the analysis but couldn't generate a summary. Please try asking a more specific question."


if __name__ == "__main__":
    # Quick test
    response = run_agent("Give me a system overview")
    print(response)
