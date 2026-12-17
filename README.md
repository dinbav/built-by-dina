<div align="center">
  <img src="mentors/wow-factor-mentor/chatgpt/assets/icon.svg" width="52" alt="">
  <img src="mentors/reframe-and-rise/chatgpt/assets/icon.svg" width="52" alt="">
  <h1>Built by Dina</h1>
  <p>AI tools for the moments when you could use a second pair of eyes.</p>
  <p><a href="#choose-your-mentor">Choose a mentor</a> · <a href="#install-in-chatgpt">Install in ChatGPT</a> · <a href="mentors/README.he.md">הוראות בעברית</a></p>
</div>

I’m [Dina Bavli](https://github.com/dinbav), a data scientist and AI engineer. When I mentor people looking for work, I often hear the most interesting part of a project **after** they’ve finished their elevator pitch. Sometimes the hardest part of an interview is a question as short as “Why did you leave?”

I built these two mentors to give you a place to practice both conversations. You can start in Hebrew or English. The instructions, starter prompts and reference materials are in English. You can also ask for coaching in Hebrew and practice your answer in English.

## Social tools

[Video Voice](social/video-voice/) adds narration to an MP4 and lets you preview the first ten seconds before a full export.

## Choose your mentor

[Browse the career mentors and try sample prompts](mentors/)

| What’s on your mind? | Meet your mentor | ChatGPT download |
| --- | --- | --- |
| “I keep saying *we*. How do I explain what *I* did?” | [**Wow Factor Mentor**](mentors/wow-factor-mentor/) helps you turn a specific contribution into a pitch, a résumé bullet or a LinkedIn intro. | [Download Wow Factor ZIP](https://github.com/dinbav/built-by-dina/raw/refs/heads/main/mentors/wow-factor-mentor/chatgpt/dinas-wow-factor-mentor.zip) |
| “I know they’ll ask why I left. I’m dreading it.” | [**Reframe & Rise**](mentors/reframe-and-rise/) helps you decide what to share and practice a follow-up. Includes 46 interview prompts across eight topics. | [Download Reframe ZIP](https://github.com/dinbav/built-by-dina/raw/refs/heads/main/mentors/reframe-and-rise/chatgpt/dinas-reframe-and-rise.zip) |

## Install in ChatGPT

1. Download the ZIP for the mentor you want. **Keep it zipped.** GitHub’s green Code button downloads the entire repository, which ChatGPT cannot import as a single plugin.
2. Open [ChatGPT](https://chatgpt.com/) in a desktop browser. In **Plugins**, choose **Add ZIP file** and select the downloaded file.
3. Start a new chat, type `@` and select the mentor. Try one of the questions above.

If you don’t see the upload option, check [plugin availability and workspace permissions](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt). You can also open either mentor’s page above and follow the instructions for using its files in a regular chat.

> **Privacy tip** · Use placeholders for people and employers. Leave contact information, confidential documents and sensitive details out of your examples. Neither package connects to an external service. Your chat is still handled by ChatGPT.

## A practice round

**You** · “I helped with testing.”

**Wow Factor** · “What did you catch that the team might otherwise have missed?”

**You** · “Our recommendation model didn’t work for new users. I wrote the check that caught it before launch.”

**One possible résumé line** · “Built a pre-launch check that exposed a recommendation failure for first-time users.”

## Explore the source

Both mentors are at **v1.1.0**. Each installation is an independent copy. Return here for updated packages.

Each mentor has its own folder under [mentors](mentors/). Open its `chatgpt/` directory to inspect the manifest, icon, instructions, reference material and installable ZIP. Future platform versions can live beside `chatgpt/`.

Run `python3 verify.py` from the repository root to check that each ZIP matches its published source. See [practice checks](tests/README.md) for conversational examples.

[Share feedback](https://github.com/dinbav/built-by-dina/issues) using a fictional example. Issues are public. · [MIT License](LICENSE)
