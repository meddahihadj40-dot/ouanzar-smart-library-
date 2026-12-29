import os
from pathlib import Path

p = Path(__file__).resolve().parents[1] / ".env"
if not p.exists():
    p.write_text((p.parent / ".env.example").read_text(encoding="utf-8-sig"), encoding="utf-8")
updates = {
    "OLLAMA_MODEL": "qwen2.5:3b",
    "GEMINI_API_KEY": os.environ.get("SLR1_SETUP_GEMINI_KEY", ""),
    "GEMINI_MODEL": "gemini-3.8-flash",
    "GEMINI_LIVE_MODEL": "gemini-3.8-live",
    "PRIVACY_LOCAL_ONLY": "false",
    "LOCAL_STT_URL": "",
    "DATABASE_URL": "",
}
lines, seen = [], set()
for line in p.read_text(encoding="utf-8-sig").splitlines():
    if "=" in line and not line.strip().startswith("#"):
        key = line.split("=", 1)[0].strip()
        if key in updates:
            lines.append(f"{key}={updates[key]}")
            seen.add(key)
            continue
    lines.append(line)
lines += [f"{k}={v}" for k, v in updates.items() if k not in seen]
p.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("Configuration enregistree dans .env")
