"""Check for several common credentials and accidentally committed local data."""
import re
from pathlib import Path

PATTERNS = [
    re.compile(rb"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"),
    re.compile(rb"\b(?:gh[pousr]_|github_pat_|sk-proj-|sk-live-|sk_live_|re_|tvly-)[A-Za-z0-9_-]{18,}"),
    re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(rb"\bAIza[0-9A-Za-z_-]{35}\b"),
    re.compile(rb"(?im)^\s*[A-Z0-9_]*(?:TOKEN|SECRET|API_KEY|PASSWORD)\s*=\s*['\"]?[a-z0-9_/-]{20,}"),
]
violations = []
for path in Path(".").rglob("*"):
    if not path.is_file() or any(part in {".git", "__pycache__", ".venv"} for part in path.parts):
        continue
    if (path.name.startswith(".env") and path.name != ".env.example") or ".sqlite" in path.name:
        violations.append(str(path))
    elif any(pattern.search(path.read_bytes()) for pattern in PATTERNS):
        violations.append(str(path))
if violations:
    raise SystemExit("Potential secret or local data in: " + ", ".join(violations))
print("Targeted credential and local data scan passed")
