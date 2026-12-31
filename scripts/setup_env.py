import os, shutil, subprocess
from pathlib import Path

p = Path(__file__).resolve().parents[1] / ".env"
if not p.exists():
    p.write_text((p.parent / ".env.example").read_text(encoding="utf-8-sig"), encoding="utf-8")
model = ""
exe = shutil.which("ollama")
if exe:
    try:
        out = subprocess.run([exe, "list"], capture_output=True, text=True, timeout=10).stdout.splitlines()[1:]
        names = [line.split()[0] for line in out if line.strip()]
        model = "qwen2.5:3b" if "qwen2.5:3b" in names else (names[0] if names else "")
    except (OSError, subprocess.SubprocessError):
        pass
updates = {
    "OLLAMA_MODEL": model,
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
