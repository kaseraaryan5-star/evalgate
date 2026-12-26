"""Kasera Labs EvalGate CLI."""
import argparse
import json
from evalgate.core import check_prompt_injection, redact_pii, score_faithfulness

def main() -> None:
    parser = argparse.ArgumentParser(prog="evalgate", description="Kasera Labs EvalGate Guardrail CLI")
    parser.add_argument("--prompt", required=True, help="User prompt to screen for injection")
    parser.add_argument("--response", default="", help="Model response to redact & score")
    parser.add_argument("--context", action="append", default=[], help="Retrieved context chunk")
    args = parser.parse_args()

    out = {
        "brand": "Kasera Labs",
        "injection": check_prompt_injection(args.prompt),
        "pii": redact_pii(args.response),
        "faithfulness": score_faithfulness(args.response, args.context) if args.response else None,
    }
    print(json.dumps(out, indent=2))

if __name__ == "__main__":
    main()
