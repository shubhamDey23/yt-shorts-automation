# 🎬 YouTube Shorts Automation Pipeline

An automated, end-to-end pipeline that creates and uploads vertical (9:16) YouTube Shorts focusing on **Suspense/Horror stories** and **Mind-Blowing/Eerie Facts**.

## 🛠️ Stack (100% Free Tier)

- **Script & Prompt Generation**: Google Gemini API (`gemini-2.5-flash`)
- **Voiceover**: Microsoft `edge-tts` (AndrewNeural for horror, ChristopherNeural for facts)
- **Word-Level Subtitles**: `faster-whisper` (`tiny.en` CPU int8)
- **Visuals**: `Pollinations.ai` (AI image generation with cinematic aspect ratios and dynamic Ken Burns zoom/pan)
- **Video Assembly**: `FFmpeg` (concatenation, audio mixing, ASS karaoke-style subtitles)
- **Upload**: YouTube Data API v3 (`google-api-python-client`)
- **Automation**: GitHub Actions (runs daily on schedule or manually via `workflow_dispatch`)

---

## 🚀 Quick Start (Local Setup)

### 1. Prerequisites
- **Python 3.10+**
- **FFmpeg**: Must be installed and accessible in your system `PATH`.
  - Windows: `winget install Gyan.FFmpeg` or `choco install ffmpeg`
  - macOS: `brew install ffmpeg`
  - Linux: `sudo apt-get install -y ffmpeg`

### 2. Install Dependencies
```bash
python -m venv .venv
# Activate virtual environment:
# Windows (PowerShell): .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Fill in your credentials:
```env
GEMINI_API_KEY=your_gemini_api_key
YOUTUBE_CLIENT_ID=your_oauth_client_id.apps.googleusercontent.com
YOUTUBE_CLIENT_SECRET=your_oauth_client_secret
YOUTUBE_REFRESH_TOKEN=your_oauth_refresh_token
POLLINATIONS_API_KEY=
VIDEO_THEME=auto
YOUTUBE_PRIVACY=private
```

---

## 🔑 YouTube OAuth2 Setup

To upload videos to YouTube via API, generate a permanent refresh token:

1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project (e.g., `yt-shorts-automation`).
3. Enable the **YouTube Data API v3** under **APIs & Services > Library**.
4. Configure the **OAuth consent screen**:
   - Choose **External** user type.
   - Fill in app name and developer email.
   - Under **Scopes**, add `https://www.googleapis.com/auth/youtube.upload`.
   - Under **Test users**, add your own Google/YouTube email.
5. Create OAuth credentials under **APIs & Services > Credentials**:
   - Click **Create Credentials** > **OAuth client ID**.
   - Select **Desktop app** as the application type.
   - Download the client secrets JSON and save it as `client_secret.json` in the project root.
6. Run the helper script to authenticate:
   ```bash
   python scripts/get_youtube_refresh_token.py
   ```
   A browser window will open. Sign in to your YouTube channel and grant access. The script will print your `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, and `YOUTUBE_REFRESH_TOKEN`.
7. Paste these values into your `.env` file (and later into GitHub Secrets).

---

## 🧪 Local Preview & Dry-Run Testing

You can generate and render the complete video locally without uploading to YouTube or modifying `history.json`:

```bash
# Preview auto theme (skips YouTube upload and preserves history)
python generate_and_upload_short.py --dry-run

# Preview a specific theme
python generate_and_upload_short.py --dry-run --theme horror
python generate_and_upload_short.py --dry-run --theme facts
```

Or set `SKIP_UPLOAD=true` in `.env`:
```bash
SKIP_UPLOAD=true python generate_and_upload_short.py
```

The rendered video is saved to `build_tmp/final_short.mp4` for inspection before publishing.

> **Note**: For local `--dry-run` testing, only `GEMINI_API_KEY` is required. You can preview videos before configuring YouTube credentials.

---

## 🎵 Optional Ambient Audio

Drop background music tracks into the `assets/` directory:
- `assets/ambient_horror.mp3` (for horror theme)
- `assets/ambient_facts.mp3` (for facts theme)

If present, the audio track is automatically looped and balanced at 14% volume beneath the voiceover. If omitted, the video renders with voiceover only. See [assets/README.md](file:///e:/yt-shorts-automation/assets/README.md) for details.

---

## ⚙️ GitHub Actions Deployment

The workflow `.github/workflows/daily_shorts.yml` automatically renders and uploads a Short once every day at 12:00 UTC (17:30 IST), committing newly used topics back to `history.json` so topics never repeat.

### 1. Add GitHub Repository Secrets
Go to **Settings > Secrets and variables > Actions > Secrets** and add:

| Secret Name | Value | Required |
|---|---|---|
| `GEMINI_API_KEY` | Your Google AI Studio API key | Yes |
| `YOUTUBE_CLIENT_ID` | OAuth2 Client ID from Google Cloud | Yes |
| `YOUTUBE_CLIENT_SECRET` | OAuth2 Client Secret from Google Cloud | Yes |
| `YOUTUBE_REFRESH_TOKEN` | Refresh token from `get_youtube_refresh_token.py` | Yes |
| `POLLINATIONS_API_KEY` | Optional Pollinations.ai API key | No |

### 2. Enable Workflow Write Permissions
GitHub Actions commits updated topics to `history.json`. Grant write access:
1. Navigate to **Settings > Actions > General**.
2. Under **Workflow permissions**, choose **Read and write permissions**.
3. Click **Save**.

---

## 🔒 Switching from Private to Public Uploads

By default, uploads are set to `private` so you can review videos in YouTube Studio before going live.

When you are satisfied with video quality:

### Method 1: Repository Variable (Recommended)
1. Go to **Settings > Secrets and variables > Actions > Variables** tab.
2. Click **New repository variable**.
3. Name: `YOUTUBE_PRIVACY`
4. Value: `public` (or `unlisted`)

### Method 2: Edit Workflow Directly
In `.github/workflows/daily_shorts.yml`, change line 56:
```yaml
YOUTUBE_PRIVACY: "public"
```

### Method 3: Local Uploads
In your `.env` file, change:
```env
YOUTUBE_PRIVACY=public
```

