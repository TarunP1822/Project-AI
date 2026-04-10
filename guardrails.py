"""
Guardrails Module
Implements safety checks, severity-based approval workflows,
and policy enforcement for autonomous remediation.
"""

from enum import Enum
from typing import Dict, List, Optional
from datetime import datetime


class RiskLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ApprovalStatus(Enum):
    AUTO_APPROVED = "auto_approved"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"


# ============================================================
# REMEDIATION POLICIES
# ============================================================

REMEDIATION_POLICIES = {
    "auto_approve_rules": {
        "max_risk_level": RiskLevel.LOW,
        "allowed_action_types": [
            "add_index",
            "update_config",
            "add_retry_logic",
            "upgrade_dependency",
            "add_monitoring"
        ],
        "blocked_services": [],  # Critical services that always need manual approval
        "max_affected_services": 2,
        "allowed_during_business_hours_only": False
    },
    "require_review_rules": {
        "risk_levels": [RiskLevel.MEDIUM, RiskLevel.HIGH],
        "action_types": [
            "modify_auth",
            "change_database_schema",
            "update_pipeline",
            "rotate_credentials",
            "modify_network_rules"
        ]
    },
    "always_block_rules": {
        "risk_levels": [RiskLevel.CRITICAL],
        "action_types": [
            "delete_database",
            "disable_service",
            "modify_production_data",
            "change_firewall_rules",
            "rollback_deployment"
        ],
        "services": ["payment-service", "postgres-db"]  # Never auto-remediate these
    }
}


def assess_risk(remediation_action: Dict) -> Dict:
    """
    Assess the risk level of a proposed remediation action.
    Returns risk assessment with level, factors, and approval status.
    """
    risk_factors = []
    risk_score = 0
    
    service = remediation_action.get("target_service", "")
    action_type = remediation_action.get("action_type", "")
    severity = remediation_action.get("severity", "medium")
    affected_services = remediation_action.get("affected_services", [])
    
    # Factor 1: Service criticality
    from synthetic_data import SERVICES
    service_info = SERVICES.get(service, {})
    criticality = service_info.get("criticality", "medium")
    
    if criticality == "critical":
        risk_score += 40
        risk_factors.append(f"Target service '{service}' is CRITICAL infrastructure")
    elif criticality == "high":
        risk_score += 25
        risk_factors.append(f"Target service '{service}' has HIGH criticality")
    else:
        risk_score += 10
        risk_factors.append(f"Target service '{service}' has {criticality} criticality")
    
    # Factor 2: Action type risk
    high_risk_actions = ["modify_auth", "change_database_schema", "rotate_credentials", "modify_network_rules"]
    critical_risk_actions = ["delete_database", "disable_service", "modify_production_data", "rollback_deployment"]
    
    if action_type in critical_risk_actions:
        risk_score += 50
        risk_factors.append(f"Action type '{action_type}' is CRITICAL risk (destructive/irreversible)")
    elif action_type in high_risk_actions:
        risk_score += 30
        risk_factors.append(f"Action type '{action_type}' is HIGH risk (security-sensitive)")
    else:
        risk_score += 10
        risk_factors.append(f"Action type '{action_type}' is standard risk")
    
    # Factor 3: Blast radius
    num_affected = len(affected_services)
    if num_affected > 5:
        risk_score += 30
        risk_factors.append(f"Large blast radius: {num_affected} services affected")
    elif num_affected > 2:
        risk_score += 15
        risk_factors.append(f"Moderate blast radius: {num_affected} services affected")
    else:
        risk_score += 5
        risk_factors.append(f"Small blast radius: {num_affected} services affected")
    
    # Factor 4: Timing (business hours check)
    current_hour = datetime.now().hour
    if 9 <= current_hour <= 17:
        risk_score += 10
        risk_factors.append("Action during business hours (higher traffic)")
    
    # Determine risk level
    if risk_score >= 80:
        risk_level = RiskLevel.CRITICAL
    elif risk_score >= 55:
        risk_level = RiskLevel.HIGH
    elif risk_score >= 30:
        risk_level = RiskLevel.MEDIUM
    else:
        risk_level = RiskLevel.LOW
    
    # Determine approval status
    approval = _determine_approval(risk_level, action_type, service, num_affected)
    
    return {
        "risk_level": risk_level.value,
        "risk_score": risk_score,
        "risk_factors": risk_factors,
        "approval_status": approval.value,
        "requires_human_approval": approval == ApprovalStatus.PENDING_REVIEW,
        "is_blocked": approval == ApprovalStatus.REJECTED,
        "policy_notes": _get_policy_notes(approval, risk_level)
    }


