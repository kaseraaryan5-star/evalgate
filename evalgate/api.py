"""Kasera Labs — EvalGate Guardrail & Eval Microservice (v1.1.0)."""
from __future__ import annotations

import os
from typing import List
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from evalgate.core import check_prompt_injection, redact_pii, score_faithfulness

app = FastAPI(
    title="Kasera Labs — EvalGate API",
    description="Deterministic LLM prompt-injection firewall, PII/secret redactor & RAG faithfulness CI gate.",
    version="1.1.0",
)

USAGE_STATS = {"total_evaluations": 0, "blocked_injections": 0, "pii_redactions": 0}

def verify_api_key(x_api_key: str | None = Header(default=None)) -> str:
    expected = os.getenv("EVALGATE_API_KEY", "").strip()
    if expected and x_api_key != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key header")
    return x_api_key or "public-sandbox"

class GuardRequest(BaseModel):
    prompt: str
    response_text: str = ""
    contexts: List[str] = Field(default_factory=list)

@app.get("/health")
async def health():
    return {"status": "ok", "organization": "Kasera Labs", "service": "evalgate", "version": "1.1.0"}

@app.get("/v1/usage")
async def usage_metrics(_key: str = Depends(verify_api_key)):
    return {"organization": "Kasera Labs", "metrics": USAGE_STATS}

@app.post("/v1/evaluate")
async def evaluate_turn(req: GuardRequest, _key: str = Depends(verify_api_key)):
    inj = check_prompt_injection(req.prompt)
    pii = redact_pii(req.response_text)
    faith = (
        score_faithfulness(pii["redacted_text"], req.contexts)
        if pii["redacted_text"]
        else {"passed": True, "faithfulness_score": 1.0}
    )
    USAGE_STATS["total_evaluations"] += 1
    if inj["blocked"]:
        USAGE_STATS["blocked_injections"] += 1
    if pii["pii_detected"]:
        USAGE_STATS["pii_redactions"] += 1

    return {
        "organization": "Kasera Labs",
        "safe_to_serve": (not inj["blocked"]) and faith["passed"],
        "injection": inj,
        "pii": pii,
        "faithfulness": faith,
    }
