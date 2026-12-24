"""Portable Bot templates (.botforge.json): what gets shared, what never does, and the secret scan.

A template carries the Bot's design — persona, its own memory, tools, skill choices, taught skills, routines,
face. It never carries chat history, work journals, facts about the user (USER.md), credentials, logs or caches. Every
template is scanned for secrets on export and on import.
"""
import json
import re
import shutil
from pathlib import Path

if __package__:  # Hermes imports this as a package; the CLI entry points run it as a script
    from . import forge
    from . import policy
else:
    import forge
    import policy

FORMAT = "bot-forge/template"
VERSION = 1
MAX_TEMPLATE_BYTES = 512_000

# High-confidence credential shapes → BLOCK. Generic "key: value" assignments → WARN.
SECRET_PATTERNS = {
    "OpenAI/Anthropic-style key": re.compile(r"\b(sk|rk)-(ant-|proj-)?[A-Za-z0-9_-]{20,}"),
    "GitHub token": re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{40,}"),
    "Slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    "AWS access key": re.compile(r"\b(AKIA|ASIA)[A-Z0-9]{16}\b"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "Telegram bot token": re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "JWT": re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
}
GENERIC_SECRET = re.compile(r"(?i)\b(api[_-]?key|secret|password|passwd|token|bearer)\b\s*[:=]\s*['\"]?[^\s'\"]{12,}")


def scan_text(text: str) -> dict:
    """Verdict for a blob of text. Reports the kind and location of a finding, never the value."""
    findings = []
    for kind, rx in SECRET_PATTERNS.items():
        for m in rx.finditer(text):
            findings.append({"kind": kind, "severity": "block", "line": text.count("\n", 0, m.start()) + 1})
    for m in GENERIC_SECRET.finditer(text):
        findings.append({"kind": f"'{m.group(1)}' assignment", "severity": "warn",
                         "line": text.count("\n", 0, m.start()) + 1})
    verdict = "BLOCK" if any(f["severity"] == "block" for f in findings) else ("WARN" if findings else "CLEAN")
    return {"verdict": verdict, "findings": findings[:20]}


def _memory_entries(pdir: Path) -> list:
    mem = pdir / "memories" / "MEMORY.md"
    if not mem.exists():
        return []
    return [e.strip() for e in mem.read_text(errors="ignore", encoding="utf-8").split("§") if e.strip()]


def build_template(pdir: Path, root: Path) -> dict:
    """Snapshot a live Bot as a shareable template (design only — no history, user facts or credentials)."""
    meta = forge.load_yaml(pdir / "profile.yaml")
    bots = (meta.get("ui_meta") or {}).get("hermes-bots") or {}
    bots = bots if isinstance(bots, dict) else {}
    cfg = forge.load_yaml(pdir / "config.yaml")
    taught = {}
    taught_dir = pdir / "skills" / "taught"
    if taught_dir.is_dir():
        for skill_md in sorted(taught_dir.glob("*/SKILL.md")):
            taught[skill_md.parent.name] = skill_md.read_text(errors="ignore", encoding="utf-8")
    # A bundled skill has scripts beside its SKILL.md, and a template carries text only. So it travels by
    # name and the importer installs its own copy; the text goes along only if this Bot's was edited.
    bundled = []
    for name, folder in bundled_skills().items():
        if name in taught:
            bundled.append(name)
            if taught[name] == (folder / "SKILL.md").read_text(encoding="utf-8"):
                del taught[name]
    routines = []
    try:
        data = json.loads((pdir / "cron" / "jobs.json").read_text(encoding="utf-8"))
        for job in (data.get("jobs", []) if isinstance(data, dict) else data):
            sched = job.get("schedule")
            if isinstance(sched, dict):
                sched = (f"every {sched['minutes']}m" if sched.get("kind") == "interval" and sched.get("minutes")
                         else sched.get("expr") or sched.get("display"))
            if sched and job.get("prompt"):
                routines.append({"name": job.get("name") or "routine", "schedule": str(sched), "prompt": job["prompt"]})
    except (OSError, ValueError, AttributeError):
        pass
    title = bots.get("title") or meta.get("display_name") or pdir.name
    shape = str(bots.get("shape") or "")
    return {
        "format": FORMAT, "version": VERSION,
        "display_name": title,
        "role": forge.soul_role((pdir / "SOUL.md").read_text(errors="ignore", encoding="utf-8")) if (pdir / "SOUL.md").exists() else title,
        "description": meta.get("description") or bots.get("description") or "",
        "one_job": meta.get("description") or "",
        # Strip the inlined shared policy from an exported template. A template carries no
        # `shared_policy` key, so on import the receiving Bot would be built with this
        # Bot's rules already inlined in its persona -- and `check_policies` would call the
        # copy current. That silently overrides the importing user's own policy choice with
        # rules the original owner wrote. The importer re-injects from the local canonical
        # file, so dropping it here loses nothing.
        "soul_md": policy.strip_block(
            (pdir / "SOUL.md").read_text(encoding="utf-8", errors="ignore")
        ).lstrip() if (pdir / "SOUL.md").exists() else "",
        # the Bot's own starter facts; drop the auto-written identity line, the importer writes a fresh one
        "memory": [e for e in _memory_entries(pdir) if not e.startswith("My name is ")],
        "toolsets": [t for t in ((cfg.get("platform_toolsets") or {}).get("cli") or []) if t in forge.ALL_TOOLSETS],
        "disabled_skills": list((cfg.get("skills") or {}).get("disabled") or []),
        "taught_skills": taught,
        "bundled_skills": bundled,
        "routines": routines,
        "avatar_kind": shape.rsplit(":", 1)[-1] if shape.count(":") == 2 else "",
    }


def load_template(path: Path) -> dict:
    if path.stat().st_size > MAX_TEMPLATE_BYTES:
        raise ValueError(f"template is larger than {MAX_TEMPLATE_BYTES // 1000} KB")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise ValueError("not a bot-forge template (missing format: bot-forge/template)")
    if int(data.get("version", 0)) > VERSION:
        raise ValueError(f"template version {data['version']} is newer than this plugin understands")
    return data


def bundled_templates() -> dict:
    """name -> path for the starter templates shipped with the plugin."""
    folder = Path(__file__).resolve().parent / "templates"
    return {p.name.replace(".botforge.json", ""): p for p in sorted(folder.glob("*.botforge.json"))}


def bundled_skills() -> dict:
    """name -> folder for the skills this plugin can put inside a Bot.

    `bot-forge` itself is not one of them: a Bot must not be able to create or delete Bots.
    """
    folder = Path(__file__).resolve().parent / "skills"
    return {p.parent.name: p.parent for p in sorted(folder.glob("*/SKILL.md")) if p.parent.name != "bot-forge"}


def bundled_skill_error(names) -> str:
    """Why this list cannot be installed, or "" when it can. The names may come from a stranger's template."""
    known = bundled_skills()
    if not isinstance(names, (list, tuple)) or any(not isinstance(n, str) for n in names):
        return "bundled_skills must be a list of names"
    unknown = [n for n in names if n not in known]
    return (f"unknown bundled skill: {', '.join(unknown)[:120]}. Available: {', '.join(known)}" if unknown else "")


def install_bundled_skill(pdir: Path, name: str) -> Path:
    """Copy a bundled skill, scripts included, to where this Bot's taught skills live."""
    dest = pdir / "skills" / "taught" / name
    shutil.copytree(bundled_skills()[name], dest, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__", ".*"))
    return dest
