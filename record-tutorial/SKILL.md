---
name: record-tutorial
description: Use Chrinux's local tools to record real browser walkthroughs, animate technical explanations, narrate English tutorials, or add synchronized captions to videos. Skip for ordinary browser testing and static screenshots.
---

# Record a tutorial

Start in a new working directory outside the project. Keep the script, recordings and reusable source there. Set these variables in the shell that runs the tools.

```bash
tools="$HOME/.local/share/linux-custom-commands/tutorial"
export PATH="$tools/node_modules/.bin:$tools/env/bin:$PATH"
export NODE_PATH="$tools/node_modules"
```

Check the tools needed for the request. If missing, use Chrinux → Install or update tools → Tutorial video tools. This can download several GB. Respect installation permissions. CUDA speeds up speech and timing when available. CPU works too. On Apple Silicon use the native macOS CPU environment. Mac graphics drivers are part of macOS. Leave graphics driver changes to a separate explicit request.

## Capture and animate

- Use Playwright with a fresh browser context, fictional data and a local demo. Keep credentials, private notifications and personal data off screen. Explain any simulated steps. Record only the requested workflow and verify that each click has the expected effect.
- For a quick recording, run `playwright-cli open`, then `playwright-cli video-start demo.webm --cursor --size=1920x1080`. Drive the app, then run `playwright-cli video-stop` and close your session. For repeatable takes, use a Node script with Playwright's `recordVideo`, log action times and close the context to finalize the recording.
- For motion graphics, use Motion Canvas Core for timelines and easing, Motion Canvas 2D for shapes and text, and OpenCV for camera moves on real footage. Bundle a browser scene with `esbuild scene.js --bundle --outfile=scene.bundle.js`. For JSX use the Motion Canvas 2D JSX runtime. Render with Chromium via Playwright. Advance the timeline once per output frame. At 25 fps a five-second animation needs 125 frames.
- Follow one real action through the explanation. For example, show “Download PDF”, the actual click, the corresponding speech waveform and the word highlighted at its timestamp.

## Narrate and export

1. Write one English scene per line in `script.txt`. Run `"$tools/env/bin/python" "$tools/tutorial.py" script.txt narration` with a new output directory. Kokoro produces numbered WAV files. WhisperX aligns the script with the audio in `narration/timings.json`.
2. Word times are relative to each clip. Add the clip's start time after editing. A word at 1.2 seconds in a scene starting at 5 seconds appears at 6.2 seconds. Use short phrases and keep text clear of the controls.
3. Use FFmpeg with libass for styled subtitles and export a separate SRT when useful. For a single-file post, join the animated explanation and recording into one H.264 MP4 with AAC audio and `-pix_fmt yuv420p -movflags +faststart`. Preserve the original.
4. Check the first frame, transitions, caption timing and final duration. Decode the whole video with `ffmpeg -v error -xerror -i final.mp4 -f null -`. Link the finished file. Publish only when asked.
