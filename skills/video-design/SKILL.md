---
name: video-design
description: "Make a short, well-designed video (promo, launch, explainer, social clip) as an MP4. You write the words in a storyboard; the script owns type, colour, layout, motion and the checks, so it works on any model."
version: 1.0.0
author: Bikash Joshi
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [video, motion, design, hyperframes, social]
---

# Video design

You write a **storyboard**: short text in a JSON file. The script turns it into a designed video.
Do not write HTML, CSS or animation yourself for a normal request. Sizes, colours, spacing and
motion are already decided, and they are the part models most often get wrong.

The script is `${HERMES_SKILL_DIR}/scripts/video.mjs`. If that path does not work, it is
`scripts/video.mjs` next to this file. It is written below as `video.mjs`.

It needs Node.js 22+, ffmpeg and Chrome. The first run downloads HyperFrames with `npx`, so it
needs the internet. If something is missing, run `npx --yes hyperframes@0.10.67 doctor` and give
the user the line it prints. Do not install system software without asking.

## Do these steps in order

If you also have these skills, load each one when you reach its step. They are how the good videos were
made: `video-story` before step 3, `video-review` at step 5, and `video-custom-scene` only when no
scene type fits.

1. **Get the facts.** What is the video about, who is it for, where will it be posted? Read the
   page, README or notes the user gave you. If you still do not know what the video is about, ask
   one question. Otherwise pick sensible defaults and say what you picked.
2. **Start:** `node video.mjs new my-video`
3. **Write the storyboard:** replace every line of the example in `my-video/storyboard.json`.
   Put pictures in `my-video/assets/`.
4. **Check:** `node video.mjs check my-video`
   If it prints a list, fix exactly those lines in `storyboard.json` and check again. Repeat until
   it prints `CHECK PASSED`. If the same problem is still there after 3 tries, use a different
   scene type for that scene.
5. **Look:** `node video.mjs stills my-video`, then open the pictures in `my-video/stills/`.
   If you cannot see images, skip this step and tell the user you have not seen the video.
6. **Render:** `node video.mjs render my-video` makes `my-video/video.mp4`. It refuses until the
   check has passed on this exact version.
7. **Report:** the file path, the length, and anything you were unsure about. Never say the video
   is done before you see `RENDERED`. Never post it anywhere yourself.

## The storyboard

| field | what to write |
|---|---|
| `title` | a name for the project (not shown in the video) |
| `format` | `portrait` for TikTok, Reels and Shorts · `square` for the X or LinkedIn feed · `landscape` for YouTube, a website or a talk |
| `theme` | `midnight` blue, tech · `glacier` green, calm · `ember` warm, energetic · `paper` light, for documents and business |
| `brand` | optional name shown on the last scene |
| `accent` | optional brand colour such as `"#22D3EE"`; refused if it would be hard to read |
| `music` | optional file such as `"assets/music.mp3"`; without it the video is silent |
| `scenes` | 3 to 9 scenes. The first is a `hook`, the last is an `end` |

| scene | use it for | fields (most characters) |
|---|---|---|
| `hook` | the first 3 seconds | `line` (60), optional `kicker` (28), optional `emphasis`: words copied from `line` |
| `steps` | things that happen in order | `headline` (48), `items`: 2 to 4 of `title` (26) and optional `note` (64) |
| `features` | things with no order | `headline` (48), `items`: 3 or 4 of `title` (26) and optional `note` (64); put the most important first |
| `compare` | before and after, old and new | `headline` (48), `before` and `after`: each has `label` (18) and `points`, 1 to 3 lines (38) |
| `stat` | one number that matters | `value` (9) such as `"485"` or `"3x"`, `label` (70), `source` (60) |
| `terminal` | a command or a prompt being typed | `command` (60), `output`: 1 to 5 lines (32), optional `headline` (48) |
| `image` | a real screenshot or photo | `src` such as `"assets/screen.png"`, `headline` (48), and where to look: `focus` or `area` (see below) |
| `quote` | words somebody really said | `text` (130), `by` (48) |
| `end` | the one next step | `line` (40), then `command` (44) or `url` (40), not both |

Any scene can take `seconds` (2 to 12). Leave it out: the script gives people enough time to read.

### Pictures

An image scene shows the whole picture first, then zooms in on the part that matters. **Always say
which part that is**, or people will not be able to read it. Use one of these, not both:

- `"focus"`: `top left`, `top`, `top right`, `left`, `center`, `right`, `bottom left`, `bottom` or
  `bottom right`. Use this if you cannot see the picture and the user told you where to look.
- `"area": [left, top, width, height]` in percent of the picture. `[0, 40, 50, 30]` starts at the
  left edge, 40% down, and is 50% wide and 30% high. Use this for one button, row or message.

Use a sharp picture, at least 1200 pixels wide. The zoom stops at twice the picture's own size,
because past that it turns blurry.

## What makes it good

- **One message.** Finish this sentence before you write: "After watching, they will know that …".
  Every scene must help say it. Cut the ones that do not.
- **Open with the result or the problem**, not with the name. "Your Bot forgets everything" beats
  "Introducing Acme 2.0".
- **Tell it in this order:** problem or result → how it works → proof → next step.
- **4 to 6 scenes, 15 to 35 seconds** is right for most requests.
- **Write like a person talks.** Short words, real nouns. No "revolutionary", "seamless",
  "unlock", "supercharge" or "game-changing".
- **Show the real thing.** A real screenshot or the real command is stronger than a claim.
- **Do not make things up.** Every number needs a real `source`. Every quote needs a real person.
  If you have neither, use a different scene.

## Looking at the stills

Go through these and fix what fails:

1. Can you read every word at the size of a phone?
2. Does the first picture make sense on its own? It is the thumbnail.
3. In screenshots, can you read the important part after the zoom? If not, use a smaller
   `area`, or a bigger screenshot.
4. Do two neighbouring scenes say the same thing? Cut one.

In a tall video, the moving shapes at the bottom are there on purpose. TikTok, Reels and Shorts draw
their buttons and captions there, so no words go in that part. Scenes also slide over each other on
purpose, so a still taken between two scenes shows a bit of both.

## When the user wants something the scenes cannot do

Load `video-custom-scene` if you have it. Without it: get the storyboard version passing first, then edit `my-video/index.html`: it is a normal
HyperFrames page. `check`, `stills` and `render` will use your edited page. Do not change
`storyboard.json` after that, because building again would replace your edits (the script stops you).
