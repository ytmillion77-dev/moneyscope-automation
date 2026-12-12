
import os
import json
import time
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime, timezone

# ==========================================
# MONEY SCOPE USA - SAFE SCRIPT GENERATOR
# ONE MODEL ONLY - NO MODEL FALLBACK
# ==========================================

API_KEY = os.environ.get("NARAROUTER_API_KEY")

if not API_KEY:
    raise RuntimeError("NARAROUTER_API_KEY secret is missing.")

BASE_URL = "https://router.bynara.id/v1"
MODEL = "glm-5.3-flash-free"

today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

research_file = Path("research") / f"{today}.md"
output_dir = Path("scripts")
output_file = output_dir / f"{today}.md"

if not research_file.exists():
    raise FileNotFoundError(f"Research file not found: {research_file}")

research = research_file.read_text(encoding="utf-8").strip()

if not research:
    raise RuntimeError("Research file is empty.")

# ==========================================
# PREVIOUS CONTENT - AVOID REPETITION
# ==========================================

history_parts = []

if output_dir.exists():
    previous_files = sorted(
        output_dir.glob("*.md"),
        reverse=True
    )

    for file in previous_files[:14]:
        if file.name == output_file.name:
            continue

        try:
            content = file.read_text(encoding="utf-8").strip()
            if content:
                history_parts.append(
                    f"\n--- {file.name} ---\n{content[:1000]}"
                )
        except OSError:
            continue

history = "\n".join(history_parts)

# ==========================================
# EDITORIAL PROMPT
# ==========================================

system_prompt = """
You are the senior editorial team of MoneyScope USA,
a professional US personal finance YouTube channel.

Write natural, conversational American English.

AUDIENCE:
American adults interested in personal finance,
credit cards, banking, taxes, mortgages, retirement,
savings, inflation and the US economy.

STRICT FACT RULES:
1. Never invent statistics, quotes, dates or events.
2. Use supplied research as your factual foundation.
3. Never present uncertain claims as verified.
4. Mark claims requiring additional verification.
5. No personalized financial advice.
6. No guaranteed profits, returns or savings.
7. Explain financial terms simply.
8. Use original examples and storytelling.
9. Avoid filler and repetitive hooks.
10. Include an educational disclaimer.

CREATE TWO SHORTS:
- Each approximately 45-60 seconds.
- Around 100-150 spoken words.
- Strong curiosity-based opening.
- Different topics or meaningful angles.
- Include title, narration, description,
  hashtags and fact-check notes.

LONG VIDEO:
- Create one 5-7 minute video only when
  research supports a worthwhile topic.
- Include title, hook, introduction,
  sections, conclusion, description and disclaimer.
- Never pad weak research.
- Otherwise write:
  LONG VIDEO: NOT RECOMMENDED TODAY

ORIGINALITY:
- Avoid topics and hooks from previous scripts.
- Do not simply reword the same story.
- Prioritize useful, accurate explanations.

OUTPUT FORMAT:

# MONEY SCOPE USA - DATE

## SHORT 1
### Topic
### Title
### Hook
### Full Narration
### Description
### Hashtags
### Fact Check Notes

## SHORT 2
### Topic
### Title
### Hook
### Full Narration
### Description
### Hashtags
### Fact Check Notes

## LONG VIDEO
Complete package or NOT RECOMMENDED TODAY.

## FINAL EDITORIAL CHECK
List claims requiring verification and missing information.
"""

user_prompt = f"""
Create today's MoneyScope USA content.

DATE: {today}

CURRENT RESEARCH:
{research}

PREVIOUS CONTENT TO AVOID REPEATING:
{history if history else "No previous scripts available."}

Make both Shorts genuinely useful and distinct.
Only create a long video if evidence supports it.
Return the complete requested format.
"""

payload = {
    "model": MODEL,
    "messages": [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ],
    "temperature": 0.5
}

# ==========================================
# API CALL
# ==========================================

def generate_script():

    request = urllib.request.Request(
        BASE_URL + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + API_KEY,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "MoneyScopeUSA-Automation"
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=180) as response:
        result = json.loads(
            response.read().decode("utf-8")
        )

    if result.get("error"):
        raise RuntimeError(
            "API error: " + json.dumps(result["error"])[:1500]
        )

    choices = result.get("choices", [])

    if not choices:
        raise RuntimeError(
            "No choices returned: " + json.dumps(result)[:1500]
        )

    content = (
        choices[0]
        .get("message", {})
        .get("content", "")
    )

    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("Model returned empty content.")

    return content.strip()


# ==========================================
# SAFE RETRIES - GLM ONLY
# ==========================================

script = None

for attempt in range(1, 4):

    print(f"GLM attempt {attempt}/3")

    try:
        script = generate_script()
        break

    except urllib.error.HTTPError as error:

        details = error.read().decode(
            "utf-8", errors="replace"
        )

        print(f"HTTP {error.code}: {details[:1000]}")

        if error.code in (402, 403, 429):
            raise RuntimeError(
                "Quota, billing or permission error. Stopping."
            )

        if error.code not in (500, 502, 503, 504):
            raise RuntimeError(
                f"Non-retryable HTTP error: {error.code}"
            )

        if attempt < 3:
            wait = 20 * attempt
            print(f"Retrying after {wait} seconds.")
            time.sleep(wait)

    except urllib.error.URLError as error:

        print(f"Connection error: {error}")

        if attempt < 3:
            wait = 20 * attempt
            print(f"Retrying after {wait} seconds.")
            time.sleep(wait)

if not script:
    raise RuntimeError(
        "GLM failed after 3 attempts. No backup model was called."
    )

# ==========================================
# SAVE SCRIPT
# ==========================================

output_dir.mkdir(parents=True, exist_ok=True)

output_file.write_text(script, encoding="utf-8")

print("================================")
print("MONEY SCOPE USA SCRIPT SUCCESS")
print("Date:", today)
print("Model:", MODEL)
print("Saved:", output_file)
print("================================")
