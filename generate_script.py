import os
import json
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime, timezone

API_KEY = os.environ.get("NARAROUTER_API_KEY")

if not API_KEY:
    raise RuntimeError("NARAROUTER_API_KEY secret is missing.")

BASE_URL = "https://router.bynara.id/v1"
MODEL = "glm-5.3-flash-free"

today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
research_file = Path("research") / f"{today}.md"

if not research_file.exists():
    raise FileNotFoundError(
        f"Research file not found: {research_file}"
    )

research = research_file.read_text(encoding="utf-8")

if not research.strip():
    raise RuntimeError("Research file is empty.")

payload = {
    "model": MODEL,
    "messages": [
        {
            "role": "system",
            "content": (
                "You are a professional US personal finance "
                "YouTube scriptwriter. Write accurate, engaging "
                "English scripts. Never invent facts. "
                "Clearly mark claims that need verification."
            )
        },
        {
            "role": "user",
            "content": (
                "Choose one strong topic from this research. "
                "Write a complete YouTube script with a hook, "
                "introduction, main sections, conclusion and disclaimer. "
                "Also provide a title, description and keywords.\n\n"
                + research
            )
        }
    ],
    "temperature": 0.5
}

request = urllib.request.Request(
    BASE_URL + "/chat/completions",
    data=json.dumps(payload).encode("utf-8"),
    headers={
        "Authorization": "Bearer " + API_KEY,
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0"
    },
    method="POST"
)

try:
    with urllib.request.urlopen(request, timeout=120) as response:
        result = json.loads(response.read().decode("utf-8"))

except urllib.error.HTTPError as e:
    print("NaraRouter HTTP Error:", e.code)
    print(
        "Server response:",
        e.read().decode("utf-8", errors="replace")
    )
    raise

except urllib.error.URLError as e:
    raise RuntimeError(f"NaraRouter connection failed: {e}")

choices = result.get("choices", [])

if not choices:
    raise RuntimeError(
        "NaraRouter returned no choices: "
        + json.dumps(result)[:2000]
    )

script = choices[0].get("message", {}).get("content", "")

if not script or not script.strip():
    raise RuntimeError("NaraRouter returned an empty script.")

output_dir = Path("scripts")
output_dir.mkdir(exist_ok=True)

output_file = output_dir / f"{today}.md"
output_file.write_text(script, encoding="utf-8")

print(f"SUCCESS: Script saved to {output_file}")
