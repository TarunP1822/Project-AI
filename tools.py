"""
Agent Tools Module
Defines tools that the LangGraph agent can invoke:
- analyze_logs: Parse logs and telemetry to discover dependencies
- map_blast_radius: Calculate impact of a service failure
- create_remediation: Generate backlog items and remediation plans
- get_service_info: Retrieve service details and health metrics
- execute_remediation: Execute approved remediation actions (simulated)
"""

import json
from typing import Dict, List, Optional
from langchain_core.tools import tool
from synthetic_data import SERVICES, DEPENDENCIES, VULNERABILITIES, generate_logs, generate_incidents, generate_telemetry
from guardrails import assess_risk, validate_remediation_plan


@tool
def analyze_logs(service_name: Optional[str] = None, log_level: Optional[str] = None) -> str:
    """
    Analyze synthetic application logs and telemetry to discover dependencies,
    anomalies, and patterns. Optionally filter by service name or log level.
    
    Args:
        service_name: Optional service to filter logs for (e.g., 'order-service')
        log_level: Optional log level filter ('ERROR', 'WARN', 'INFO')
    
    Returns:
        Analysis summary with discovered patterns and dependencies.
    """
    logs = generate_logs(200)
    telemetry = generate_telemetry()
    
    # Filter logs
    filtered = logs
    if service_name:
        filtered = [l for l in filtered if l["service"] == service_name]
    if log_level:
        filtered = [l for l in filtered if l["level"] == log_level]
    
    # Analyze patterns
    error_logs = [l for l in filtered if l["level"] == "ERROR"]
    warn_logs = [l for l in filtered if l["level"] == "WARN"]
    
    # Extract service mentions from log messages (dependency discovery)
    discovered_deps = {}
    for log in filtered:
        src = log["service"]
        for svc in SERVICES:
            if svc != src and svc in log["message"]:
                if src not in discovered_deps:
                    discovered_deps[src] = set()
                discovered_deps[src].add(svc)
    
    # Convert sets to lists for JSON
    discovered_deps = {k: list(v) for k, v in discovered_deps.items()}
    
    # Build analysis
    service_error_counts = {}
    for log in error_logs:
        svc = log["service"]
        service_error_counts[svc] = service_error_counts.get(svc, 0) + 1
    
    # Get telemetry for unhealthy services
    unhealthy = []
    for svc, metrics in telemetry.items():
        if metrics["error_rate_pct"] > 5 or metrics["avg_latency_ms"] > 500:
            unhealthy.append({
                "service": svc,
                "error_rate": f"{metrics['error_rate_pct']:.1f}%",
                "avg_latency": f"{metrics['avg_latency_ms']:.0f}ms",
                "cpu_usage": f"{metrics['cpu_usage_pct']:.1f}%",
                "memory_usage": f"{metrics['memory_usage_pct']:.1f}%"
            })
    
    analysis = {
        "summary": {
            "total_logs_analyzed": len(filtered),
            "error_count": len(error_logs),
            "warning_count": len(warn_logs),
            "services_analyzed": len(set(l["service"] for l in filtered)),
            "time_range": f"{filtered[0]['timestamp'] if filtered else 'N/A'} to {filtered[-1]['timestamp'] if filtered else 'N/A'}"
        },
        "error_hotspots": dict(sorted(service_error_counts.items(), key=lambda x: x[1], reverse=True)[:5]),
        "discovered_dependencies": discovered_deps,
        "unhealthy_services": unhealthy,
        "sample_errors": [{"service": l["service"], "message": l["message"], "timestamp": l["timestamp"]} for l in error_logs[:5]],
        "recommendations": []
    }
    
    # Add recommendations based on findings
    if unhealthy:
        analysis["recommendations"].append(f"⚠️ {len(unhealthy)} services showing degraded performance - investigate immediately")
    if service_error_counts:
        top_error_svc = max(service_error_counts, key=service_error_counts.get)
        analysis["recommendations"].append(f"🔴 '{top_error_svc}' has highest error count ({service_error_counts[top_error_svc]}) - prioritize investigation")
    if discovered_deps:
        hidden_count = sum(len(v) for v in discovered_deps.values())
        analysis["recommendations"].append(f"🔍 Discovered {hidden_count} dependency connections from log correlation")
    
    return json.dumps(analysis, indent=2)


