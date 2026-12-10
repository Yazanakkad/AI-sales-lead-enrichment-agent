"""Strip pinned data, credential IDs and instance metadata from an exported n8n workflow.

Usage:
    python scripts/sanitize_workflow.py "My workflow.json" workflow/sales-lead-enrichment.json

n8n exports never include secret values, but they can include pinned test data,
credential IDs/names, webhook IDs and your Google Sheet ID. Run this before committing.
"""
import json
import re
import sys

SHEET_ID_PATTERN = re.compile(r"/spreadsheets/d/([A-Za-z0-9_-]{20,})")
URL_KEY_PATTERN = re.compile(r"([?&](?:tavilyApiKey|api_key|apikey|key|token))=[^&\s\"]+", re.IGNORECASE)
SUSPICIOUS_KEYS =("apikey", "api_key", "token", "secret", "password", "bearer")


def scrub(value):
    """Recursively replace Google Sheet IDs/URLs with placeholders."""
    if isinstance(value, dict):
        out = {}
        for k, v in value.items():
            # documentId in "id" mode holds the raw sheet ID
            if k == "documentId" and isinstance(v, dict) and v.get("mode") == "id":
                v = {**v, "value": "YOUR_GOOGLE_SHEET_ID", "cachedResultUrl": "", "cachedResultName": "sales-lead"}
            out[k] = scrub(v)
        return out
    if isinstance(value, list):
        return [scrub(v) for v in value]
    if isinstance(value, str):
        value = SHEET_ID_PATTERN.sub("/spreadsheets/d/YOUR_GOOGLE_SHEET_ID", value)
        return URL_KEY_PATTERN.sub(r"\1=YOUR_API_KEY", value)
    return value


def warn_suspicious(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            p = f"{path}.{k}" if path else k
            if any(s in k.lower() for s in SUSPICIOUS_KEYS) and isinstance(v, str) and v and not v.startswith("={{"):
                print(f"  ⚠️  possible hard-coded secret at: {p}")
            warn_suspicious(v, p)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            warn_suspicious(v, f"{path}[{i}]")


def main(src, dst):
    with open(src, encoding="utf-8") as f:
        wf = json.load(f)

    for key in ("pinData", "meta", "id", "versionId", "shared", "triggerCount", "tags"):
        wf.pop(key, None)

    for node in wf.get("nodes", []):
        node.pop("webhookId", None)
        for cred in (node.get("credentials") or {}).values():
            cred["id"] = ""
            cred["name"] = cred.get("name", "").split(" ")[0] + " account"

    wf = scrub(wf)

    print("Checking for hard-coded secrets...")
    warn_suspicious(wf)

    with open(dst, "w", encoding="utf-8") as f:
        json.dump(wf, f, indent=2, ensure_ascii=False)
    print(f"Sanitised workflow written to {dst}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
