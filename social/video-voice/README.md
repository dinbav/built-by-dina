# Video Voice

Add English narration to an MP4 using Kokoro. The public package defaults to **Bella** and can use a separate voice for the opening. Voice auditions use the same generic sentence for each voice.

For an MP4 longer than 30 seconds, preview the first 10 seconds to check the voice, pace and sync. Then export the full video with the same settings. The preview plays in the browser before you download anything.

## ChatGPT

[Download the plugin ZIP](https://github.com/dinbav/built-by-dina/raw/refs/heads/main/social/video-voice/chatgpt/video-voice.zip) and add it through the ChatGPT plugin ZIP uploader, if available. Attach an MP4 and provide an English script or timed SRT. For direct rendering with Python and FFmpeg, follow the [skill instructions](chatgpt/skills/video-voice/SKILL.md).

## Run in your browser

From this directory, with Node.js and Python installed:

```sh
cd browser
npm ci --ignore-scripts
npm run build
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [localhost:8000](http://localhost:8000). The first run needs internet access to fetch the voice model. Choose an MP4, paste your script or upload an SRT, then choose **Preview first 10 seconds** or **Export narrated MP4**. Use timed SRT to match burned-in subtitles. The page shows the result in a player with a separate download option.
