import json
import re
import shutil
import subprocess
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

from PIL import Image, ImageDraw, ImageFont

# ==========================================
# MONEY SCOPE USA - VIDEO GENERATOR
# Piper TTS + FFmpeg + Original Visuals
# ==========================================

TODAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")

SCRIPT_FILE = Path("scripts") / f"{TODAY}.md"
OUTPUT_DIR = Path("videos")
VOICE_DIR = Path("voice")
ASSET_DIR = Path("video_assets")

WIDTH = 1080
HEIGHT = 1920
FPS = 30

VOICE_NAME = "en_US-lessac-medium"

VOICE_URL = (
    "https://huggingface.co/rhasspy/piper-voices/"
    "resolve/main/en/en_US/lessac/medium/"
)

MODEL_FILE = VOICE_DIR / f"{VOICE_NAME}.onnx"
CONFIG_FILE = VOICE_DIR / f"{VOICE_NAME}.onnx.json"


def run(command, **kwargs):
    subprocess.run(command, check=True, **kwargs)


def check_tools():
    for tool in ("ffmpeg", "ffprobe", "piper"):
        if shutil.which(tool) is None:
            raise RuntimeError(f"Missing required tool: {tool}")


def download_file(url, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)

    if destination.exists() and destination.stat().st_size > 1000:
        return

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "MoneyScopeUSA"}
    )

    with urllib.request.urlopen(request, timeout=180) as response:
        data = response.read()

    if not data:
        raise RuntimeError(f"Empty download: {url}")

    destination.write_bytes(data)

    if destination.stat().st_size < 1000:
        raise RuntimeError(f"Downloaded file is too small: {destination}")


def get_font(size, bold=False):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",

        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"
        if bold else
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"
    ]

    for path in paths:
        if Path(path).exists():
            return ImageFont.truetype(path, size)

    return ImageFont.load_default()


