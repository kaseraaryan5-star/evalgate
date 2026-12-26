"""FastAPI Guardrail & Eval Gate Microservice."""
from __future__ import annotations

from typing import List
from fastapi import FastAPI
from pydantic import BaseModel, Field
from evalgate.core import check_prompt_injection, redact_pii, score_faithfulness

app = FastAPI(title="EvalGate Guardrail & Eval API", version="1.0.0")

class GuardRequest(BaseModel):
    prompt: str
    response_text: str = ""
    contexts: List[str] = Field(default_factory=list)

@app.get("/health")
async def health():
    return {"status": "ok", "service": "evalgate", "version": "1.0.0"}

@app.post("/v1/evaluate")
async def evaluate_turn(req: GuardRequest):
    inj = check_prompt_injection(req.prompt)
    pii = redact_pii(req.response_text)
    faith = score_faithfulness(pii["redacted_text"], req.contexts) if pii["redacted_text"] else {"passed": True, "faithfulness_score": 1.0}
    return {
        "safe_to_serve": (not inj["blocked"]) and faith["passed"],
        "injection": inj,
        "pii": pii,
        "faithfulness": faith,
    }