@tool
def map_blast_radius(service_name: str) -> str:
    """
    Calculate the blast radius when a given service experiences an outage.
    Shows all directly and indirectly impacted services, cascading effects,
    and risk assessment.
    
    Args:
        service_name: The service that is failing/impacted (e.g., 'postgres-db')
    
    Returns:
        Blast radius map showing all affected services and impact severity.
    """
    if service_name not in SERVICES:
        return json.dumps({"error": f"Service '{service_name}' not found. Available: {list(SERVICES.keys())}"})
    
    # Find all services that depend on the failing service (reverse dependency lookup)
    directly_affected = []
    indirectly_affected = []
    hidden_affected = []
    
    for svc, deps in DEPENDENCIES.items():
        if service_name in deps.get("direct", []):
            directly_affected.append(svc)
        if service_name in deps.get("indirect", []):
            indirectly_affected.append(svc)
        if service_name in deps.get("hidden", []):
            hidden_affected.append(svc)
    
    # Calculate cascading effects (second-order impacts)
    cascading = []
    all_first_order = set(directly_affected + indirectly_affected + hidden_affected)
    for affected_svc in all_first_order:
        for svc, deps in DEPENDENCIES.items():
            if affected_svc in deps.get("direct", []) and svc not in all_first_order and svc != service_name:
                cascading.append({"service": svc, "via": affected_svc})
    
    # Get relevant vulnerabilities
    related_vulns = [v for v in VULNERABILITIES if v["service"] == service_name or v["service"] in directly_affected]
    
    # Risk assessment
    total_affected = len(set(directly_affected + indirectly_affected + hidden_affected + [c["service"] for c in cascading]))
    critical_affected = sum(1 for s in directly_affected if SERVICES.get(s, {}).get("criticality") == "critical")
    
    if critical_affected >= 2 or total_affected >= 6:
        overall_risk = "CRITICAL"
    elif critical_affected >= 1 or total_affected >= 4:
        overall_risk = "HIGH"
    elif total_affected >= 2:
        overall_risk = "MEDIUM"
    else:
        overall_risk = "LOW"
    
    blast_radius = {
        "failing_service": {
            "name": service_name,
            "info": SERVICES[service_name],
            "dependencies": DEPENDENCIES.get(service_name, {})
        },
        "impact": {
            "directly_affected": [{"service": s, "criticality": SERVICES.get(s, {}).get("criticality", "unknown"), "type": "direct"} for s in directly_affected],
            "indirectly_affected": [{"service": s, "criticality": SERVICES.get(s, {}).get("criticality", "unknown"), "type": "indirect"} for s in indirectly_affected],
            "hidden_affected": [{"service": s, "criticality": SERVICES.get(s, {}).get("criticality", "unknown"), "type": "hidden"} for s in hidden_affected],
            "cascading_effects": cascading
        },
        "risk_assessment": {
            "overall_risk": overall_risk,
            "total_services_affected": total_affected,
            "critical_services_affected": critical_affected,
            "total_services_in_system": len(SERVICES)
        },
        "related_vulnerabilities": [{"id": v["id"], "title": v["title"], "severity": v["severity"]} for v in related_vulns],
        "recommended_actions": _get_blast_radius_recommendations(service_name, directly_affected, overall_risk)
    }
    
    return json.dumps(blast_radius, indent=2)


def _get_blast_radius_recommendations(service_name: str, affected: List[str], risk: str) -> List[str]:
    """Generate recommendations based on blast radius analysis."""
    recs = []
    if risk in ["CRITICAL", "HIGH"]:
        recs.append(f"🚨 Immediately notify on-call teams for: {', '.join(affected[:3])}")
        recs.append("🔄 Activate incident response protocol")
    recs.append(f"📊 Monitor dependent services for cascading failures")
    recs.append(f"🛡️ Consider enabling circuit breakers for {service_name}")
    if any(SERVICES.get(s, {}).get("criticality") == "critical" for s in affected):
        recs.append("⚡ Critical services affected - consider failover activation")
    return recs


