---
name: video-review
description: "Judge a video you made and fix it before the user sees it. Load after video-design prints CHECK PASSED, or when the user says a video looks boring, flat, cheap or confusing."
version: 1.0.0
author: Bikash Joshi
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [video, review, design, critique]
---

# Video review

`CHECK PASSED` means nothing is broken: the text fits, the contrast is fine and nothing is off screen.
It does not mean the video is good. An early version of these videos passed every check and still had
a screenshot nobody could read, a blank moment between scenes and an empty bottom third. Only looking
found that.

Do at most **three rounds**. In each round: look, write down what is wrong, fix the worst two things,
check again. Then stop and hand it over.

## 1. Look

Run `node video.mjs stills my-video` and open every picture in `my-video/stills/`. Look at each one
**before** you reread the storyboard. You know what it is supposed to say, and the viewer does not.

If you cannot see pictures, do only part 3 and the "words" rows of part 2. Then tell the user plainly:
"It passed the check, but nobody has looked at it yet."

## 2. Ask these questions

Answer each one with **yes or no and the reason**. "Looks good" is not an answer. For every scene,
name the one thing you would improve, even if you then decide to leave it.

| | question | if no |
|---|---|---|
| words | Can you say what the scene means in five words? | Rewrite the headline so that it says the point. |
| words | Does it tell the viewer something the scene before did not? | Cut it, or join the two. |
| words | Would it still make sense with the product's name removed? | Say what it does for the viewer. |
| look | Is there one thing you see first, and is it the right one? | Take words away from the others. |
| look | Can you read the smallest text at arm's length on a phone? | Fewer words, or a closer `area`. |
| look | Does the picture prove the headline? | Move `focus`, use another picture, or change the headline. |
| look | Is the picture sharp after the zoom? | Use a bigger screenshot or a larger `area`. |
| look | Does a word sit alone on the last line of a headline? | Change the wording by a word or two. |

Then ask about the whole video:

- Is the first still good enough to stop somebody scrolling? It is also the thumbnail.
- Do three scenes in a row have the same kind of layout? Change the type of the middle one.
- Is there one real thing in it: a screenshot, a command, a number? If not, add one.
- Does the last scene ask for exactly one action?

### What one answer looks like

> Scene 3, "Who does what". Can I say it in five words? No: the headline names a topic, and I had to
> read all three steps to get the point. The point is that you only deal with one Bot.
> **Fix:** "You only talk to the lead".

This was a real first draft. The check had passed it.

## 3. Check that it is true

Go through the storyboard line by line. For every claim, point at the place it came from: the user, a
page, a file. If you cannot point at it, delete it. Look hardest at numbers, at "first", "only" and
"best", and at anything in quotation marks. Then check the spelling of every name and command.

## 4. When the user says what they feel

People describe the feeling, not the cause. Change the cause:

| they say | usually means | do this |
|---|---|---|
| boring, flat | nothing real is shown, or every scene has the same layout | add an `image` or `terminal`, change a type |
| cheap, AI-looking | vague words | replace each vague line with a fact |
| confusing | two messages | go back to the one message and cut |
| too fast | too many words for the time | cut words first, then raise `seconds` |
| too slow | a scene with nothing new | cut that scene |
| I can't see it | the screenshot is too wide | give a smaller `area` |

Change one or two things and show it again. If you change everything, nobody can tell what helped.

## 5. Hand it over

Say what the video shows, how long it is, what you fixed and what you are still unsure about. If
something is weak because you were missing a screenshot or a number, ask for exactly that one thing.
