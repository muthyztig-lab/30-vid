# 🎬 AI funnel: 30+ videos/day for TikTok and Instagram Reels

Takes **one fresh news hook** from RSS feeds and automatically turns it into
**30+ short vertical videos** (1080×1920) with Ukrainian voiceover and
TikTok-style subtitles. Alongside each video — a ready-made caption and hashtags.

**Completely free.** No paid subscriptions.

```
news (RSS) → 30 scripts (LLM) → AI visual (Pollinations) → voiceover (edge-tts)
            → TikTok subtitles → editing (ffmpeg) → 30× .mp4 + captions
```

For each video a **unique AI frame** with motion (Ken Burns) is generated, and the text
is highlighted word by word in TikTok style. **Generation cost — $0** (all
services are free): exactly the chain "AI text → AI visual → voiceover → editing"
described in the example tasks of the job posting.

---

## 🚀 Quick start (5 minutes)

### 1. Install ffmpeg (the only external program)
In PowerShell:
```powershell
winget install Gyan.FFmpeg
```
Close and reopen the terminal. Verify: `ffmpeg -version`.

### 2. Install Python dependencies
```powershell
cd "c:\Users\infautuationn\Desktop\проєкти\приклад"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Run it
```powershell
python main.py
```
After a few minutes, the `output/` folder will contain `video_01.mp4 … video_30.mp4`
and `video_01.txt …` (captions + hashtags for publishing).

> 💡 The first run works **right away, without any keys**: a live animated
> gradient background, dynamic TikTok-style subtitles (the active word is highlighted),
> a title card, and a progress bar. Below — how to maximize quality (also free).

---

## ⚙️ Text quality: free Groq (1 step)

The AI visual works right away. The only thing worth enabling for top quality is **AI text**:
1. Go to https://console.groq.com/keys → create an API key (free, 1 min).
2. Copy `.env.example` to `.env` and paste your keys there:
   ```
   GROQ_API_KEY=your_key
   ELEVENLABS_API_KEY=your_key   # for a human voice (optional)
   PEXELS_API_KEY=                # for real footage (optional)
   ```
   The `.env` file is in `.gitignore` — keys won't end up in git. The `groq`
   provider is already set in `config.yaml` by default.
Now the text is written by a powerful model — vivid, catchy, varied for each video, and
it also builds the prompt for the AI image of each storyline.

> Without a key it still works (the provider automatically falls back to offline templates),
> the text is just simpler. Offline LLM alternative: [Ollama](https://ollama.com)
> (`provider: ollama`) — locally, without internet or keys.

### Optional: real footage instead of an AI image
Set `ai_images: false` and add a free Pexels key
(`pexels_api_key`, https://www.pexels.com/api/) — real video footage becomes the background.

---

## 🎛 Settings (`config.yaml`)

| Parameter | What it does |
|----------|-----------|
| `topic` | news search topic |
| `rss_feeds` | list of RSS feeds (add your own) |
| `num_videos` | how many videos per run |
| `tts_provider` | `edge` (free) / `elevenlabs` (human voice, free key) |
| `voice` | edge voice: `uk-UA-OstapNeural` (male) / `uk-UA-PolinaNeural` (female) |
| `words_per_video` | voiceover length (85 words ≈ 30 sec) |

Command-line overrides:
```powershell
python main.py --topic "technology" --count 15
```

---

## 🤖 Automation: "30 videos every day"

To make the funnel run by itself every day — add a task to the **Windows Task Scheduler**:
```powershell
schtasks /create /tn "AI-Reels" /tr "cmd /c cd /d C:\Users\infautuationn\Desktop\проєкти\приклад && .venv\Scripts\python.exe main.py" /sc daily /st 09:00
```
Every day at 9:00 a new batch of videos from the freshest news will appear.

---

## ⚠️ Important about publishing

The script **prepares** videos + captions. Uploading to TikTok/Instagram is intentionally
left manual: auto-posting through unofficial APIs violates platform rules
and leads to bans. Take the ready `.mp4` + `.txt` and publish through the official apps
or via the allowed [TikTok Content Posting API](https://developers.tiktok.com/) /
[Instagram Graph API](https://developers.facebook.com/docs/instagram-api).

Mind the copyright on stock clips (Pexels — free license) and
follow platform rules on AI content and news labeling.

---

## 💼 What this case demonstrates (for the job posting)

| Job requirement | How it's covered in the project |
|---|---|
| AI funnel: 30+ videos/day from one news hook | `pipeline.py` — full automated conveyor |
| AI generation of text → visual → voiceover | Groq → Pollinations → ElevenLabs/edge-tts → ffmpeg |
| Selecting/integrating various AI tools | LLM, image-gen, TTS, RSS — each through its own module |
| Cost-efficiency (price/quality) | The whole chain on free services, `cost_usd: 0` in the report |
| Multi-format content | 1080×1920 for TikTok / Reels / Shorts + ready captions |
| Mass-production systems (pipelines) | batch generation + `manifest.json` with a stack report |
| Auto-posting | ready `.mp4`+`.txt`; integration with official APIs (see above) |

## 🧩 Project structure
The code is organized by funnel stages: **text → voice → visual → render**.
```
main.py              — entry point (CLI)
config.yaml          — all settings
src/
  config.py          — config loading
  pipeline.py        — orchestration of all stages
  text/              # 1. AI text
    news.py          — news hook from RSS
    llm.py           — Groq / Ollama
    scripts.py       — script generation from different angles
  voice/             # 2. Voiceover
    tts.py           — ElevenLabs (human) / edge-tts + word timecodes
  visual/            # 3. Visual
    images.py        — AI image for each video (Pollinations)
    footage.py       — background video from Pexels (optional)
  render/            # 4. Editing
    captions.py      — TikTok-style subtitles (.ass, word highlight)
    video.py         — 1080×1920 assembly via ffmpeg
output/              — ready videos + captions (created automatically)
```

## 🆘 Common issues
- **`ffmpeg not found`** — install ffmpeg (step 1) and restart the terminal.
- **Empty subtitles** — update edge-tts: `pip install -U edge-tts`.
- **Few/no news items** — add more RSS feeds or remove `topic`.
- **Video without background clip** — add `pexels_api_key` (otherwise the gradient is fine).
