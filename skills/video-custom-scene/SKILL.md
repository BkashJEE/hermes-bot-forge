---
name: video-custom-scene
description: "Build one scene by hand when the nine video-design scene types cannot show it: a bar chart, a diagram, two screens side by side. Load only after the storyboard version has passed its check."
version: 1.0.0
author: Bikash Joshi
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [video, motion, animation, hyperframes, gsap]
---

# A scene built by hand

Try this only when the user needs something the nine scene types cannot show. First try to say it with
a normal scene: `compare` covers most "this against that", and `image` covers most "look at this".

You need the `video-design` skill. Change **one** scene, and leave the rest of the page alone.

## Steps

1. Finish `storyboard.json` first, with a `stat` scene standing where the custom scene will go. Set
   its `seconds` to the time your scene needs. After step 2, do not change the storyboard again.
2. Run `node video.mjs check my-video`. It must print `CHECK PASSED` before you touch the page.
3. Open `my-video/index.html` and find the scene. Scene 2 is `<section id="s2" ...>` in the page and
   the block under `// scene 2:` in the script.
4. **Replace what is inside the section.** Keep the `<section ...>` tag itself exactly as it is.
5. **Replace the scene's own movement.** In its script block, keep the first line (`const t = ...`),
   the lines that name `"#s2"`, `"#ring"`, `"#light"` and `"#p0"` to `"#p11"`, and the closing `}`.
   Replace only the lines between them. If you delete a kept line, the scene will not slide in or out.
6. Add new styles just before `</style>`.
7. Check again, then make the stills and look. `check`, `stills` and `render` use your edited page.

If the check still fails after 3 tries, go back to a normal scene and tell the user why.

## Rules for the picture

- **Stay inside the section's own padding.** It keeps words away from the TikTok and Reels buttons.
  The room for content is 660 x 900 in portrait, and it is not the whole frame.
- **Use the colours that are there.** `class="em"` is the accent, `class="before"` is the quiet one,
  and plain text is already right. `currentColor` turns either into a fill. No new colours.
- **Accent on one thing only:** the thing the headline is about.
- **Text at least 34px** in portrait and square, 28px in landscape.
- **Copy an existing look:** `.card` for a box, `.dot` for a status dot, `.label` for a sentence.
- **Ask what a stranger would think a shape is.** Our first drawing for a number scene was a dial, and
  it looked like a loading spinner. It became a pile of balls.

## Rules for the movement

- Put every movement on `tl` at a time that starts from `t`. `t` is when the scene is in place and `d`
  is how long it lasts. HyperFrames makes the video by jumping to each moment, so anything that runs
  by itself comes out wrong: no `setTimeout`, no `requestAnimationFrame`, no CSS `animation` or
  `transition`, no `Math.random()`, no `Date`.
- Use `tl.fromTo(...)`, so that both ends are written down.
- Move `x`, `y`, `scale`, `rotation` and `opacity`. Do not move `width`, `top` or `margin`.
- Arrive in 0.4 to 0.7 seconds with `ease: "power3.out"`. Start items 0.1 to 0.25 seconds apart.
- Everything has arrived by the middle of the scene. The second half is for reading.
- The order things arrive in is the order people read them: headline, then the parts, then the point.
- Choose the elements with `q(".name")`. It looks only inside this scene.

## An example that works: a bar chart

Use it for 2 to 4 numbers of the same kind. The longest bar is 100% and every other bar is
`its number / largest number`, starting from zero, or the picture lies. Every number needs a source.

Inside the section:

```html
<h2 class="headline" style="font-size:76px">Six times more tests</h2>
<div class="bars">
  <div class="before"><div class="name"><span>v0.7.2</span><b>76</b></div><div class="fill" style="width:16%"></div></div>
  <div class="before"><div class="name"><span>v0.20.0</span><b>391</b></div><div class="fill" style="width:81%"></div></div>
  <div class="em"><div class="name"><span>v0.27.0</span><b>485</b></div><div class="fill" style="width:100%"></div></div>
</div>
<p class="source">Source: tests in the Bot Forge repository</p>
```

Before `</style>`:

```css
.bars{display:grid;gap:36px;margin-right:24px}
.bars .name{display:flex;justify-content:space-between;font-size:42px;margin-bottom:14px}
.bars .fill{height:52px;border-radius:16px;background:currentColor;transform-origin:0 0}
```

In the script block, in place of the old movement:

```js
q(".bars > div").forEach((row, i) => {
  tl.fromTo(row, {opacity: 0, x: -40}, {opacity: 1, x: 0, duration: .5, ease: "power3.out"}, t + .2 + i * .25);
  tl.fromTo(row.querySelector(".fill"), {scaleX: 0}, {scaleX: 1, duration: .7, ease: "power3.out"}, t + .3 + i * .25);
});
tl.fromTo(q(".source"), {opacity: 0}, {opacity: 1, duration: .4}, t + 1.3);
```

Those are the real numbers for Bot Forge. Put in your own, with their real source.