@tool
def create_remediation(vulnerability_id: Optional[str] = None, service_name: Optional[str] = None, issue_type: Optional[str] = None) -> str:
    """
    Generate remediation backlog items and action plans for identified issues.
    Can target a specific vulnerability, service, or issue type.
    
    Args:
        vulnerability_id: Specific vulnerability to remediate (e.g., 'VULN-001')
        service_name: Generate remediation for all issues in a service
        issue_type: Filter by type ('security', 'performance', 'reliability', 'configuration', 'dependency')
    
    Returns:
        Remediation plan with backlog items, priorities, and guardrail assessments.
    """
    # Find relevant vulnerabilities
    target_vulns = VULNERABILITIES
    if vulnerability_id:
        target_vulns = [v for v in VULNERABILITIES if v["id"] == vulnerability_id]
    if service_name:
        target_vulns = [v for v in target_vulns if v["service"] == service_name]
    if issue_type:
        target_vulns = [v for v in target_vulns if v["type"] == issue_type]
    
    if not target_vulns:
        return json.dumps({"message": "No matching vulnerabilities found.", "available_ids": [v["id"] for v in VULNERABILITIES]})
    
    # Generate backlog items
    backlog_items = []
    remediation_actions = []
    
    severity_to_action_map = {
        "security": "modify_auth",
        "performance": "add_index",
        "reliability": "add_retry_logic",
        "configuration": "update_config",
        "dependency": "upgrade_dependency"
    }
    
    priority_map = {"critical": "P1", "high": "P2", "medium": "P3", "low": "P4"}
    effort_map = {"critical": "2-4 hours", "high": "4-8 hours", "medium": "1-2 days", "low": "2-5 days"}
    
    for vuln in target_vulns:
        # Get affected services for blast radius
        deps = DEPENDENCIES.get(vuln["service"], {})
        affected = deps.get("direct", []) + deps.get("indirect", [])
        
        action_type = severity_to_action_map.get(vuln["type"], "update_config")
        
        backlog_item = {
            "ticket_id": f"REM-{vuln['id'].split('-')[1]}",
            "title": f"[{vuln['severity'].upper()}] {vuln['title']}",
            "description": vuln["description"],
            "target_service": vuln["service"],
            "priority": priority_map.get(vuln["severity"], "P3"),
            "estimated_effort": effort_map.get(vuln["severity"], "1-2 days"),
            "remediation_steps": vuln["remediation"],
            "action_type": action_type,
            "affected_services": affected,
            "assigned_team": SERVICES.get(vuln["service"], {}).get("team", "platform"),
            "labels": [vuln["type"], vuln["severity"], vuln["service"]],
            "status": "Open"
        }
        
        # Run guardrail assessment
        remediation_action = {
            "target_service": vuln["service"],
            "action_type": action_type,
            "severity": vuln["severity"],
            "affected_services": affected
        }
        
        guardrail_result = assess_risk(remediation_action)
        backlog_item["guardrail_assessment"] = guardrail_result
        
        backlog_items.append(backlog_item)
        remediation_actions.append(remediation_action)
    
    # Validate overall plan
    plan_validation = validate_remediation_plan(remediation_actions)
    
    result = {
        "remediation_plan": {
            "total_items": len(backlog_items),
            "by_priority": {
                "P1": len([b for b in backlog_items if b["priority"] == "P1"]),
                "P2": len([b for b in backlog_items if b["priority"] == "P2"]),
                "P3": len([b for b in backlog_items if b["priority"] == "P3"]),
                "P4": len([b for b in backlog_items if b["priority"] == "P4"])
            }
        },
        "backlog_items": backlog_items,
        "plan_validation": plan_validation["summary"],
        "auto_executable": [b["ticket_id"] for b in backlog_items if b["guardrail_assessment"]["approval_status"] == "auto_approved"],
        "needs_approval": [b["ticket_id"] for b in backlog_items if b["guardrail_assessment"]["requires_human_approval"]],
        "blocked": [b["ticket_id"] for b in backlog_items if b["guardrail_assessment"]["is_blocked"]]
    }
    
    return json.dumps(result, indent=2)


@tool
def get_service_info(service_name: str) -> str:
    """
    Get detailed information about a specific service including its metadata,
    dependencies, known vulnerabilities, and current health metrics.
    
    Args:
        service_name: Name of the service (e.g., 'order-service', 'postgres-db')
    
    Returns:
        Comprehensive service information.
    """
    if service_name not in SERVICES:
        return json.dumps({
            "error": f"Service '{service_name}' not found.",
            "available_services": list(SERVICES.keys())
        })
    
    telemetry = generate_telemetry()
    
    service_info = {
        "service": service_name,
        "metadata": SERVICES[service_name],
        "dependencies": DEPENDENCIES.get(service_name, {"direct": [], "indirect": [], "hidden": []}),
        "known_vulnerabilities": [v for v in VULNERABILITIES if v["service"] == service_name],
        "health_metrics": telemetry.get(service_name, {}),
        "incidents": [i for i in generate_incidents() if i["affected_service"] == service_name]
    }
    
    return json.dumps(service_info, indent=2, default=str)


