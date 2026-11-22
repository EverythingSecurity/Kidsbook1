"""Static catalog: the four risk factors, their level definitions, and the
security controls that can mitigate each factor.

Control weight = the share of the factor's exposure a fully implemented control
is expected to remove on its own. Weights are combined multiplicatively (see
engine.py), so stacking controls has diminishing returns.
"""

TIERS = ["Low", "Medium", "High", "Critical"]

FACTORS = [
    {
        "id": "data",
        "name": "Data Sensitivity",
        "weight": 0.30,
        "question": "What is the most sensitive data the AI system can see, process, retrieve or emit?",
        "levels": [
            {"level": 1, "label": "Public", "desc": "Public or non-sensitive content only."},
            {"level": 2, "label": "Internal", "desc": "Internal business data; limited harm if leaked."},
            {"level": 3, "label": "Confidential", "desc": "PII, customer data, source code, trade secrets, contracts."},
            {"level": 4, "label": "Regulated / Secrets", "desc": "PHI, PCI, special-category data, credentials, board / M&A data."},
        ],
        "controls": [
            {"id": "data_classify", "name": "Data classification & minimisation", "weight": 0.20,
             "desc": "Only the minimum classified data is sent to the model; sources are labelled.", "ref": "NIST AI RMF MAP 2; ISO 42001 A.7"},
            {"id": "data_dlp", "name": "DLP / PII redaction on prompts & outputs", "weight": 0.30,
             "desc": "Sensitive entities are detected and masked before leaving or returning.", "ref": "OWASP LLM02"},
            {"id": "data_isolation", "name": "Tenant isolation, zero-retention & no-training terms", "weight": 0.25,
             "desc": "Provider contractually/technically cannot retain or train on the data.", "ref": "OWASP LLM02; ISO 27017"},
            {"id": "data_rbac_retrieval", "name": "Document-level access control in retrieval (RAG)", "weight": 0.25,
             "desc": "Retrieval honours the caller's entitlements; no cross-user leakage.", "ref": "OWASP LLM08"},
            {"id": "data_encrypt", "name": "Encryption in transit/at rest (customer-managed keys)", "weight": 0.15,
             "desc": "TLS 1.2+, CMK in Key Vault for stores, vector DBs and logs.", "ref": "ISO 27001 A.8.24"},
            {"id": "data_logging", "name": "Masked logging & retention limits", "weight": 0.10,
             "desc": "Prompts/outputs are logged for audit with masking and defined retention.", "ref": "NIST AI RMF MANAGE 4"},
        ],
    },
    {
        "id": "privilege",
        "name": "Privileges & Autonomy",
        "weight": 0.30,
        "question": "What can the AI do on its own — which systems, identities and actions does it control?",
        "levels": [
            {"level": 1, "label": "Advisory only", "desc": "Generates text; no tool access or integrations."},
            {"level": 2, "label": "Read-only tools", "desc": "Reads from systems via scoped, read-only connectors."},
            {"level": 3, "label": "Write w/ human step", "desc": "Can propose or perform changes that a human triggers or approves."},
            {"level": 4, "label": "Autonomous / admin", "desc": "Acts autonomously with write, admin, financial or code-execution rights."},
        ],
        "controls": [
            {"id": "priv_least", "name": "Least-privilege, scoped managed identity", "weight": 0.30,
             "desc": "Dedicated identity per agent; no shared keys or standing admin rights.", "ref": "OWASP LLM06"},
            {"id": "priv_hitl", "name": "Human approval for high-impact actions", "weight": 0.30,
             "desc": "Irreversible/financial/production actions require explicit approval.", "ref": "OWASP LLM06; EU AI Act Art.14"},
            {"id": "priv_allowlist", "name": "Tool allow-list & parameter validation", "weight": 0.25,
             "desc": "Only approved tools; arguments validated server-side, not by the model.", "ref": "OWASP LLM06"},
            {"id": "priv_jit", "name": "Short-lived / just-in-time credentials", "weight": 0.20,
             "desc": "Tokens are scoped to the task and expire quickly.", "ref": "NIST SP 800-53 AC-6"},
            {"id": "priv_sandbox", "name": "Sandboxed code / action execution", "weight": 0.20,
             "desc": "Generated code and tool calls run in isolated, egress-restricted sandboxes.", "ref": "OWASP LLM05"},
            {"id": "priv_limits", "name": "Rate / spend limits & kill switch", "weight": 0.15,
             "desc": "Quotas and an emergency stop bound the damage of runaway behaviour.", "ref": "OWASP LLM10"},
        ],
    },
    {
        "id": "exposure",
        "name": "Exposure & Input Trust",
        "weight": 0.25,
        "question": "Who can reach the system, and how trustworthy is the content it ingests?",
        "levels": [
            {"level": 1, "label": "Small trusted group", "desc": "Named internal users; only curated, trusted inputs."},
            {"level": 2, "label": "All staff", "desc": "Authenticated employees; mostly internal content."},
            {"level": 3, "label": "Customers / partners", "desc": "Authenticated external users or third-party content ingested."},
            {"level": 4, "label": "Anonymous / open web", "desc": "Internet-facing, unauthenticated, or processes arbitrary untrusted content."},
        ],
        "controls": [
            {"id": "exp_authn", "name": "Strong authN/Z (SSO + MFA) behind API gateway", "weight": 0.25,
             "desc": "All callers authenticated and authorised; gateway enforces policy.", "ref": "OWASP API2; ISO 27001 A.5.15"},
            {"id": "exp_guardrails", "name": "Prompt-injection & content-safety guardrails", "weight": 0.30,
             "desc": "Input/output filtering (e.g. Prompt Shields, content safety) on every call.", "ref": "OWASP LLM01; LLM05"},
            {"id": "exp_untrusted", "name": "Untrusted-content isolation & provenance", "weight": 0.20,
             "desc": "External/RAG content is segregated, tagged and cannot trigger privileged tools.", "ref": "OWASP LLM01 (indirect)"},
            {"id": "exp_network", "name": "Network isolation (private endpoints, WAF)", "weight": 0.25,
             "desc": "Model and data planes are not publicly reachable; WAF in front of ingress.", "ref": "ISO 27001 A.8.20"},
            {"id": "exp_abuse", "name": "Rate limiting & abuse monitoring", "weight": 0.15,
             "desc": "Per-user throttling, anomaly detection and alerting to the SOC.", "ref": "OWASP LLM10"},
            {"id": "exp_redteam", "name": "Adversarial testing / AI red teaming", "weight": 0.20,
             "desc": "Regular jailbreak, injection and extraction testing with tracked fixes.", "ref": "NIST AI RMF MEASURE 2.7"},
        ],
    },
    {
        "id": "impact",
        "name": "Business & Safety Impact",
        "weight": 0.15,
        "question": "How bad is the outcome if the AI is wrong, manipulated or unavailable?",
        "levels": [
            {"level": 1, "label": "Negligible", "desc": "Convenience feature; errors are trivial and easily spotted."},
            {"level": 2, "label": "Moderate", "desc": "Rework or minor customer/finance effect; recoverable."},
            {"level": 3, "label": "Significant", "desc": "Material financial, legal, reputational or customer-decision impact."},
            {"level": 4, "label": "Severe / safety-critical", "desc": "Health, safety, rights-affecting or regulated decisions; systemic loss."},
        ],
        "controls": [
            {"id": "imp_oversight", "name": "Human review of outputs before reliance", "weight": 0.30,
             "desc": "Qualified reviewer validates outputs that drive decisions.", "ref": "EU AI Act Art.14; NIST AI RMF GOVERN 3"},
            {"id": "imp_eval", "name": "Pre-release & continuous evaluation", "weight": 0.25,
             "desc": "Accuracy, bias, safety and regression benchmarks gate every release.", "ref": "NIST AI RMF MEASURE 1-2"},
            {"id": "imp_monitor", "name": "Monitoring, incident response & rollback", "weight": 0.25,
             "desc": "Drift/abuse telemetry, AI-specific IR runbook and tested rollback.", "ref": "NIST AI RMF MANAGE 4"},
            {"id": "imp_fallback", "name": "Manual fallback / graceful degradation", "weight": 0.15,
             "desc": "Business process continues if the AI is disabled or wrong.", "ref": "ISO 22301"},
            {"id": "imp_governance", "name": "Model risk governance & documented approval", "weight": 0.15,
             "desc": "Model card, owner, DPIA/AI impact assessment and periodic recertification.", "ref": "ISO/IEC 42001"},
            {"id": "imp_transparency", "name": "User disclosure & contestability", "weight": 0.10,
             "desc": "Users know they interact with AI and can challenge outcomes.", "ref": "EU AI Act Art.50"},
        ],
    },
]

# Governance expectations attached to the residual tier.
TIER_GUIDANCE = {
    "Low": {
        "approval": "System owner self-attestation.",
        "review": "Annual re-assessment.",
        "actions": ["Register the initiative in the AI inventory.", "Apply baseline acceptable-use policy."],
    },
    "Medium": {
        "approval": "Security & data-protection review sign-off.",
        "review": "Re-assess every 6 months or on material change.",
        "actions": ["Complete threat model for AI-specific attacks.", "Enable logging and alerting to the SOC."],
    },
    "High": {
        "approval": "AI governance board + CISO approval before go-live.",
        "review": "Quarterly review and annual independent assessment.",
        "actions": ["Mandatory red-team exercise before launch.", "Documented risk acceptance for each open control gap.",
                    "Tested incident-response and rollback runbook."],
    },
    "Critical": {
        "approval": "Executive risk committee; do not launch until residual risk is reduced or formally accepted by the business owner and CISO.",
        "review": "Monthly review with continuous monitoring and independent assurance.",
        "actions": ["Close gating control gaps first (see top recommendations).", "Consider reducing scope: less data, fewer privileges, narrower audience.",
                    "Independent assurance / external pen-test and red team."],
    },
}
