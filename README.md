# Premium Minimal Editor: a Claude skill for calm, expensive-looking reels

Give Claude the raw video of a person talking and get a finished vertical reel in **one style: Premium Minimal**. White paper, black chalkboard and blue scenes, few but big words, ink figures, and one thick line that leads the eye to the next word.

> **Hinglish mein:** Premium Minimal: shaant aur mehnga look. White paper, black chalkboard aur blue scenes, kam lekin bade words, aur ek line jo words tak le jaati hai. Business aur personal brand ke liye achha hai.

<table>
<tr>
<td width="25%"><img src="docs/images/claim.jpg" alt="A big italic word behind the head"><br><sub><b>Words behind the head</b></sub></td>
<td width="25%"><img src="docs/images/chalk.jpg" alt="Chalkboard with a line and three stops"><br><sub><b>Chalkboard</b></sub></td>
<td width="25%"><img src="docs/images/line.jpg" alt="The line leads to the next words"><br><sub><b>The guiding line</b></sub></td>
<td width="25%"><img src="docs/images/question.jpg" alt="A question as big as it feels"><br><sub><b>Big question</b></sub></td>
</tr>
<tr>
<td width="25%"><img src="docs/images/paper.jpg" alt="White paper with a blue word"><br><sub><b>White paper</b></sub></td>
<td width="25%"><img src="docs/images/big.jpg" alt="The word big, half a screen high"><br><sub><b>Few, big words</b></sub></td>
<td width="25%"><img src="docs/images/quiet.jpg" alt="A tiny line in an empty page"><br><sub><b>A quiet moment</b></sub></td>
<td width="25%"><img src="docs/images/ink.jpg" alt="An ink figure under two words"><br><sub><b>Ink figure</b></sub></td>
</tr>
</table>

<p align="center"><em>Frames from the example reel. <a href="../../releases/latest">Watch it here</a>. The speaker in these pictures is drawn by our own code. No real person is shown.</em></p>

Claude plans the edit with you. Your own computer cuts, draws and renders it. **No AI video credits, no subscription for an editing program, no watermark.**

## What type of reels

Business, coaching, consulting, finance, personal brands: one clear thought, told calmly. A person talks to the camera, and the most important sentences move to paper, chalkboard or blue scenes. It does not fit fast lists, comedy or loud product offers.

## What you need

| | |
|---|---|
| **Claude** | [Claude Code](https://code.claude.com/docs/en/setup) in the terminal, desktop app or an IDE, with a plan or account that includes it |
| **Computer** | Windows 10 or 11, 64-bit, 8 GB RAM, about 6 GB of free disk. An NVIDIA card with 4 GB makes it much faster, but is not required. macOS and Linux do not work yet |
| **Programs** | [Python](https://www.python.org/downloads/) 3.11 to 3.13, [Node.js](https://nodejs.org) 18 or newer, [FFmpeg](https://ffmpeg.org/download.html) (full build) |
| **Your video** | A raw clip of a person talking, with clear sound. 1080p or better |

## Install

In Claude Code:

```
/plugin marketplace add vanshsharma69/premium-minimal-editor
/plugin install premium-minimal-editor@premium-minimal-editor
```

Then start a new session and write: **`Set up the Premium Minimal Editor on this computer`**

Claude checks your programs, tells you what will be downloaded and asks before it installs anything. Step-by-step help: [docs/installation.md](docs/installation.md).

## Use

Write something like:

- `Edit this raw video in Premium Minimal style: C:\videos\my-clip.mp4`
- `Edit this video in Premium Minimal style`
- `Is video ko Premium Minimal style mein edit karo`
- `Take version 2, but with the captions of version 4`
- `At 0:12 show the chalkboard instead`

Claude works in this order and stops for your OK:

1. **Look at the clip**: speech, face, light, sound, pauses, repeated takes.
2. **Five directions**: five clearly different versions of the Premium Minimal style, with hook, captions, colour and sound. **You choose one or mix them.**
3. **Scene plan**: a page that shows for every sentence what will be seen. **You approve it.**
4. **Edit**: cuts, camera, words, graphics, colour, voice, sound effects, music.
5. **Check**: Claude looks at the finished reel, fixes faults and gives you the file.
6. **Changes**: say what you want different. Your taste is saved for the next video.

## Will I get the same result?

| Part | Same on every computer? |
|---|---|
| The skill: rules, styles, scenes, order of work | **Yes.** You get exactly the files that made the example reel |
| The editing engine: captions, camera, graphics, colour, sound, music | **Yes.** It is code with fixed package versions. `validation/same_result.py` renders frames of the example on your computer and compares them with ours |
| The same project on another computer | **Yes**, the same edit. Another graphics card can shift single pixels by a shade, which nobody sees |
| A new video | Same style and quality, but its own edit. Claude chooses cuts, words and scenes for your clip together with you |

## Does Claude learn this style when I install the skill?

Yes. You do not need to give Claude the YouTube link. Everything that was learned from the tutorial is written in the skill's files: the look, the scenes, the timing, the rules and the starting values. Claude reads these files when you ask for an edit.

## Cost

| Part | Cost |
|---|---|
| This skill | Free, MIT licence |
| Claude | Your normal plan usage |
| Sound effects | Free: the SFX Kit by Wyzowl (CC0), or sounds made by the engine |
| Music | Free: composed by code, or your own licensed file |
| Rendering | Free, on your computer |

## Documentation

- [Installation](docs/installation.md): every step, updating and removing
- [How it works](docs/how-it-works.md): the stages, the files and the design choices
- [Troubleshooting](docs/troubleshooting.md)
- [Contributing](CONTRIBUTING.md) and [changelog](CHANGELOG.md)

## Our other editor skills

Every skill is separate, with its own styles and its own studio folder. Installing one does not change another: each studio has its own projects, taste notes and working files.

- [pro-shoot-editor](https://github.com/vanshsharma69/pro-shoot-editor): nine styles, learned from 19 professional reels
- [creator-ui-editor](https://github.com/vanshsharma69/creator-ui-editor): only the Creator UI style

## Privacy

Your footage stays on your computer: speech recognition, cut-outs, colour and rendering all run locally. Claude sees single frames and the transcript, as in any Claude Code session. The skill itself collects nothing.

## Please use it fairly

Edit videos you are allowed to edit, and people who agreed to be in them. Use music and pictures only with a licence; the skill asks for it. Learn from other creators, but do not copy their footage, music or logos.

## Credits and licence

[MIT](LICENSE). Other material has its own licences: [THIRD_PARTY.md](THIRD_PARTY.md). The style was learned from the public tutorial ["How to Edit VIRAL Talking Head Videos Using ONLY Claude! (New Minimal Style)"](https://youtu.be/g9xoKm5DEeU) by Joseph | Video Editing. Watch it, it is worth your time. The code, pictures and texts here are our own; nothing of the tutorial's footage, templates or files is included.

This is an independent community project. It is not made or endorsed by the creator of the tutorial, Anthropic, Instagram, YouTube or Wyzowl.
