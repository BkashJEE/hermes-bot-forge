"""The video-design skill: how it gets into a Bot, and what its script promises a weak model.

The script is JavaScript because HyperFrames needs Node anyway. These tests cover everything up to
the browser: validation, the page it writes, and the refusal to render an unchecked version. Whether
a frame looks right is HyperFrames' own check, which needs Chrome and the network and is not run here.
"""
import copy
import itertools
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from support import ROOT, forge, make_root, manage, portable, yaml  # isort: split

import schemas

SCRIPT = ROOT / "skills" / "video-design" / "scripts" / "video.mjs"


class SkillTravelsIntoABot(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = make_root(Path(tmp.name), profiles=("marlow",))
        self.marlow = self.root / "profiles" / "marlow"
        self.quiet = {"install_gateway": False, "suggest_connectors": False, "workspace_survey": False}

    def _run(self, _root, *args, **_kw):
        if args[:2] == ("profile", "create"):
            d = self.root / "profiles" / args[2]
            d.mkdir(parents=True)
            shutil.copy(self.root / "config.yaml", d / "config.yaml")
            other = d / "skills" / "gaming" / "chess"
            other.mkdir(parents=True)
            (other / "SKILL.md").write_text("---\nname: chess\n---\n", encoding="utf-8")
        return subprocess.CompletedProcess(args, 0, "Hi, I am here.", "")

    def _create(self, **spec):
        with mock.patch.object(forge, "run", side_effect=self._run), \
                mock.patch.object(forge, "has_bot_chat", return_value=True):
            return forge.forge({"hermes_root": str(self.root), "settings": self.quiet, **spec})

    def test_the_template_builds_a_bot_that_has_the_skill_with_its_script_switched_on(self):
        out = self._create(template="video-designer")
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["bundled_skills"], schemas.VIDEO_SKILLS)
        self.assertEqual(sorted(schemas.VIDEO_SKILLS), sorted(portable.bundled_skills()), "offered and shipped must match")
        self.assertIn("terminal", out["toolsets"])
        pdir = self.root / "profiles" / out["name"]
        skill = pdir / "skills" / "taught" / "video-design"
        self.assertEqual((skill / "scripts" / "video.mjs").read_bytes(), SCRIPT.read_bytes())
        disabled = yaml.safe_load((pdir / "config.yaml").read_text(encoding="utf-8"))["skills"]["disabled"]
        self.assertIn("chess", disabled, "narrowing the categories should still work")
        for name in schemas.VIDEO_SKILLS:
            self.assertTrue((skill.parent / name / "SKILL.md").is_file(), name)
            self.assertNotIn(name, disabled)

    def test_a_taught_skill_survives_narrowed_categories(self):
        out = self._create(role="Editor", display_name="Vesper", skill_categories=["creative"],
                           taught_skills={"house-style": "---\nname: house-style\n---\nShort sentences."})
        self.assertTrue(out["ok"], out)
        cfg = yaml.safe_load((self.root / "profiles" / out["name"] / "config.yaml").read_text(encoding="utf-8"))
        self.assertNotIn("house-style", cfg["skills"]["disabled"])

    def test_an_unknown_or_unsafe_name_is_refused_before_anything_is_created(self):
        for names in (["../../etc"], ["bot-forge"], ["nope"], "video-design", [{"x": 1}]):
            with self.subTest(names=names):
                out = self._create(role="Editor", display_name="Vesper", bundled_skills=names)
                self.assertFalse(out["ok"])
                self.assertIn("bundled", out["error"])
                self.assertFalse((self.root / "profiles" / "vesper").exists())

    def _update(self, **spec):
        return manage.manage({"op": "update", "name": "marlow", "hermes_root": str(self.root), **spec})

    def test_an_existing_bot_can_be_given_the_skill(self):
        cfg = self.marlow / "config.yaml"
        cfg.write_text(yaml.safe_dump({"skills": {"disabled": ["chess", "video-design"]}}), encoding="utf-8")
        out = self._update(bundled_skills=["video-design"], add_toolsets=["terminal"])
        self.assertTrue(out["ok"], out)
        self.assertIn("bundled_skills", out["changed"])
        self.assertTrue((self.marlow / "skills" / "taught" / "video-design" / "scripts" / "video.mjs").is_file())
        after = yaml.safe_load(cfg.read_text(encoding="utf-8"))
        self.assertEqual(after["skills"]["disabled"], ["chess"])
        self.assertIn("terminal", after["platform_toolsets"]["cli"])
        self.assertFalse(self._update(bundled_skills=["nope"])["ok"])

    def test_sharing_sends_the_name_and_only_sends_text_the_owner_changed(self):
        self._update(bundled_skills=["video-design"])
        tpl = portable.build_template(self.marlow, self.root)
        self.assertEqual(tpl["bundled_skills"], ["video-design"])
        self.assertEqual(tpl["taught_skills"], {})
        doc = self.marlow / "skills" / "taught" / "video-design" / "SKILL.md"
        doc.write_text(doc.read_text(encoding="utf-8") + "\nAlways use ember.\n", encoding="utf-8")
        tpl = portable.build_template(self.marlow, self.root)
        self.assertEqual(tpl["bundled_skills"], ["video-design"])
        self.assertIn("Always use ember.", tpl["taught_skills"]["video-design"])