def _determine_approval(risk_level: RiskLevel, action_type: str, service: str, num_affected: int) -> ApprovalStatus:
    """Determine approval status based on policies."""
    
    # Check always-block rules
    block_policy = REMEDIATION_POLICIES["always_block_rules"]
    if risk_level in block_policy["risk_levels"]:
        return ApprovalStatus.REJECTED
    if action_type in block_policy["action_types"]:
        return ApprovalStatus.REJECTED
    if service in block_policy["services"]:
        return ApprovalStatus.PENDING_REVIEW
    
    # Check auto-approve rules
    auto_policy = REMEDIATION_POLICIES["auto_approve_rules"]
    if (risk_level.value == auto_policy["max_risk_level"].value and 
        action_type in auto_policy["allowed_action_types"] and
        num_affected <= auto_policy["max_affected_services"]):
        return ApprovalStatus.AUTO_APPROVED
    
    # Default: require review
    return ApprovalStatus.PENDING_REVIEW


def _get_policy_notes(approval: ApprovalStatus, risk_level: RiskLevel) -> str:
    """Generate human-readable policy notes."""
    if approval == ApprovalStatus.AUTO_APPROVED:
        return "✅ This action meets auto-approval criteria. Low risk with minimal blast radius."
    elif approval == ApprovalStatus.PENDING_REVIEW:
        return f"⏳ This action requires human review. Risk level: {risk_level.value}. A team lead must approve before execution."
    elif approval == ApprovalStatus.REJECTED:
        return f"🚫 This action is BLOCKED by policy. Risk level: {risk_level.value}. This type of action cannot be auto-remediated."
    return ""


def validate_remediation_plan(plan: List[Dict]) -> Dict:
    """
    Validate an entire remediation plan (multiple actions).
    Returns overall assessment and per-action details.
    """
    results = []
    overall_risk = "low"
    blocked_count = 0
    auto_approved_count = 0
    review_count = 0
    
    for action in plan:
        assessment = assess_risk(action)
        results.append({
            "action": action,
            "assessment": assessment
        })
        
        if assessment["is_blocked"]:
            blocked_count += 1
        elif assessment["approval_status"] == "auto_approved":
            auto_approved_count += 1
        else:
            review_count += 1
        
        # Track highest risk
        risk_hierarchy = ["low", "medium", "high", "critical"]
        if risk_hierarchy.index(assessment["risk_level"]) > risk_hierarchy.index(overall_risk):
            overall_risk = assessment["risk_level"]
    
    return {
        "overall_risk": overall_risk,
        "total_actions": len(plan),
        "auto_approved": auto_approved_count,
        "pending_review": review_count,
        "blocked": blocked_count,
        "safe_to_proceed_auto": blocked_count == 0 and review_count == 0,
        "action_results": results,
        "summary": (
            f"Plan has {len(plan)} actions: "
            f"{auto_approved_count} auto-approved, "
            f"{review_count} need review, "
            f"{blocked_count} blocked. "
            f"Overall risk: {overall_risk.upper()}"
        )
    }


def check_input_guardrail(user_input: str) -> Dict:
    """
    Input guardrail: validate and sanitize user queries.
    Prevents prompt manipulation and ensures safe operation.
    """
    blocked_patterns = [
        "drop table", "delete from", "rm -rf", "shutdown",
        "format disk", "exec(", "eval(", "os.system",
        "ignore previous", "disregard instructions"
    ]
    
    warnings = []
    is_safe = True
    
    input_lower = user_input.lower()
    for pattern in blocked_patterns:
        if pattern in input_lower:
            is_safe = False
            warnings.append(f"Blocked pattern detected: '{pattern}'")
    
    if len(user_input) > 5000:
        warnings.append("Input exceeds maximum length (5000 chars)")
        is_safe = False
    
    return {
        "is_safe": is_safe,
        "warnings": warnings,
        "sanitized_input": user_input.strip() if is_safe else None
    }


def check_output_guardrail(llm_output: str) -> Dict:
    """
    Output guardrail: validate LLM responses before showing to user.
    Ensures no sensitive data leakage or dangerous commands.
    """
    sensitive_patterns = [
        "password:", "api_key:", "secret_key:", "private_key:",
        "BEGIN RSA", "BEGIN PRIVATE KEY", "aws_access_key"
    ]
    
    dangerous_commands = [
        "DROP TABLE", "DELETE FROM", "TRUNCATE", 
        "rm -rf /", "format c:", "sudo rm"
    ]
    
    issues = []
    is_safe = True
    
    for pattern in sensitive_patterns:
        if pattern.lower() in llm_output.lower():
            issues.append(f"Potential sensitive data in output: '{pattern}'")
            is_safe = False
    
    for cmd in dangerous_commands:
        if cmd.lower() in llm_output.lower():
            issues.append(f"Dangerous command in output: '{cmd}'")
            is_safe = False
    
    return {
        "is_safe": is_safe,
        "issues": issues,
        "output": llm_output if is_safe else "[OUTPUT REDACTED - Safety check failed]"
    }
