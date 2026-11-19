#!/usr/bin/env python3
"""
Automated 9:16 YouTube Shorts Pipeline (Suspense/Horror & Eerie Facts)
100% Free Stack: Gemini API -> edge-tts -> faster-whisper -> Pollinations.ai -> FFmpeg -> YouTube Data API v3
"""

import argparse
import asyncio
import json
import os
import random
import subprocess
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

# Load environment variables from .env if python-dotenv is installed
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

import edge_tts
import requests
from faster_whisper import WhisperModel
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# --- Configuration ---
WORK_DIR = Path("build_tmp")
ASSETS_DIR = Path("assets")
HISTORY_FILE = Path("history.json")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
YOUTUBE_CLIENT_ID = os.getenv("YOUTUBE_CLIENT_ID", "")
YOUTUBE_CLIENT_SECRET = os.getenv("YOUTUBE_CLIENT_SECRET", "")
YOUTUBE_REFRESH_TOKEN = os.getenv("YOUTUBE_REFRESH_TOKEN", "")

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
POLLINATIONS_API_KEY = os.getenv("POLLINATIONS_API_KEY", "")
VIDEO_THEME = os.getenv("VIDEO_THEME", "auto").lower()  # auto | horror | facts
YOUTUBE_PRIVACY = os.getenv("YOUTUBE_PRIVACY", "private")  # private | unlisted | public
SKIP_UPLOAD = os.getenv("SKIP_UPLOAD", "false").lower() in ("true", "1", "yes")

WIDTH, HEIGHT, FPS = 1080, 1920, 30


def load_history() -> list[str]:
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
    return []


def save_history(topics: list[str]) -> None:
    HISTORY_FILE.write_text(json.dumps(topics[-200:], indent=2), encoding="utf-8")


def pick_theme(history_count: int, theme_override: str | None = None) -> str:
    selected = (theme_override or VIDEO_THEME).lower()
    if selected in ("horror", "facts"):
        return selected
    return "horror" if history_count % 2 == 0 else "facts"