def clean_text(value):
    value = re.sub(r"\[.*?\]", "", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def extract_section(content, heading):
    pattern = (
        rf"(?ims)^##\s+{re.escape(heading)}\s*$"
        rf"(.*?)(?=^##\s+|\Z)"
    )

    match = re.search(pattern, content)

    return match.group(1).strip() if match else ""


def extract_field(section, heading):
    pattern = (
        rf"(?ims)^###\s+{re.escape(heading)}\s*$"
        rf"(.*?)(?=^###\s+|\Z)"
    )

    match = re.search(pattern, section)

    return clean_text(match.group(1)) if match else ""


def split_sentences(text):
    sentences = re.split(r"(?<=[.!?])\s+", clean_text(text))
    return [s.strip() for s in sentences if s.strip()]


def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines = []
    current = ""

    for word in words:
        candidate = f"{current} {word}".strip()

        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines


def create_slide(text, index, total, destination):
    image = Image.new(
        "RGB",
        (WIDTH, HEIGHT),
        (12, 23, 43)
    )

    draw = ImageDraw.Draw(image)

    draw.rounded_rectangle(
        (45, 55, WIDTH - 45, HEIGHT - 55),
        radius=40,
        outline=(50, 125, 180),
        width=5
    )

    draw.text(
        (80, 110),
        "MONEYSCOPE USA",
        font=get_font(42, True),
        fill=(100, 195, 255)
    )

    draw.line(
        (80, 180, WIDTH - 80, 180),
        fill=(50, 110, 160),
        width=4
    )

    draw.text(
        (80, 240),
        f"INSIGHT {index:02d}/{total:02d}",
        font=get_font(30, True),
        fill=(255, 190, 80)
    )

    font = get_font(58, True)
    lines = wrap_text(draw, text, font, WIDTH - 180)

    line_height = 85
    total_height = len(lines) * line_height
    y = (HEIGHT - total_height) // 2

    for line in lines:
        draw.text(
            (WIDTH // 2, y),
            line,
            font=font,
            fill=(255, 255, 255),
            anchor="mm"
        )
        y += line_height

    draw.text(
        (WIDTH // 2, HEIGHT - 150),
        "SMARTER MONEY DECISIONS",
        font=get_font(28, True),
        fill=(110, 190, 235),
        anchor="mm"
    )

    image.save(destination)


def make_voice(narration, audio_file):
    download_file(
        VOICE_URL + f"{VOICE_NAME}.onnx",
        MODEL_FILE
    )

    download_file(
        VOICE_URL + f"{VOICE_NAME}.onnx.json",
        CONFIG_FILE
    )

    run(
        [
            "piper",
            "--model", str(MODEL_FILE),
            "--config", str(CONFIG_FILE),
            "--output_file", str(audio_file)
        ],
        input=narration,
        text=True
    )

    if not audio_file.exists() or audio_file.stat().st_size < 1000:
        raise RuntimeError("Voice generation failed or audio is empty.")


def audio_duration(audio_file):
    result = subprocess.check_output([
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json",
        str(audio_file)
    ])

    data = json.loads(result)
    return float(data["format"]["duration"])


def render_video(section, label):
    narration = extract_field(section, "Full Narration")

    if not narration:
        raise RuntimeError(
            f"{label}: Full Narration field is missing."
        )

    sentences = split_sentences(narration)

    if not sentences:
        raise RuntimeError(f"{label}: Narration is empty.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    VOICE_DIR.mkdir(parents=True, exist_ok=True)

    folder = ASSET_DIR / label
    folder.mkdir(parents=True, exist_ok=True)

    audio_file = OUTPUT_DIR / f"{TODAY}_{label}.wav"
    video_file = OUTPUT_DIR / f"{TODAY}_{label}.mp4"

    print(f"Generating voice: {label}")
    make_voice(narration, audio_file)

    duration = audio_duration(audio_file)

    if duration <= 0:
        raise RuntimeError("Invalid audio duration.")

    total_weight = sum(len(sentence) for sentence in sentences)

    concat_file = folder / "slides.txt"

    with concat_file.open("w", encoding="utf-8") as handle:
        for index, sentence in enumerate(sentences, start=1):
            image_file = folder / f"slide_{index:03d}.png"

            create_slide(
                sentence,
                index,
                len(sentences),
                image_file
            )

            slide_duration = (
                duration * len(sentence) / total_weight
            )

            safe_path = image_file.resolve().as_posix()

            handle.write(f"file '{safe_path}'\n")
            handle.write(f"duration {slide_duration:.4f}\n")

        last_image = (
            folder / f"slide_{len(sentences):03d}.png"
        ).resolve().as_posix()

        handle.write(f"file '{last_image}'\n")

    print(f"Rendering video: {label}")

    run([
        "ffmpeg",
        "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-i", str(audio_file),
        "-vf", f"fps={FPS},scale={WIDTH}:{HEIGHT},format=yuv420p",
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "23",
        "-c:a", "aac",
        "-b:a", "128k",
        "-shortest",
        "-movflags", "+faststart",
        str(video_file)
    ])

    if not video_file.exists() or video_file.stat().st_size < 10000:
        raise RuntimeError("Video output is missing or invalid.")

    print("VIDEO SUCCESS:", video_file)


def main():
    check_tools()

    if not SCRIPT_FILE.exists():
        raise FileNotFoundError(
            f"Today's script is missing: {SCRIPT_FILE}"
        )

    content = SCRIPT_FILE.read_text(encoding="utf-8")

    for number in (1, 2):
        section = extract_section(
            content,
            f"SHORT {number}"
        )

        if not section:
            raise RuntimeError(f"SHORT {number} section missing.")

        render_video(section, f"short_{number}")

    long_section = extract_section(content, "LONG VIDEO")

    if (
        long_section
        and "NOT RECOMMENDED TODAY" not in long_section.upper()
        and extract_field(long_section, "Full Narration")
    ):
        render_video(long_section, "long_video")
    else:
        print("Long video skipped: no suitable narration.")

    print("ALL VIDEO RENDERING TASKS COMPLETED.")


if __name__ == "__main__":
    main()
