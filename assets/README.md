# Background Audio Assets

Place optional background audio loops here to enrich the generated YouTube Shorts. The pipeline automatically checks for theme-matching audio tracks and mixes them with the voiceover narration.

## File Names and Themes

| File Name | Used For | Recommended Vibe |
|---|---|---|
| `ambient_horror.mp3` | `horror` theme Shorts | Eerie drones, dark ambient, subtle heartbeat, creepy suspense |
| `ambient_facts.mp3` | `facts` theme Shorts | Sci-fi mystery drone, atmospheric synth pads, investigative ambient |

## How It Works

- **Auto-detection**: If `assets/ambient_<theme>.mp3` exists, FFmpeg will seamlessly loop it (`-stream_loop -1`) and mix it behind the voiceover narration at ~14% volume (`volume=0.14`).
- **Graceful fallback**: If the files are absent, the video will still render normally with clear voiceover audio and dynamic captions.
- **Licensing reminder**: Ensure any audio files placed here are royalty-free, public domain (CC0), or licensed for commercial YouTube monetization.