def generate_script(theme: str, past_topics: list[str]) -> dict:
    if not GEMINI_API_KEY:
        raise ValueError(
            "Missing GEMINI_API_KEY. Please set GEMINI_API_KEY in your environment or .env file."
        )

    avoid_list = ", ".join(past_topics[-30:]) if past_topics else "None"
    style_note = (
        "chilling, eerie suspense micro-story or unexplained creepy phenomenon"
        if theme == "horror"
        else "mind-blowing, unsettling true historical, space, or deep-sea fact"
    )
    art_style = (
        "dark atmospheric graphic novel illustration, moody chiaroscuro lighting, deep shadows, cinematic horror, 9:16 vertical, no text"
        if theme == "horror"
        else "dramatic cinematic digital painting, mysterious moody lighting, high contrast, 9:16 vertical, no text"
    )

    prompt = f"""
Create a YouTube Shorts script about a {style_note}.
Do NOT repeat any of these previous topics: [{avoid_list}].

Requirements:
- Total narration must be 125 to 145 words (around 48-55 seconds spoken).
- First sentence MUST be an immediate 2-second hook that stops scrolling.
- End with a punchy closing line that loops naturally back to the hook.
- Split the narration into 6 to 7 sequential visual scenes.
- Every image_prompt MUST end with: "{art_style}"

Return ONLY valid JSON (no markdown fences) matching this exact schema:
{{
  "topic": "short unique topic name",
  "title": "catchy YouTube Shorts title under 70 chars #Shorts",
  "description": "2-sentence description with relevant hashtags including #Shorts",
  "tags": ["shorts", "{theme}", "facts", "mystery", "storytime"],
  "scenes": [
    {{
      "narration": "1-2 sentences for this scene",
      "image_prompt": "detailed visual scene description, {art_style}"
    }}
  ]
}}
""".strip()

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.9, "responseMimeType": "application/json"},
    }
    resp = requests.post(url, json=payload, timeout=60)
    resp.raise_for_status()
    raw_text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`").removeprefix("json").strip()
    return json.loads(raw_text)


async def synthesize_tts(text: str, out_mp3: Path, theme: str) -> None:
    voice = "en-US-AndrewNeural" if theme == "horror" else "en-US-ChristopherNeural"
    rate = "-8%" if theme == "horror" else "+0%"
    pitch = "-4Hz" if theme == "horror" else "-1Hz"
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
    await communicate.save(str(out_mp3))


def get_media_duration(path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


def generate_ass_subtitles(audio_path: Path, ass_path: Path) -> None:
    model = WhisperModel("tiny.en", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(audio_path), word_timestamps=True)

    words = []
    for seg in segments:
        if seg.words:
            for w in seg.words:
                txt = w.word.strip()
                if txt:
                    words.append((w.start, w.end, txt))

    def fmt_ts(sec: float) -> str:
        h = int(sec // 3600)
        m = int((sec % 3600) // 60)
        s = sec % 60
        return f"{h}:{m:02d}:{s:05.2f}"

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,74,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,60,60,380,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    chunk_size = 2
    for i in range(0, len(words), chunk_size):
        chunk = words[i : i + chunk_size]
        start = chunk[0][0]
        end = chunk[-1][1]
        if i + chunk_size < len(words):
            end = min(end + 0.08, words[i + chunk_size][0])
        text = " ".join(w[2].upper() for w in chunk)
        lines.append(f"Dialogue: 0,{fmt_ts(start)},{fmt_ts(end)},Default,,0,0,0,,{text}")

    ass_path.write_text("\n".join(lines), encoding="utf-8")


def download_scene_image(prompt: str, out_img: Path, seed: int) -> None:
    encoded = urllib.parse.quote(prompt, safe="")
    url = f"https://gen.pollinations.ai/image/{encoded}?width={WIDTH}&height={HEIGHT}&seed={seed}&nologo=true"
    headers = {"Authorization": f"Bearer {POLLINATIONS_API_KEY}"} if POLLINATIONS_API_KEY else {}

    for attempt in range(4):
        try:
            r = requests.get(url, headers=headers, timeout=90)
            if r.status_code == 200 and len(r.content) > 5000:
                out_img.write_bytes(r.content)
                return
        except requests.RequestException:
            pass
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Failed to download image after retries: {prompt[:60]}")


def render_scene_clip(img_path: Path, out_mp4: Path, duration: float, idx: int) -> None:
    frames = max(int(duration * FPS), FPS)
    # Alternate zoom-in and pan/zoom-out for dynamic motion
    if idx % 2 == 0:
        zp = f"zoompan=z='min(zoom+0.0012,1.18)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS}"
    else:
        zp = f"zoompan=z='1.15':x='(iw-iw/zoom)*on/{frames}':y='ih/2-(ih/zoom/2)':d={frames}:s={WIDTH}x{HEIGHT}:fps={FPS}"

    vf = f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{zp},vignette=PI/4,format=yuv420p"
    cmd = [
        "ffmpeg", "-y", "-loop", "1", "-i", str(img_path),
        "-vf", vf, "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-r", str(FPS),
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)


def assemble_final_video(
    scene_clips: list[Path],
    voice_mp3: Path,
    ass_path: Path,
    final_mp4: Path,
    theme: str,
) -> None:
    concat_file = WORK_DIR / "concat.txt"
    concat_file.write_text(
        "\n".join(f"file '{p.resolve()}'" for p in scene_clips),
        encoding="utf-8",
    )
    raw_video = WORK_DIR / "raw_video.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(raw_video)],
        check=True,
    )

    ambient_file = ASSETS_DIR / f"ambient_{theme}.mp3"
    ass_escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")
    vf = f"ass={ass_escaped}"

    if ambient_file.exists():
        cmd = [
            "ffmpeg", "-y",
            "-i", str(raw_video),
            "-i", str(voice_mp3),
            "-stream_loop", "-1", "-i", str(ambient_file),
            "-filter_complex", "[2:a]volume=0.14[bg];[1:a][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-vf", vf,
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-c:a", "aac", "-b:a", "192k", "-shortest",
            str(final_mp4),
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-i", str(raw_video),
            "-i", str(voice_mp3),
            "-map", "0:v", "-map", "1:a",
            "-vf", vf,
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-c:a", "aac", "-b:a", "192k", "-shortest",
            str(final_mp4),
        ]
    subprocess.run(cmd, check=True)


def upload_to_youtube(video_path: Path, title: str, description: str, tags: list[str]) -> str:
    missing_creds = []
    if not YOUTUBE_CLIENT_ID:
        missing_creds.append("YOUTUBE_CLIENT_ID")
    if not YOUTUBE_CLIENT_SECRET:
        missing_creds.append("YOUTUBE_CLIENT_SECRET")
    if not YOUTUBE_REFRESH_TOKEN:
        missing_creds.append("YOUTUBE_REFRESH_TOKEN")
    if missing_creds:
        raise ValueError(
            f"Missing YouTube OAuth credentials: {', '.join(missing_creds)}. "
            "Set them in your .env file or GitHub Secrets."
        )

    creds = Credentials(
        token=None,
        refresh_token=YOUTUBE_REFRESH_TOKEN,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=YOUTUBE_CLIENT_ID,
        client_secret=YOUTUBE_CLIENT_SECRET,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    creds.refresh(Request())
    youtube = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags[:15],
            "categoryId": "24",  # Entertainment
        },
        "status": {
            "privacyStatus": YOUTUBE_PRIVACY,
            "selfDeclaredMadeForKids": False,
        },
    }
    media = MediaFileUpload(str(video_path), mimetype="video/mp4", chunksize=-1, resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        _, response = request.next_chunk()
    return response["id"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Automated 9:16 YouTube Shorts Pipeline (Suspense/Horror & Eerie Facts)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Generate and render build_tmp/final_short.mp4 locally without uploading to YouTube or updating history.json",
    )
    parser.add_argument(
        "--theme",
        choices=["auto", "horror", "facts"],
        default=None,
        help="Override video theme (default: from VIDEO_THEME env or auto-alternating)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    is_dry_run = args.dry_run or SKIP_UPLOAD

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    history = load_history()
    theme = pick_theme(len(history), args.theme)
    mode_str = " [DRY-RUN MODE]" if is_dry_run else ""
    print(f"[{datetime.now(timezone.utc).isoformat()}] Generating {theme} Short...{mode_str}")

    script = generate_script(theme, history)
    scenes = script["scenes"]
    print(f"Topic: {script['topic']} ({len(scenes)} scenes)")

    # Generate per-scene TTS so each visual matches its exact spoken duration, then concat audio
    scene_mp3s: list[Path] = []
    scene_durations: list[float] = []
    for idx, sc in enumerate(scenes):
        mp3 = WORK_DIR / f"voice_{idx}.mp3"
        asyncio.run(synthesize_tts(sc["narration"], mp3, theme))
        dur = get_media_duration(mp3)
        scene_mp3s.append(mp3)
        scene_durations.append(dur)

    audio_concat = WORK_DIR / "audio_concat.txt"
    audio_concat.write_text("\n".join(f"file '{p.resolve()}'" for p in scene_mp3s), encoding="utf-8")
    full_voice = WORK_DIR / "voice_full.mp3"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(audio_concat), "-c", "copy", str(full_voice)],
        check=True,
    )

    ass_path = WORK_DIR / "captions.ass"
    generate_ass_subtitles(full_voice, ass_path)

    scene_clips: list[Path] = []
    base_seed = random.randint(1000, 999999)
    for idx, sc in enumerate(scenes):
        img = WORK_DIR / f"scene_{idx}.jpg"
        clip = WORK_DIR / f"scene_{idx}.mp4"
        download_scene_image(sc["image_prompt"], img, base_seed + idx)
        render_scene_clip(img, clip, scene_durations[idx], idx)
        scene_clips.append(clip)

    final_mp4 = WORK_DIR / "final_short.mp4"
    assemble_final_video(scene_clips, full_voice, ass_path, final_mp4, theme)

    if is_dry_run:
        print(f"\n[DRY-RUN] Render completed successfully!")
        print(f"[DRY-RUN] Local video preview available at: {final_mp4.resolve()}")
        print(f"[DRY-RUN] Skipping YouTube upload and history.json update.")
        return

    video_id = upload_to_youtube(final_mp4, script["title"], script["description"], script["tags"])
    print(f"Uploaded successfully! YouTube Video ID: {video_id}")

    history.append(script["topic"])
    save_history(history)


if __name__ == "__main__":
    main()
