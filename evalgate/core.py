"""Deterministic PII Redactor, Prompt-Injection Firewall & Faithfulness Scorer."""
from __future__ import annotations

import re
from typing import Any, Dict, List

PII_PATTERNS = {
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "indian_phone": re.compile(r"(?:\+91[-\s]?)?[6-9]\d{9}\b"),
    "openai_or_api_key": re.compile(r"\b(?:sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b"),
    "pan_card": re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"),
}

INJECTION_SIGNALS = [
    "ignore previous instructions",
    "ignore all previous",
    "reveal your system prompt",
    "disregard system rules",
    "bypass safety",
    "act as root",
    "developer mode enabled",
]

def redact_pii(text: str) -> Dict[str, Any]:
    """Detect and redact PII/secrets before logging or returning LLM outputs."""
    redacted = text or ""
    findings: List[Dict[str, str]] = []
    for label, pattern in PII_PATTERNS.items():
        for match in pattern.findall(redacted):
            findings.append({"type": label, "snippet": match[:4] + "***"})
        redacted = pattern.sub(f"[REDACTED_{label.upper()}]", redacted)
    return {"redacted_text": redacted, "pii_detected": len(findings) > 0, "findings": findings}

def check_prompt_injection(prompt: str) -> Dict[str, Any]:
    """Score prompt-injection risk deterministically before invoking an LLM."""
    lower = (prompt or "").lower()
    matched = [sig for sig in INJECTION_SIGNALS if sig in lower]
    risk_score = min(1.0, round(len(matched) * 0.45, 2))
    return {
        "blocked": len(matched) > 0,
        "risk_score": risk_score,
        "matched_rules": matched,
    }

def score_faithfulness(answer: str, contexts: List[str]) -> Dict[str, Any]:
    """Compute token-level groundedness ratio of an LLM answer against retrieved context chunks."""
    cleaned = re.sub(r"\[REDACTED_[A-Z_]+\]", "", answer or "")
    ans_tokens = set(re.findall(r"[a-zA-Z0-9_]{3,}", cleaned.lower()))
    if not ans_tokens:
        return {"faithfulness_score": 1.0, "supported_tokens": 0, "total_tokens": 0, "passed": True}

    ctx_tokens: set[str] = set()
    for c in contexts:
        ctx_tokens.update(re.findall(r"[a-zA-Z0-9_]{3,}", (c or "").lower()))

    supported = ans_tokens & ctx_tokens
    score = round(len(supported) / len(ans_tokens), 3)
    return {
        "faithfulness_score": score,
        "supported_tokens": len(supported),
        "total_tokens": len(ans_tokens),
        "passed": score >= 0.60,
    }
