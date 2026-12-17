---
name: video-voice
description: Dub a supplied video with English narration, compare named Kokoro voices, or generate audio cue files.
---

# Video narration

Use the attachment or verified repo revision the user supplied. Read its narration script, SRT and timing metadata when available. Preserve visuals, their timing and any burned-in subtitles. Use the English narration supplied by the user, or English cues from the package. If there is no script, propose an English cue table based on the video and request input only if its meaning or timing cannot be inferred. An existing narration track can be transcribed locally with the available transcription tools when requested.

## Browser execution when chat has no media tools

If the chat has no media runtime, use the browser tool distributed with this project. Follow the browser setup in the project README to run it locally. If the user already has a running instance, give them the script ready to paste and the source links when available. The browser accepts plain scripts and timed SRT. Use SRT to match an existing subtitle timeline. The first use downloads Kokoro; narration synthesis and muxing run on-device.

## Defaults

- Kokoro Bella, `af_bella`, American English, speed 0.95. Preserve any burned-in subtitles. Follow the requested delivery and use a clean narration track by default.
- A different voice can be set globally or per cue, including a separate opener. For timing use English SRT or JSON cues. Use the narration window as written. Shorten the text or ask for a wider timing window if a cue needs a conspicuous speed increase. Export the MP4 by copying its video stream, and verify the output decodes and its video stream matches the source.
- Keep display spelling in captions. Set spoken forms separately in JSON through `pronunciations`. `re:Invent` is continuous `ɹˌiːɪnvˈɛnt`, and EKS is continuous `iːkeɪɛs`. IAM may be “I am” (`aɪæm`) or the three letters (`aɪeɪɛm`). Follow the current brief. Read “2 a.m.” as `tuː eɪɛm` when requested. For series, verify the effect in context with the chosen voice. Report if actual listening was unavailable.
- Deliver a playable MP4 by default. Deliver separate WAVs when requested. Only prepend an intro when requested. Save to Git only when requested.

## Playback from the conversation

After rendering, give the user a **Watch with sound** link in chat. Use the host's native media preview if available. In Codex Cloud, use the configured private HTTP preview according to the Cloud Environment runtime guidance. Serve a small HTML page with a `<video controls playsinline preload="metadata">` player and the MP4. Verify both the page and the MP4 respond and the video includes an audio track before sharing the authenticated preview URL. The user can play it from the preview without downloading the MP4. A GitHub link is only for separately requested repository delivery. For voice comparisons, offer a similar page with playable audio controls.

When the conversation uses the browser dubbing tool, its on-page player displays the finished result as soon as processing succeeds. This is a supported playback route for chats without media tools. State where playback opens. Do not claim an inline chat player is available when only a click-to-open preview exists.

## Voice comparison

Run `list` to discover all voices in the installed Kokoro bank, or `list --english` for English. Run `samples --voices all-english` to render the complete English catalog, or specify comma-separated IDs. `all` covers the entire installed bank, with a consistent sample per language if no custom text is passed. Compare voices on the same line, speed and language where appropriate. Return the generated samples and catalog, preferably a playback page. The median voiced pitch estimate is in Hz and belongs to the clip. Describe depth, texture, roughness and breathiness only from available listening, labeling those impressions. Whispering is a delivery mode, not an inference from pitch. Nicole is marked headphone/whisper-style in the upstream catalog. Do not claim a verified whisper for any clip that was not heard. See [Kokoro voices](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md).

## Run

Run the included [voiceover.py](voiceover.py) using Python with `kokoro-onnx` and NumPy, and FFmpeg/ffprobe on PATH. Reuse installed dependencies and cached model files when available. Otherwise install `kokoro-onnx==0.6.1` or a compatible installed version, and use these official release assets in the task workspace:

- [Kokoro v1.0 ONNX model](https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx)
- [Kokoro v1.0 voice bank](https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin)

```sh
python voiceover.py --model kokoro.onnx --bank voices.bin list --english
python voiceover.py --model kokoro.onnx --bank voices.bin samples samples/ --voices all-english
python voiceover.py --model kokoro.onnx --bank voices.bin dub source.mp4 captions-en.srt dubbed.mp4
python voiceover.py --model kokoro.onnx --bank voices.bin dub source.mp4 cues.json dubbed.mp4 --wav-dir takes/
```

JSON contains a list of cues with `start`, `end`, `text`, and optional `voice`, `speed` and `pronunciations`. Use numeric seconds. `pronunciations` maps display text to Kokoro IPA. For an audio-only delivery, pass `--audio-only` plus `--wav-dir`; the command still uses the source video to validate timing. Source audio is replaced by default. Use `--keep-background` only for a clean background track that should remain audible below the voice.

## Optional ten-second preview

For an input video longer than 30 seconds, offer to dub the first 10 seconds so the user can check delivery, pronunciation, opening voice, and sync before producing the full video. If the user explicitly requests the full render, proceed directly. Otherwise, offer both choices and wait for the user's selection. For videos of 30 seconds or less, proceed normally unless a preview is requested.

In the browser tool, select the MP4 and script, then click **Preview first 10 seconds** when it appears. Play the sample in the page's video player. After reviewing it, select **Export narrated MP4** to render the full clip with the chosen settings.

With timed cues, run `dub ... --preview` to render only the first ten seconds. Cues crossing the boundary keep their original time window, and their audio is trimmed at ten seconds. For an untimed script, use the browser tool. Give the user a playable preview and reuse the same voice and pronunciation settings for the full render.
