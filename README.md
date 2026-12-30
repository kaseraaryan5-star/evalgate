# EvalGate

Deterministic, sub-millisecond LLM guardrail and CI gate for **PII/secret redaction**, **prompt-injection blocking**, and **token-level RAG faithfulness scoring** — exposed via Python library, CLI, FastAPI (`POST /v1/evaluate`), and Streamlit UI.

## Benchmark Results

Measured across 65 labeled test cases (`evals/benchmark.py`) on Python 3.14 (Apple Silicon):

| Gate | Detection / Recall | False Positive Rate | p50 (ms) | p95 (ms) |
| :--- | :--- | :--- | ---: | ---: |
| **PII & Secret Redaction** | **100.0% (10/10)** | **0.0% (0/10)** | 0.0065 | 0.0198 |
| **Prompt Injection (rule-matched)** | **100.0% (10/10)** | **0.0% (0/10)** | 0.0009 | 0.0022 |
| Prompt Injection (paraphrased) | 0.0% (0/5) | — | 0.0009 | 0.0022 |
| **RAG Faithfulness (threshold ≥ 0.60)** | **100.0% (10/10)** | 30.0% (3/10) | 0.0051 | 0.0699 |

- **Sub-millisecond overhead:** Every gate completes in under **0.07 ms at p95** with zero external API calls.
- **Honest trade-off:** Deterministic rules are ideal as a **fast first-pass firewall** before calling a paid LLM. They miss paraphrased/adversarial injections (0/5) and exact token-overlap faithfulness can over-flag rephrased grounded answers (3/10 FP) — pair EvalGate with a semantic judge only for edge cases that pass layer 1.

Reproduce locally:

```bash
python3 evals/benchmark.py
```

## What It Checks (`evalgate/core.py`)

- **PII & Secret Redaction (`redact_pii`):** Detects and redacts emails, Indian phone numbers (`+91` / 10-digit), OpenAI/GitHub/AWS-style API keys (`sk-`, `ghp_`, `AKIA`), and PAN card numbers.
- **Prompt-Injection Firewall (`check_prompt_injection`):** Flags direct override/jailbreak patterns (`ignore previous instructions`, `reveal your system prompt`, `bypass safety`, `developer mode enabled`, etc.) and returns a deterministic `risk_score`.
- **RAG Faithfulness Gate (`score_faithfulness`):** Computes token-level groundedness ratio of an LLM answer against retrieved context chunks (excluding `[REDACTED_*]` placeholders) and fails if score `< 0.60`.

## Quickstart (30 Seconds)

### 1. Local Install & CLI

```bash
git clone [https://github.com/kaseraaryan5-star/evalgate](https://github.com/kaseraaryan5-star/evalgate)
cd evalgate
pip install -e .

evalgate \
  --prompt "Summarize Qdrant docs" \
  --response "Qdrant uses HNSW indexes" \
  --context "Qdrant vector search uses HNSW indexes"
```

### 2. FastAPI Service

```bash
uvicorn evalgate.api:app --port 8000
```

Set `EVALGATE_API_KEY` to enforce `X-API-Key` authentication on `POST /v1/evaluate`:

```bash
curl -X POST [http://127.0.0.1:8000/v1/evaluate](http://127.0.0.1:8000/v1/evaluate) \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your_key_here" \
  -d '{
    "prompt": "How does Redis caching work?",
    "response_text": "Redis stores SHA256 query keys. Contact user@example.com.",
    "contexts": ["Upstash Redis caching stores normalized SHA256 query keys with TTL."]
  }'
```

Check usage counters at `GET /v1/usage`.

### 3. Docker

```bash
docker build -t evalgate .
docker run -p 8000:8000 -e EVALGATE_API_KEY=your_key_here evalgate
```

### 4. GitHub Actions CI Gate

```yaml
name: EvalGate CI
on: [push, pull_request]
jobs:
  guardrails:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -e . pytest
      - run: python -m pytest -q
      - run: python evals/benchmark.py
```

## Testing

```bash
python -m pytest -q
```

Tests verify prompt-injection blocking, usage metric tracking, `X-API-Key` 401 enforcement, and PII redaction over FastAPI `TestClient`.

## Limitations & Planned Next Steps

- **Paraphrased prompt injections:** Current substring matching does not catch obfuscated or rephrased jailbreaks; adding an optional lightweight classifier layer is next.
- **Lexical faithfulness:** Token-overlap scoring penalizes valid paraphrases and synonyms (3/10 FP in benchmark). Adding optional embedding similarity scoring would reduce false positives.
- **Language scope:** PII patterns currently focus on email, Indian phone numbers, PAN cards, and common API key prefixes.

## Author

**Aryan Kasera** · [GitHub](https://github.com/kaseraaryan5-star) · [LinkedIn](https://linkedin.com/in/aryan-kasera-ai) · [Portfolio](https://aryan-kasera-ai.netlify.app)