@tool
def execute_remediation(ticket_id: str, approved: bool = False) -> str:
    """
    Execute a remediation action (simulated). Applies guardrails before execution.
    Actions requiring approval will only execute if approved=True.
    
    Args:
        ticket_id: The remediation ticket ID (e.g., 'REM-001')
        approved: Whether human approval has been granted for this action
    
    Returns:
        Execution result with status and details.
    """
    # Find the vulnerability
    vuln_num = ticket_id.replace("REM-", "VULN-")
    matching = [v for v in VULNERABILITIES if v["id"] == vuln_num]
    
    if not matching:
        return json.dumps({"error": f"Ticket '{ticket_id}' not found"})
    
    vuln = matching[0]
    deps = DEPENDENCIES.get(vuln["service"], {})
    affected = deps.get("direct", []) + deps.get("indirect", [])
    
    # Run guardrail check
    severity_to_action = {
        "security": "modify_auth",
        "performance": "add_index",
        "reliability": "add_retry_logic",
        "configuration": "update_config",
        "dependency": "upgrade_dependency"
    }
    
    action = {
        "target_service": vuln["service"],
        "action_type": severity_to_action.get(vuln["type"], "update_config"),
        "severity": vuln["severity"],
        "affected_services": affected
    }
    
    risk = assess_risk(action)
    
    # Check if execution is allowed
    if risk["is_blocked"]:
        return json.dumps({
            "status": "BLOCKED",
            "ticket_id": ticket_id,
            "reason": "Action blocked by guardrail policy. This action requires manual intervention.",
            "risk_assessment": risk
        })
    
    if risk["requires_human_approval"] and not approved:
        return json.dumps({
            "status": "AWAITING_APPROVAL",
            "ticket_id": ticket_id,
            "reason": "This action requires human approval. Set approved=True to proceed.",
            "risk_assessment": risk
        })
    
    # Simulate execution
    return json.dumps({
        "status": "EXECUTED",
        "ticket_id": ticket_id,
        "vulnerability": vuln["id"],
        "service": vuln["service"],
        "action_performed": vuln["remediation"],
        "risk_assessment": risk,
        "execution_log": [
            f"✅ Pre-flight checks passed for {vuln['service']}",
            f"✅ Backup created: snapshot_{vuln['service']}_{ticket_id}",
            f"✅ Applied fix: {vuln['remediation'][:80]}...",
            f"✅ Post-deployment health check: PASSED",
            f"✅ Monitoring alert configured for 24h observation"
        ],
        "rollback_available": True,
        "monitoring_window": "24 hours"
    })


@tool 
def get_system_overview() -> str:
    """
    Get a high-level overview of the entire system including all services,
    their health status, dependency count, and vulnerability summary.
    Takes no arguments.
    
    Returns:
        System-wide overview dashboard data.
    """
    telemetry = generate_telemetry()
    
    service_summaries = []
    for svc_name, svc_info in SERVICES.items():
        deps = DEPENDENCIES.get(svc_name, {})
        vulns = [v for v in VULNERABILITIES if v["service"] == svc_name]
        metrics = telemetry.get(svc_name, {})
        
        health = "🟢 Healthy"
        if metrics.get("error_rate_pct", 0) > 10:
            health = "🔴 Critical"
        elif metrics.get("error_rate_pct", 0) > 5 or metrics.get("avg_latency_ms", 0) > 500:
            health = "🟡 Degraded"
        
        service_summaries.append({
            "name": svc_name,
            "type": svc_info["type"],
            "criticality": svc_info["criticality"],
            "health": health,
            "direct_deps": len(deps.get("direct", [])),
            "total_deps": len(deps.get("direct", [])) + len(deps.get("indirect", [])) + len(deps.get("hidden", [])),
            "vulnerability_count": len(vulns),
            "critical_vulns": len([v for v in vulns if v["severity"] == "critical"])
        })
    
    overview = {
        "system_summary": {
            "total_services": len(SERVICES),
            "healthy": len([s for s in service_summaries if "Healthy" in s["health"]]),
            "degraded": len([s for s in service_summaries if "Degraded" in s["health"]]),
            "critical": len([s for s in service_summaries if "Critical" in s["health"]]),
            "total_vulnerabilities": len(VULNERABILITIES),
            "critical_vulnerabilities": len([v for v in VULNERABILITIES if v["severity"] == "critical"])
        },
        "services": service_summaries,
        "top_risks": sorted(
            [v for v in VULNERABILITIES if v["severity"] in ["critical", "high"]],
            key=lambda x: 0 if x["severity"] == "critical" else 1
        )[:5]
    }
    
    return json.dumps(overview, indent=2)


# List of all tools for the agent
ALL_TOOLS = [
    analyze_logs,
    map_blast_radius,
    create_remediation,
    get_service_info,
    execute_remediation,
    get_system_overview
]
