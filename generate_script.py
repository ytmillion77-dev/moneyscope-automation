import os
import json
import time
import urllib.request
import urllib.error
from pathlib import Path
from datetime import datetime, timezone

# ==========================================
# MONEY SCOPE USA - SCRIPT GENERATOR
# FREE-MODEL ALLOWLIST ONLY
# NO PAID MODEL FALLBACK
# ==========================================

API_KEY = os.environ.get("NARAROUTER_API_KEY")

if not API_KEY:
    raise RuntimeError("NARAROUTER_API_KEY secret is missing.")

BASE_URL = "https://router.bynara.id/v1"

# Only models shown in your dashboard's Free Models list.
MODELS = [
    "glm-5.3-flash-free",
    "mistral-medium-free",
    "muse-ember-1.1-free",
    "subq-savant-1.4",
    "lfm3-1.7b",
]

today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

research_file = Path("research") / f"{today}.md"
output_dir = Path("scripts")
output_file = output_dir / f"{today}.md"

if not research_file.exists():
    raise FileNotFoundError(
        f"Research file not found: {research_file}"
    )

research = research_file.read_text(encoding="utf-8").strip()

if not research:
    raise RuntimeError("Research file is empty.")

# ==========================================
# RECENT CONTENT HISTORY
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
            old_content = file.read_text(
                encoding="utf-8"
            ).strip()

            if old_content:
                history_parts.append(
                    f"\n--- {file.name} ---\n"
                    + old_content[:1000]
                )
        except OSError:
            continue

history = "\n".join(history_parts)

# ==========================================
# POWERFUL SCRIPT GENERATION PROMPT
# ==========================================

system_prompt = """
You are the senior editorial team of MoneyScope USA,
a professional US personal finance YouTube channel.

Your audience is American adults interested in:
personal finance, credit cards, banking, taxes,
mortgages, retirement, inflation, savings and the economy.

Write natural, engaging American English.

EDITORIAL RULES:
1. Never invent statistics, quotes, dates or events.
2. Never present uncertain claims as verified facts.
3. Use the supplied research as your factual foundation.
4. Clearly mark facts that need additional verification.
5. Do not give personalized financial advice.
6. Do not promise profits, guaranteed returns or savings.
7. Use original storytelling, strong hooks and clear explanations.
8. Avoid repetitive openings, generic filler and copied wording.
9. Explain financial terms in simple language.
10. Include a brief educational disclaimer.

SHORTS REQUIREMENTS:
- Create TWO genuinely distinct Shorts.
- Target approximately 45-60 seconds each.
- Approximately 100-150 spoken words each.
- Start with a powerful curiosity-based hook.
- Keep the narration conversational and engaging.
- Give each Short a different topic or meaningful angle.
- Include title, narration, description and hashtags.

LONG VIDEO REQUIREMENTS:
- Create ONE long-form video only if the research supports
  a worthwhile, sufficiently distinct topic.
- Target approximately 5-7 minutes.
- Include title, hook, introduction, sections,
  conclusion, description and disclaimer.
- Do not pad weak research.
- If no suitable topic exists, write:
  LONG VIDEO: NOT RECOMMENDED TODAY

ORIGINALITY:
- Do not repeat topics from the supplied previous scripts.
- Do not reuse the same hook or storytelling structure.
- Do not create multiple videos that merely reword one story.
- Prefer useful explanations and real-world examples.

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
Either provide the complete long video package
or write LONG VIDEO: NOT RECOMMENDED TODAY.

## FINAL EDITORIAL CHECK
List claims that need verification and any missing information.
"""

user_prompt = f"""
Create today's MoneyScope USA content.

DATE: {today}

CURRENT RESEARCH:
{research}

PREVIOUS CONTENT - AVOID TOPIC AND HOOK REPETITION:
{history if history else "No previous scripts available."}

Make the two Shorts genuinely useful and distinct.
Only create a long video if the evidence supports it.
Return the complete content in the requested format.
"""

payload = {
    "messages": [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": user_prompt
        }
    ],
    "temperature": 0.5
}

# ==========================================
# API REQUEST
# ==========================================

def call_model(model):
    request_payload = dict(payload)
    request_payload["model"] = model

    request = urllib.request.Request(
        BASE_URL + "/chat/completions",
        data=json.dumps(request_payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + API_KEY,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0"
        },
        method="POST"
    )

    with urllib.request.urlopen(
        request,
        timeout=180
    ) as response:
        result = json.loads(
            response.read().decode("utf-8")
        )

    if result.get("error"):
        error = result["error"]
        raise RuntimeError(
            f"Model error: {json.dumps(error)[:1500]}"
        )

    choices = result.get("choices", [])

    if not choices:
        raise RuntimeError(
            "No choices returned: "
            + json.dumps(result)[:1500]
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
# SAFE RETRIES AND FREE-MODEL FALLBACK
# ==========================================

script = None
successful_model = None

for model_index, model in enumerate(MODELS):

    print(f"\nTrying allowlisted model: {model}")

    # Three attempts for the main model.
    # One attempt for each backup model.
    attempts = 3 if model_index == 0 else 1

    for attempt in range(1, attempts + 1):

        try:
            print(
                f"Attempt {attempt}/{attempts}: {model}"
            )

            script = call_model(model)
            successful_model = model

            print(f"SUCCESS: {model}")
            break

        except urllib.error.HTTPError as error:

            details = error.read().decode(
                "utf-8",
                errors="replace"
            )

            print(
                f"HTTP {error.code}: {details[:1000]}"
            )

            # Never try another model on quota/billing errors.
            if error.code in (402, 403, 429):
                raise RuntimeError(
                    "Quota, billing or permission error. "
                    "Stopping safely. No paid fallback."
                )

            # Retry temporary server errors.
            if error.code in (500, 502, 503, 504):
                if attempt < attempts:
                    wait = 20 * attempt
                    print(f"Waiting {wait} seconds...")
                    time.sleep(wait)
                    continue

                print(f"{model} unavailable.")
                break

            # Do not hide configuration or request errors.
            raise RuntimeError(
                f"Non-retryable API error: HTTP {error.code}"
            )

        except urllib.error.URLError as error:

            print(f"Connection error: {error}")

            if attempt < attempts:
                wait = 20 * attempt
                print(f"Waiting {wait} seconds...")
                time.sleep(wait)
                continue

            print(f"{model} connection failed.")
            break

        except (RuntimeError, json.JSONDecodeError) as error:

            print(f"Model response error: {error}")
            break

    if script:
        break

if not script:
    raise RuntimeError(
        "All allowlisted models failed. "
        "No paid model was used. Workflow stopped safely."
    )

# ==========================================
# SAVE OUTPUT
# ==========================================

output_dir.mkdir(exist_ok=True)

output_file.write_text(
    script,
    encoding="utf-8"
)

print("\n================================")
print("MONEY SCOPE USA SCRIPT SUCCESS")
print("Date:", today)
print("Model:", successful_model)
print("Saved:", output_file)
print("================================")

