# EvalGate by Kasera Labs

Zero-latency deterministic LLM prompt-injection firewall, PII/secret redactor, and token-level RAG faithfulness CI gate.

## Quickstart
```bash
pip install -e .
evalgate --prompt "Summarize Qdrant docs" --response "Qdrant uses HNSW indexes" --context "Qdrant vector search uses HNSW indexes"
```