@unittest.skipUnless(shutil.which("node") or os.environ.get("CI"),
                     "Node.js is not installed; CI has it, and there a missing node fails instead of skipping")
class Storyboard(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name) / "my video"
        self.assertEqual(self._node("new").returncode, 0)
        self.file = self.dir / "storyboard.json"
        self.board = json.loads(self.file.read_text(encoding="utf-8"))

    def _node(self, command, *flags):
        return subprocess.run(["node", str(SCRIPT), command, str(self.dir), *flags],
                              capture_output=True, text=True, encoding="utf-8", timeout=60)

    def _build(self, board, *flags):
        self.file.write_text(json.dumps(board), encoding="utf-8")
        return self._node("build", *flags)

    def assertRefused(self, needle, change):
        board = copy.deepcopy(self.board)
        change(board)
        out = self._build(board)
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn(needle, out.stderr)

    def test_the_example_builds_and_the_same_words_give_the_same_page(self):
        self.assertEqual(self._node("build").returncode, 0)
        first = (self.dir / "index.html").read_bytes()
        self.assertEqual(self._node("build").returncode, 0)
        self.assertEqual(first, (self.dir / "index.html").read_bytes())
        self.assertEqual(first.count(b'class="scene clip'), len(self.board["scenes"]))

    @staticmethod
    def _example(skill, language):
        text = (ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
        return re.search(rf"```{language}\n(.*?)```", text, re.DOTALL)[1]

    def test_the_story_example_follows_the_rules_it_teaches(self):
        board = json.loads(self._example("video-story", "json"))
        out = self._build(board)
        self.assertEqual(out.returncode, 0, out.stderr)
        text = " ".join((ROOT / "skills" / "video-story" / "SKILL.md").read_text(encoding="utf-8").split())
        for scene in board["scenes"]:
            line = (scene.get("headline") or scene["line"]).rstrip(".")
            self.assertIn(f"{line}. ", text + " ", "the headlines are quoted as a paragraph above the example")

    def test_the_hand_built_scene_fits_the_page_the_script_writes(self):
        """The recipe names parts of the page. Rename one in the script and the recipe has to follow."""
        self.board["scenes"].insert(1, {"type": "stat", "value": "3", "label": "things", "source": "a count"})
        self.assertEqual(self._build(self.board).returncode, 0)
        page = (self.dir / "index.html").read_text(encoding="utf-8")
        block = page[page.index("// scene 2:"):page.index("// scene 3:")]
        first, slide = block.index("const t ="), block.index('tl.fromTo("#s2"')
        self.assertLess(first, slide)
        self.assertLess(slide, block.index('tl.to("#ring"'), "the old movement sits between these two")
        styles = page[page.index("<style>"):page.index("</style>")] + self._example("video-custom-scene", "css")
        for name in re.findall(r'class="([\w-]+)"', self._example("video-custom-scene", "html")):
            self.assertRegex(styles, rf"\.{name}\b")

    def test_every_scene_type_builds_in_every_format_and_theme(self):
        (self.dir / "assets").mkdir(exist_ok=True)
        shutil.copy(ROOT / "docs" / "icon-256.png", self.dir / "assets" / "a.png")
        points = [{"title": "One thing", "note": "Why it matters"}, {"title": "Two"}, {"title": "Three"}]
        middle = [
            {"type": "steps", "headline": "In order", "items": points},
            {"type": "features", "headline": "No order", "items": points},
            {"type": "compare", "headline": "Old and new", "before": {"label": "Before", "points": ["slow"]},
             "after": {"label": "After", "points": ["fast"]}},
            {"type": "stat", "value": "1,204", "label": "things counted", "source": "the counter"},
            {"type": "terminal", "command": "echo hi", "output": ["hi"]},
            {"type": "image", "src": "assets/a.png", "headline": "The real thing"},
            {"type": "quote", "text": "It works.", "by": "A tester"},
        ]
        for form in ("portrait", "square", "landscape"):
            for theme in ("midnight", "glacier", "ember", "paper"):
                with self.subTest(format=form, theme=theme):
                    board = {**self.board, "format": form, "theme": theme,
                             "scenes": [self.board["scenes"][0], *middle, self.board["scenes"][-1]]}
                    out = self._build(board)
                    self.assertEqual(out.returncode, 0, out.stderr)

    def test_mistakes_come_back_as_instructions(self):
        def scene(n, **kw):
            return lambda b: b["scenes"][n].update(kw)
        self.assertRefused("shorten it by 12", scene(1, headline="x" * 60))
        self.assertRefused("placeholder text", scene(0, line="TODO write this", emphasis="TODO"))
        self.assertRefused("copied exactly", scene(0, emphasis="not in the line"))
        self.assertRefused("is not a field here", scene(2, colour="red"))
        self.assertRefused("scene 1 must be a hook", lambda b: b["scenes"].pop(0))
        self.assertRefused("last scene must be an end", lambda b: b["scenes"].pop())
        self.assertRefused("repeats the steps layout", lambda b: b["scenes"].insert(2, b["scenes"][2]))
        self.assertRefused("too close to the midnight background", lambda b: b.update(accent="#101010"))
        self.assertRefused("needs 2 to 4 items", scene(2, items=[]))
        self.assertRefused("type must be one of", scene(2, type="hologram"))

    def test_a_number_needs_a_source(self):
        self.assertRefused("source is missing", lambda b: b["scenes"].insert(
            1, {"type": "stat", "value": "10x", "label": "faster"}))

    def test_files_must_be_inside_the_project(self):
        for src in ("../secret.png", "/etc/passwd", "https://example.com/a.png", "C:\\a.png"):
            with self.subTest(src=src):
                self.assertRefused("must be a file inside the project", lambda b, src=src: b["scenes"].insert(
                    1, {"type": "image", "src": src, "headline": "Look"}))

    def _script(self, code):
        """Run a line of JavaScript against the script's exports and return what it logs as JSON."""
        out = subprocess.run(["node", "--input-type=module", "-e",
                              f"import * as v from {json.dumps(SCRIPT.as_uri())}; console.log(JSON.stringify({code}))"],
                             capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def _with_picture(self, **scene):
        (self.dir / "assets").mkdir(exist_ok=True)
        shutil.copy(ROOT / "docs" / "feature-cards-top.png", self.dir / "assets" / "a.png")
        board = copy.deepcopy(self.board)
        board["scenes"].insert(1, {"type": "image", "src": "assets/a.png", "headline": "Look", **scene})
        return board

    def test_a_picture_zooms_in_on_the_part_that_was_named(self):
        def zoom(**scene):
            out = self._build(self._with_picture(**scene))
            self.assertEqual(out.returncode, 0, out.stderr)
            page = (self.dir / "index.html").read_text(encoding="utf-8")
            moves = re.findall(r'q\("\.shot img"\), \{x: ([-\d.]+), y: ([-\d.]+), scale: ([\d.]+)', page)
            self.assertEqual(len(moves), 3, "whole, close, and a slow drift")
            return out.stdout, [tuple(map(float, m)) for m in moves]
        said, (whole, near, nearer) = zoom(focus="bottom right")
        self.assertNotIn("tip:", said)
        self.assertEqual(whole[2], 1)
        self.assertGreater(near[2], 1.2)
        self.assertGreater(nearer[2], near[2])
        self.assertLess(near[0], zoom(focus="bottom left")[1][1][0], "right must move the picture further left")
        self.assertGreater(zoom(area=[0, 50, 30, 30])[1][1][2], near[2], "a smaller area is a closer look")
        self.assertIn("tip: scene 2", zoom()[0])
        self.board["format"] = "landscape"
        self.assertEqual(zoom()[1][1][2], 1, "a picture that fits well is never cropped by a guess")

    def test_where_to_look_has_to_make_sense(self):
        for scene, needle in (({"focus": "middle"}, "focus must be one of"),
                              ({"focus": "toString"}, "focus must be one of"),
                              ({"focus": "left", "area": [0, 0, 50, 50]}, "not both"),
                              ({"area": [60, 0, 50, 50]}, "area must be four numbers"),
                              ({"area": [0, 0, 5, 50]}, "area must be four numbers"),
                              ({"area": "left"}, "area must be four numbers")):
            with self.subTest(scene=scene):
                out = self._build(self._with_picture(**scene))
                self.assertEqual(out.returncode, 1, out.stdout)
                self.assertIn(needle, out.stderr)

    def test_every_scene_is_still_there_while_the_next_one_arrives(self):
        for form in ("portrait", "landscape"):
            with self.subTest(format=form):
                self.assertEqual(self._build({**self.board, "format": form}).returncode, 0)
                page = (self.dir / "index.html").read_text(encoding="utf-8")
                times = [tuple(map(float, m)) for m in re.findall(
                    r'class="scene clip[^"]*" data-start="([\d.]+)" data-duration="([\d.]+)"', page)]
                self.assertEqual(len(times), len(self.board["scenes"]))
                for (start, long), (following, _) in itertools.pairwise(times):
                    self.assertAlmostEqual(start + long - following, 0.7, places=2)

    def test_shapes_fill_only_the_part_of_a_tall_video_that_words_stay_out_of(self):
        for form, count in (("portrait", 12), ("square", 0), ("landscape", 0)):
            self.assertEqual(self._build({**self.board, "format": form}).returncode, 0)
            page = (self.dir / "index.html").read_text(encoding="utf-8")
            self.assertEqual(page.count('class="shape"'), count, form)
        tall = self._script("v.FORMATS.portrait")
        words_end, words_right = tall["h"] - tall["box"]["b"], tall["w"] - tall["box"]["r"]
        layouts = self._script("Object.fromEntries(Object.keys(v.SCENES).map((k) => [k, v.formation(k)]))")
        for scene, shapes in layouts.items():
            with self.subTest(scene=scene):
                self.assertEqual(len(shapes), 12)
                for x, y, w, h, *_ in shapes:
                    clear = y - h / 2 - 22 >= words_end or x - w / 2 >= words_right  # 22 is how far they drift
                    self.assertTrue(clear, (x, y, w, h))

    def test_words_crossing_the_edge_count_only_when_they_stay_there(self):
        def finding(**kw):
            return {"code": "outside_safe_zone", "severity": "warning", "message": "m", "selector": "h2", "time": 1, **kw}
        off = {"code": "text_box_overflow", "severity": "error"}
        report = json.dumps([
            finding(heldMs=300), finding(heldMs=2000), finding(heldMs=100, severity="error"),
            finding(heldMs=25, containerSelector="#root", **off), finding(heldMs=900, containerSelector="#root", **off),
            finding(heldMs=26, containerSelector="div.card", **off)])
        kept = self._script(f"v.findings({report}).map((f) => f.heldMs)")
        self.assertEqual(sorted(kept), [26, 100, 900, 2000], "a word too big for its card is wrong however briefly")

    def test_a_failed_check_is_forgiven_only_for_words_on_their_way_out(self):
        leaving = {"code": "text_box_overflow", "severity": "error", "message": "m", "containerSelector": "#root", "heldMs": 25}
        stuck = {**leaving, "heldMs": 900}

        def forgiven(found, count, **part):
            layout = {"ok": False, "errorCount": count, "findings": found, **part}
            return self._script(f"v.onlyPassing({json.dumps({'ok': False, 'layout': layout})})")
        self.assertTrue(forgiven([leaving], 1))
        self.assertFalse(forgiven([leaving, stuck], 2))
        self.assertFalse(forgiven([leaving], 2), "an error that was counted but not listed")
        self.assertFalse(forgiven([leaving], 1, truncated=True))
        self.assertFalse(forgiven([], 0), "a failure with no reason given")

    def test_words_are_text_and_never_markup(self):
        self.board["scenes"][1]["headline"] = "<script>alert(1)</script> & co"
        out = self._build(self.board)
        self.assertEqual(out.returncode, 0, out.stderr)
        page = (self.dir / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("<script>alert", page)
        self.assertIn("&#60;script&#62;", page)

    def test_an_unchecked_version_is_not_rendered(self):
        self.assertEqual(self._node("build").returncode, 0)
        out = self._node("render")
        self.assertEqual(out.returncode, 1)
        self.assertIn("has not passed the check", out.stderr)

    def test_edits_made_by_hand_are_never_overwritten(self):
        self.assertEqual(self._node("build").returncode, 0)
        page = self.dir / "index.html"
        page.write_text(page.read_text(encoding="utf-8") + "<!-- mine -->", encoding="utf-8")
        self.assertIn("used as it is", self._node("build").stdout)
        self.board["title"] = "Changed"
        self.assertIn("throw away the edits", self._build(self.board).stderr)
        self.assertIn("mine", page.read_text(encoding="utf-8"))
        self.assertEqual(self._build(self.board, "--force").returncode, 0)
        self.assertNotIn("mine", page.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
