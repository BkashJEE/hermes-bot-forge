---
name: video-story
description: "Plan a short video before making it: find the one message, pick the scenes, write the few words on screen and choose where screenshots zoom in. Load before writing a video-design storyboard."
version: 1.0.0
author: Bikash Joshi
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [video, writing, storyboard, script]
---

# Video story

The `video-design` skill decides how a video looks. This skill decides what it says. A pretty video
that says nothing is still a bad video, and this is the part no script can do for you.

Work through the six steps **in writing**. Each step produces a line or a short list. Do not write
`storyboard.json` before step 6.

## 1. Collect facts

Read what the user gave you: page, README, notes, screenshots. Write 5 to 10 facts, each with where
you found it. Only these facts may appear in the video.

- A fact is something you can point at: a command, a number, a sentence on their page.
- "Fast", "easy" and "powerful" are not facts. Look for the thing that made somebody say so.
- Missing something important, such as the link to put at the end? Ask once, for everything at once.

## 2. Write the one message

Finish this sentence: **"After watching, they will know that ___."**

Test it. If it has an "and" in it, it is two messages: pick one. If it would also be true for a
competitor, it is too vague: use a more particular fact.

| too vague | better |
|---|---|
| Bot Forge is a powerful tool | one sentence gets you a working Bot |
| Our app saves you time | you can send an invoice without opening a laptop |

## 3. Choose the order

Use this order unless the user asked for another:

1. **Problem or result** (`hook`). What hurts now, or what you get. Never the product's name alone.
2. **How it works** (`terminal`, `steps` or `image`). The real thing being used.
3. **Proof** (`image`, `stat`, `quote` or `compare`). Why they should believe it.
4. **Next step** (`end`). One action.

Four or five scenes are enough for most videos. For every scene, write what the viewer knows after it
that they did not know before. If the answer is "nothing new", cut the scene.

## 4. Pick the scene type by its content

| what you have | use | not |
|---|---|---|
| things that must happen in order | `steps` | `features` |
| things where the order does not matter | `features` | `steps` |
| the user already lives with the problem | `compare` | `features` |
| one number that surprises people, with a source | `stat` | a number inside a `note` |
| something people type | `terminal` | `image` of a terminal |
| something people see on a screen | `image` | a description of it |

Do not use a scene type because it looks nice. If the content does not fit it, the video feels fake.

## 5. Write the words

Write each line three times and keep the shortest one that is still true. Then check it:

- **Read it aloud.** Would you say this to a friend? If not, rewrite it.
- **Headlines say the point**, not the topic. "You stay in charge", not "Permissions".
- **Verbs first in steps.** "Pick a lead", not "Lead selection".
- **One idea per line.** A comma is often a sign that there are two.
- **Items match.** If the first item starts with "It", all of them do.
- **Do not repeat the headline in the notes.** A note adds a detail, or it is left out.
- **`emphasis` goes on the surprising words**, not on the product's name.
- Leave out "revolutionary", "seamless", "effortless", "unlock", "supercharge", "game-changing",
  "elevate", "in today's world" and exclamation marks.

The character limits are a ceiling, not a target. Half of the limit usually looks better.

### Where a screenshot zooms in

Ask: "Which part proves the headline above it?" That part is the `focus` or the `area`. If nothing in
the picture proves the headline, change the headline or take another screenshot. If you cannot see
pictures, ask the user which corner to show.

## 6. Say it with no pictures

Read only the headlines, from first to last, as one paragraph. A stranger should understand the video
from that alone. If they would not, fix the headlines, not the notes. Then write `storyboard.json`.

## A worked example

**Request:** "make a short portrait video about teams in Bot Forge"

**Facts** (all from the README): you type `set me up a content team` · it builds a lead and up to 6
specialists · each new Bot gets its own role · each specialist reports to the lead · the lead learns the roster and delegates ·
install with `hermes plugins install bot-forge`

**One message:** After watching, they will know that one sentence gets them a whole team of Bots.

**Hook, three tries:**

1. "Introducing teams in Bot Forge" — a name and a topic. Nobody stops scrolling for it.
2. "Build powerful AI teams in seconds" — could be any product, and nobody measured the seconds.
3. "Hire a whole team with one sentence." — a clear result, and true. **Kept.**

**Cut:** a `features` scene about models and sandboxes. True, but it does not help the one message.

**Headlines read as a paragraph:** Hire a whole team with one sentence. Just say what you need. You
only talk to the lead. Set up your first team.

```json
{
  "title": "Teams in Bot Forge",
  "format": "portrait",
  "theme": "midnight",
  "brand": "Bot Forge",
  "scenes": [
    {"type": "hook", "kicker": "Hermes Agent", "line": "Hire a whole team with one sentence.", "emphasis": "one sentence."},
    {"type": "terminal", "headline": "Just say what you need", "command": "set me up a content team", "output": ["one lead", "up to 6 specialists", "each with its own role"]},
    {"type": "steps", "headline": "You only talk to the lead", "items": [
      {"title": "You ask the lead", "note": "One Bot to talk to"},
      {"title": "The lead hands it out", "note": "It knows the whole roster"},
      {"title": "Specialists report back", "note": "Each one answers to the lead"}
    ]},
    {"type": "end", "line": "Set up your first team", "command": "hermes plugins install bot-forge"}
  ]
}
```

Copy the way of working, not the words.
