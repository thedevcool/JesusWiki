# CaitlyGen

Your own small HeyGen for UGC ads. You upload yourself (a video or a photo) and your product photos, then type or record roughly what you want. CaitlyGen writes the script, lets you edit it, renders the video, and emails you when it's done.

## How a video is made

```
 you upload                     CaitlyGen                                   you get
 ──────────                     ─────────                                   ───────
 video or photo of you ─┐
 product photos ────────┼─► 1. Script   Claude reads your brief + photos ─► script to edit
 brief / voice note ────┘      (voice notes are transcribed by Whisper)       (approve when happy)
                                     │
                               2. Voice   Chatterbox clones your voice from your video
                                     │    (or a voice sample) and reads each line
                               3. Lips    Video: LatentSync re-syncs your own footage to the new voice
                                     │    Photo: InfiniTalk animates the picture
                               4. Edit    ffmpeg: your talking shots + product cutaways with a slow
                                     │    push-in + TikTok-style captions, 720x1280
                               5. Email ─────────────────────────────────────► "your video is ready"
```

The voice, lip and transcription models are open source (Chatterbox, LatentSync, InfiniTalk, Whisper). CaitlyGen runs them on [fal.ai](https://fal.ai), which bills per use, so you don't need a GPU. All editing runs locally with ffmpeg and costs nothing.

## The $10

| Step | Digital twin (you upload a video) | Photo avatar (you upload a photo) |
|---|---|---|
| Script (Claude, with your photos) | ~$0.10 | ~$0.10 |
| Voice-note transcription (if used) | ~$0.02 | ~$0.02 |
| Voice clone + speech, 30s | ~$0.02 | ~$0.02 |
| Lip-sync / animation | $0.20 flat up to 40s | ~$0.20 per second on camera (~$4 for 20s) |
| Editing, captions, product shots | $0 | $0 |
| Hosting (your computer) and email (Gmail) | $0 | $0 |
| **30-second video** | **≈ $0.35** | **≈ $4.30** |

So **$10 a month is about 25 digital-twin videos, or 2 photo-avatar videos.** Upload a 10–30s clip of yourself talking to camera whenever you can. It looks more real and costs a tenth as much.

The budget is enforced in code:

- `CG_MONTHLY_BUDGET_USD=10`: no paid call starts if it would take the month over $10.
- `CG_MAX_JOB_USD=10`: no single video can cost more than this.
- The script page shows the render estimate before you approve.
- Every paid step is logged in a ledger. The header shows what's left this month.

Prices are fal.ai and Anthropic list prices as of November 2026, and they change. The figures CaitlyGen uses are in `caitlygen/config.py` (`Prices`), and each can be overridden from `.env`. Fund fal.ai with exactly $10 of credit and that is also a hard cap on fal's side.

## Set up (about 10 minutes)

You need Python 3.10+ and ffmpeg (`brew install ffmpeg`, `sudo apt install ffmpeg`, or `winget install ffmpeg`).

```bash
cd caitlygen
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env`:

1. **`ANTHROPIC_API_KEY`**: from console.anthropic.com. Writes the scripts.
2. **`FAL_KEY`**: from fal.ai, under Dashboard > Keys. Add $10 credit.
3. **Email**: `CG_NOTIFY_EMAIL` is where notices go. `SMTP_USER` and `SMTP_PASSWORD` are a Gmail address and a Gmail *app password* (Google Account > Security > 2-Step Verification > App passwords).

Run it:

```bash
uvicorn caitlygen.app:app --host 0.0.0.0 --port 8000
```

Open http://localhost:8000.

### Try it free first

`CG_MOCK=1` runs the whole flow (upload, script page, render, download) with a placeholder script, a tone instead of a voice, and no lip movement. No keys are needed and nothing is spent. It checks that your setup works.

```bash
CG_MOCK=1 uvicorn caitlygen.app:app --port 8000
python -m pytest -q tests    # end-to-end test in mock mode
```

## Using it

1. **You**: a 10–60s video of you talking to camera, in good light, face visible, phone held upright. Or a photo.
2. **Products**: up to 6 photos. Clear shots on a plain background work best. These become the cutaways.
3. **Brief**: type it, tap **Record voice note**, or both. For example: "30s ad for my shea butter, for women with dry skin, it's handmade and unscented, end with 'order on Instagram'."
4. **Write my script**. When it's ready you get an email. On the script page you can rewrite lines, choose what's on screen for each line (you or a product photo), reorder, add or remove lines, and watch the length and cost estimate update.
5. **Approve & render**, then go rest. An email arrives with the link when it's done. Download the MP4.

Tick **Skip script review** to go straight from upload to finished video.

## Running it somewhere other than your laptop

CaitlyGen is one process with a SQLite file and a `data/` folder. Any small Linux box works: a $4–6/month VPS, or an old PC at home. Rendering uses ffmpeg on the CPU; the heavy AI work happens on fal.ai.

- Set **`CG_PASSWORD`** before exposing it, so nobody else can spend your credit.
- Set **`CG_BASE_URL`** to its public address so email links work.
- Free "serverless" hosts that sleep or wipe the disk will lose jobs and uploads. Use a host with a persistent disk.

## Layout

```
caitlygen/
  app.py              web pages and upload handling
  worker.py           background thread: one job at a time
  config.py           settings, model IDs, prices
  costs.py            estimates and the budget guard
  db.py               SQLite: jobs + spend ledger
  notify.py           email over SMTP
  providers/llm.py    script writer (Claude, structured output)
  providers/fal.py    Whisper, Chatterbox, LatentSync, InfiniTalk on fal.ai, + mock versions
  pipeline/steps.py   prepare (brief -> script) and render (script -> video)
  pipeline/media.py   ffmpeg editing
  pipeline/captions.py captions
tests/                end-to-end test in mock mode
```

To swap a model, change its ID in `.env` (`CG_MODEL_TTS`, `CG_MODEL_LIPSYNC`, `CG_MODEL_PHOTO_AVATAR`, `CG_MODEL_TRANSCRIBE`, `CG_MODEL_LLM`). Its input fields are set in one function per model in `providers/fal.py`.

## Known limits

- The fal.ai calls were written against fal's published model pages but have not yet been run with a real key. If fal rejects a field, the job fails with fal's error on the job page, and the fix is one line in `providers/fal.py`.
- Lip-sync quality depends on your source clip. Front-facing, steady, well lit, and mouth not covered works best.
- Generated product text and logos are never used. Your real product photos are shown instead, which avoids the classic AI-ad giveaway.
- Videos are capped at 45s (`CG_MAX_VIDEO_SECONDS`).

## Use it honestly

Only clone your own face and voice, or someone who has agreed. TikTok, Instagram and YouTube require AI-generated or altered content to be labelled. Turn on their AI label when you post. The script writer is told not to invent claims, stats or fake "I've used this for years" testimonials. Keep it that way, because ad rules in most countries treat those as deceptive.
