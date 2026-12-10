import os
import json
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime, timezone

API_KEY = os.environ["NARAROUTER_API_KEY"]
BASE_URL = "https://router.bynara.id/v1"
MODEL = "claude-fable-5.1"

today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
research_file = Path("research") / f"{today}.md"

if not research_file.exists():
    raise FileNotFoundError(f"Research file not found: {research_file}")

research = research_file.read_text(encoding="utf-8")

payload = {
    "model": MODEL,
    "messages": [
        {
            "role": "system",
            "content": (
                "You are a professional US personal finance YouTube scriptwriter. "
                "Write accurate, engaging English scripts. Never invent facts. "
                "Clearly mark claims that need verification."
            )
        },
        {
            "role": "user",
            "content": (
                "Choose one strong topic from this research and write a "
                "YouTube video script with a hook, introduction, main sections, "
                "conclusion and disclaimer. Also provide a title, description "
                "and keywords. Research leads:\n\n" + research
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
    "User-Agent": "MoneyScopeUSA/1.0"
},
    method="POST"
)

try:
    with urllib.request.urlopen(request, timeout=120) as response:
        result = json.loads(response.read().decode("utf-8"))

except urllib.error.HTTPError as e:
    print("NaraRouter HTTP Error:", e.code)
    print("Server response:", e.read().decode("utf-8", errors="replace"))
    raise

script = result["choices"][0]["message"]["content"]

output_dir = Path("scripts")
output_dir.mkdir(exist_ok=True)
output_file = output_dir / f"{today}.md"
output_file.write_text(script, encoding="utf-8")

print(f"Script saved: {output_file}")
