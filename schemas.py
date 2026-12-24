"""Tool schemas — what the LLM sees."""

TOOLSETS = ["browser", "code_execution", "computer_use", "connections", "cronjob", "delegation", "file",
            "image_gen", "terminal", "tts", "vision", "web"]
VIDEO_SKILLS = ["video-design", "video-story", "video-review", "video-custom-scene"]
BLOB_KINDS = ["round", "organic", "boxy", "capsule", "nub", "cloud", "droplet", "hexagon", "sun", "triangle"]

# Creation replaces the model block; name and provider must travel together.
MODEL = {
    "type": "object",
    "description": (
        "Optional explicit model route, applied before the Bot's first model call. "
        "Use only an authorized model/provider; omit to retain existing inheritance. "
        "Credentials belong in Hermes provider configuration, never here."
    ),
    "properties": {
        "default": {"type": "string", "minLength": 1},
        "provider": {"type": "string", "minLength": 1},
        "base_url": {"type": "string"},
        "api_mode": {"type": "string"},
    },
    "required": ["default", "provider"],
    "additionalProperties": False,
}


CREATE_AGENT = {
    "name": "create_agent",
    "description": (
        "Create a persistent Hermes Bot after that provisioning choice is authorized. "
        "For a generic job request, first use list_agents and inspect relevant skills/routines: "
        "prefer reuse, a skill, temporary delegation, or a routine on an existing owner when sufficient. "
        "A new profile is for a justified persistent responsibility, state or configuration difference, "
        "not every specialty. Explicit authorized Bot/profile creation stays direct; ask only about "
        "material ambiguity or missing authority. Apply the bundled skill 'bot-forge:bot-forge'. "
        "Write a job-specific SOUL.md in soul_md and use template when helpful. The tool provisions "
        "identity, memory, tools, skills and optional routines, tries a Bot Chat introduction, and "
        "handles the existing gateway topology without forcing a separate service. Creation failures "
        "attempt cleanup; authentication and gateway readiness can remain pending. Takes 1-3 minutes. "
        "Report the actual intro, warning and gateway result instead of assuming the Bot is live."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "template": {"type": "string", "description": (
                "start from a template instead of designing from scratch: a bundled one — 'chief-of-staff', "
                "'morning-brief', 'research-digest', 'competitor-watcher', 'engineering-outer-loop', "
                "'video-designer' — or a path to a "
                ".botforge.json file. Any other field you pass overrides the template's.")},
            "display_name": {"type": "string", "description": (
                "a cool, unique, Proper Case name for the Bot, e.g. 'Quill', 'Nova', 'Kairo' — never a generic "
                "role word like 'Writer' or 'Social'. Check list_agents first; if the tool says it's taken, pick another.")},
            "avatar_kind": {"type": "string", "enum": BLOB_KINDS, "description": "blob face silhouette that fits the Bot's vibe"},
            "allow_overlap": {"type": "boolean", "description": (
                "only after the tool refused because an existing Bot already does this job, and the user "
                "confirmed they want a second one anyway. Never pass it on a first attempt.")},
            "bot_screen": {"type": "boolean", "description": (
                "give this Bot its own desktop on the gateway host, so it browses and clicks on a screen "
                "the user can watch in Hermes Desktop, take over for a login or CAPTCHA, and hand back. "
                "Grants computer_use and browser. Linux gateway hosts only; the call is refused with the "
                "reason when the host cannot provide one. Ask for it when the job needs a real browser "
                "session a human may have to rescue.")},
            "sandbox": {"type": "string", "enum": ["local", "docker", "singularity", "apptainer"], "description": (
                "where this Bot's shell runs. 'local' (default) shares this machine; 'docker' gives the Bot its own "
                "container, so it cannot touch the user's files and cannot block other Bots. Use a sandbox for any "
                "Bot you give terminal or code_execution, and say so when you report back. The call is refused if "
                "the backend is not usable on this machine.")},
            "model": MODEL,
            "role": {"type": "string", "description": "role title, e.g. 'Social Media Manager'"},
            "description": {"type": "string", "description": "1-2 sentences on what it is good at (used for routing)"},
            "one_job": {"type": "string", "description": "the Bot's single job in one sentence"},
            "soul_md": {"type": "string", "description": "complete SOUL.md markdown you wrote for this Bot"},
            "memory": {"type": "array", "items": {"type": "string"}, "description": "2-5 starter facts useful for the job"},
            "toolsets": {"type": "array", "items": {"type": "string", "enum": TOOLSETS}, "description": (
                "extra toolsets the job needs (file, web, browser, clarify, memory, session_search, skills, todo "
                "are always included)")},
            "skill_categories": {"type": "array", "items": {"type": "string"}, "description": (
                "skill category folders to keep enabled, e.g. ['social-media','creative']; research and web stay "
                "on, others are disabled (not deleted)")},
            "ack_reactions": {"type": "boolean", "description": (
                "react to the user's message to show where a request stands (👀 picked up, ✅ done, ✋ needs "
                "approval, ⚠️ blocked). On by default; pass false only if the user wants a silent Bot.")},
            "approvals": {"type": "array", "items": {"type": "string"}, "description": (
                "things this Bot must ask the user before doing. Defaults to sending/publishing, spending money and "
                "deleting data when omitted; pass [] only if the user explicitly wants none. Written into its SOUL.md "
                "and memory as hard checkpoints.")},
            "needs": {"type": "object", "additionalProperties": {"type": "string"}, "description": (
                "what work handed to this Bot must come with before it can start, as short label -> plain "
                "sentence, e.g. {\"draft\": \"the text you want reviewed\", \"deadline\": \"when it ships\"}. "
                "Where `approvals` says what it will not do without asking, this says what it cannot begin "
                "without. Written into its SOUL.md and memory, and handoff_agent refuses a handoff that "
                "does not carry them rather than letting it spend a turn finding out. Up to 8.")},
            "reports_to": {"type": "string", "description": (
                "profile name of the Bot it escalates scope and priority calls to (its chief of staff), e.g. 'ceo'")},
            "bundled_skills": {"type": "array", "items": {"type": "string", "enum": VIDEO_SKILLS}, "description": (
                "skills that ship with Bot Forge to put inside this Bot. For a Bot that makes videos, give "
                "all four: 'video-design' turns a short storyboard into a designed MP4, 'video-story' plans what it says, "
                "'video-review' judges and fixes it, 'video-custom-scene' builds one scene by hand. It also needs the "
                "terminal toolset.")},
            "inherit_plugins": {"type": "array", "items": {"type": "string"}, "description": (
                "plugins installed on the user's main profile to copy into this Bot, by name (e.g. a persona or "
                "style plugin the user wants every Bot to have), or ['all'] for every plugin enabled there. Off "
                "by default: a Bot gets only the plugins it was asked for. Bot Forge itself is never copied, and "
                "no credentials travel with a plugin. Only pass it when the user asked for a plugin in the Bot.")},
            "routines": {
                "type": "array",
                "description": "optional recurring jobs, only when the job is naturally recurring",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "schedule": {"type": "string", "description": "cron expression like '0 9 * * 1' or 'every 2h'"},
                        "prompt": {"type": "string", "description": "self-contained instruction the Bot runs each time"},
                        "allow_frequent": {"type": "boolean", "description": (
                            "only when the user explicitly asked for a schedule faster than every 30 minutes")},
                    },
                    "required": ["schedule", "prompt"],
                },
            },
        },
        "required": [],
    },
}

LIST_AGENTS = {
    "name": "list_agents",
    "description": (
        "List every Hermes Bot (profile) on this machine with its name, description and model. Use before "
        "creating a Bot to avoid duplicates or name clashes, or to pick who to delegate to."
    ),
    "parameters": {"type": "object", "properties": {}},
}

ASK_AGENT = {
    "name": "ask_agent",
    "description": (
        "Ask another Hermes Bot something by profile name and wait for its reply (synchronous). In a Bot Chat "
        "session prefer the built-in message_agent for fire-and-forget delivery."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "profile name from list_agents"},
            "message": {"type": "string", "description": "self-contained message or task"},
            "reading_only": {"type": "boolean", "description": (
                "true to run that Bot's turn with only the toolsets that cannot reach outside "
                "the conversation — web search and vision. Hermes enforces it by not offering the "
                "rest to the model at all, so it is a restriction and not a request. It stops the "
                "Bot running commands, driving the desktop or browser, scheduling, delegating "
                "onward, or touching connected services. It does NOT let it read local files: "
                "Hermes' file toolset is read and write together, so file access is off entirely "
                "here. Use it for look-it-up work.")},
        },
        "required": ["name", "message"],
    },
}


REQUEST_TAKEOVER = {
    "name": "request_takeover",
    "description": ("Ask the user to take this Bot's screen because it cannot get past something "
                    "itself — a sign-in, a 2FA prompt, a CAPTCHA. Writes a blocked entry so they "
                    "are told, and gives them the command that opens the screen. Only a Bot with a "
                    "running Bot Screen can ask. Never ask the user for a password: they type it on "
                    "the Bot's screen, which the Bot cannot see."),
    "parameters": {
        "type": "object",
        "properties": {
            "reason": {"type": "string", "description": (
                "What you are stuck on, in one line, as the user will read it: "
                "'the site wants a 2FA code sent to your phone'.")},
            "task": {"type": "string", "description": "What you were in the middle of, if it helps them judge urgency."},
            "resume": {"type": "string", "description": "What you should do once they hand the screen back."},
        },
        "required": ["reason"],
    },
}


HANDOFF_AGENT = {
    "name": "handoff_agent",
    "description": (
        "Hand a piece of work to another Bot so it owns it from here — 'pass this to Nova', 'let Scout take "
        "the research', or when a task is another Bot's job (check list_agents). Unlike ask_agent, which asks "
        "a question and returns an answer, a handoff moves ownership: the other Bot is told it owns the task "
        "end to end, the work runs in its own Bot Chat where the user can watch it, and the result comes back "
        "as a state read from its reply — completed (✅), needs_you (✋), blocked (⚠️) or scheduled (⏳) — "
        "plus the reply itself. Both Bots journal it, and check_agents lists handoffs still in flight. Put "
        "everything the other Bot needs in `context`: your findings, links, constraints, what 'done' looks "
        "like — it does not see this chat. Never put a key or password in it; say where it lives instead. "
        "Synchronous: it waits for the other Bot, up to 15 minutes. Do not redo the work yourself afterwards."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "to": {"type": "string", "description": "the Bot that takes the work — profile name or roster title from list_agents"},
            "task": {"type": "string", "description": (
                "what the other Bot now owns, in one or two sentences, including what 'done' looks like")},
            "context": {"type": "string", "description": (
                "what you already know that it needs: findings so far, links, files by path, constraints, the "
                "user's preferences. Plain text, up to ~8,000 characters; summarise and point to the rest.")},
            "reading_only": {"type": "boolean", "description": (
                "true to run that Bot's turn with only the toolsets that cannot reach outside "
                "the conversation — web search and vision. Hermes enforces it by not offering the "
                "rest to the model at all, so it is a restriction and not a request. It stops the "
                "Bot running commands, driving the desktop or browser, scheduling, delegating "
                "onward, or touching connected services. It does NOT let it read local files: "
                "Hermes' file toolset is read and write together, so file access is off entirely "
                "here. Use it for look-it-up work.")},
            "brings": {"type": "object", "additionalProperties": {"type": "string"}, "description": (
                "the things that Bot says it needs before it can start, by the labels it declared. If it "
                "declared any and you leave one out, the handoff is refused before it is sent and the error "
                "names what is missing in that Bot's own words — so pass what you have, or ask the user for "
                "what you do not.")},
        },
        "required": ["to", "task"],
    },
}


UPDATE_AGENT = {
    "name": "update_agent",
    "description": (
        "Edit an existing Bot in place — use whenever the user wants one changed: 'make Inkwell funnier', "
        "'give Atlas the browser', 'Nova should never post without asking', 'rename it', 'add a Monday routine'. "
        "Pass only what changes. Use `soul_append` for a tweak and `soul_md` only when rewriting the whole "
        "persona (the previous file is backed up either way). Changes apply on the Bot's next turn; its chat "
        "history is kept. Never use this on the user's own main profile."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "profile name or Bot title from list_agents"},
            "needs": {"type": "object", "additionalProperties": {"type": "string"}, "description": (
                "replace what work handed to this Bot must come with, as label -> plain sentence. "
                "Pass {} to clear it.")},
            "soul_append": {"type": "string", "description": "markdown appended to its SOUL.md (preferred for small changes)"},
            "refresh_shared_policy": {
                "type": "boolean",
                "description": "re-inject the current shared operating policy into this Bot's SOUL.md, in place. "
                               "Use this after the user edits ~/.hermes/shared/BOT-POLICY.md and you want a Bot "
                               "up to date — create_agent cannot refresh an existing Bot because its name is "
                               "taken. Keeps the Bot's identity, persona and approvals, and backs SOUL.md up first.",
            },
            "soul_md": {"type": "string", "description": "complete replacement SOUL.md — only for a full rewrite"},
            "role": {"type": "string", "description": "role title, used if the identity line has to be rewritten"},
            "display_name": {"type": "string", "description": "new Proper Case display name in the roster"},
            "description": {"type": "string", "description": "new one-two sentence description"},
            "memory": {"type": "array", "items": {"type": "string"}, "description": "facts to append to its memory"},
            "add_toolsets": {"type": "array", "items": {"type": "string", "enum": TOOLSETS}},
            "remove_toolsets": {"type": "array", "items": {"type": "string", "enum": TOOLSETS}},
            "skill_categories": {"type": "array", "items": {"type": "string"},
                                 "description": "replacement set of enabled skill categories"},
            "avatar_kind": {"type": "string", "enum": BLOB_KINDS},
            "ack_reactions": {"type": "boolean", "description": (
                "true turns on reaction acknowledgements for a Bot created before this feature; it is added to "
                "the persona without replacing it")},
            "bot_screen": {"type": "boolean", "description": (
                "give an existing Bot its own desktop on the gateway host (adds computer_use and browser); "
                "refused with the reason when the host cannot provide one")},
            "ack_tapback": {"type": "boolean", "description": (
                "true installs the reaction hook inside this Bot so it can tapback the user's own message in the "
                "desktop app; needed once for a Bot created before that shipped")},
            "bundled_skills": {"type": "array", "items": {"type": "string", "enum": VIDEO_SKILLS}, "description": (
                "add or refresh a skill that ships with Bot Forge. For a Bot that makes videos, give "
                "all four: 'video-design' turns a short storyboard into a designed MP4, 'video-story' plans what it says, "
                "'video-review' judges and fixes it, 'video-custom-scene' builds one scene by hand. It also needs the "
                "terminal toolset.")},
            "inherit_plugins": {"type": "array", "items": {"type": "string"}, "description": (
                "copy these plugins from the user's main profile into this Bot and enable them (['all'] for every "
                "one enabled there) — the fix when check_agents flags plugins as enabled but not installed. "
                "Bot Forge itself and credentials are never copied.")},
            "model": {"type": "object", "description": "model block {default, provider, base_url} — only when asked"},
            "add_routines": {"type": "array", "items": {
                "type": "object",
                "properties": {"name": {"type": "string"}, "schedule": {"type": "string"}, "prompt": {"type": "string"}},
                "required": ["schedule", "prompt"]}},
            "remove_routines": {"type": "array", "items": {"type": "string"}, "description": "cron job ids to remove"},
        },
        "required": ["name"],
    },
}

COPY_AGENT = {
    "name": "copy_agent",
    "description": (
        "Duplicate an existing Bot under a new name — 'make another one like Inkwell but for LinkedIn'. Copies "
        "its persona, memory, skills, tools and model; no chat history and no routines. Follow with update_agent "
        "to specialise the copy."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "the Bot to copy"},
            "display_name": {"type": "string", "description": "cool, unique Proper Case name for the copy"},
            "description": {"type": "string"},
            "role": {"type": "string"},
            "avatar_kind": {"type": "string", "enum": BLOB_KINDS},
        },
        "required": ["name", "display_name"],
    },
}

SHARE_AGENT = {
    "name": "share_agent",
    "description": (
        "Share a Bot as a portable .botforge.json template: persona, its own memory, tools, skill choices, taught "
        "skills and routines — never chat history, facts about the user, or credentials. The file is scanned for "
        "secrets (CLEAN / WARN / BLOCK) and not written on BLOCK. Use mode='backup' only when the user wants a "
        "full private backup of their own Bot (that one includes chat history — tell them)."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "the Bot to share"},
            "mode": {"type": "string", "enum": ["template", "backup"], "description": "template (default) or backup"},
            "publish": {"type": "boolean", "description": (
                "also post the template as an unlisted gist and return a link anyone can import "
                "from. Uses the user's own GitHub CLI; refused with the reason when it is missing "
                "or signed out. Never use it with mode backup.")},
            "path": {"type": "string", "description": "optional file name/path under <hermes>/profile-exports (never overwrites)"},
        },
        "required": ["name"],
    },
}

IMPORT_AGENT = {
    "name": "import_agent",
    "description": (
        "Import a Bot from a .botforge.json template, an https link someone shared (a gist from share_agent "
        "publish=true, or any https URL serving the template), or restore a .tar.gz backup made with "
        "share_agent mode='backup'. Built fresh and secret-scanned like create_agent. Before importing "
        "someone else's Bot, read its soul_md and routines and tell the user what the Bot will do."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": (
                "a path to a .botforge.json template or .tar.gz backup, or an https link to a shared "
                "template (gist links are read directly)")},
            "display_name": {"type": "string", "description": "optional new Proper Case name for the imported Bot"},
        },
        "required": ["path"],
    },
}

HIDE_AGENT = {
    "name": "hide_agent",
    "description": (
        "Hide a Bot from the Desktop roster, or unhide it with hidden=false. Display only: the Bot keeps running "
        "and its routines keep firing. Prefer this over deleting when the user says a Bot is cluttering the list."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "hidden": {"type": "boolean", "description": "true to hide (default), false to bring it back"},
        },
        "required": ["name"],
    },
}

DELETE_AGENT = {
    "name": "delete_agent",
    "description": (
        "Permanently delete a Bot and all its chats. Disabled unless the operator turned it on, and it needs "
        "`confirm` to equal the Bot's exact profile name. Prefer hide_agent. Only call this when the user has "
        "clearly asked to delete that specific Bot in this conversation — never to tidy up on your own."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "the Bot to delete"},
            "confirm": {"type": "string", "description": "must equal the Bot's profile name exactly"},
        },
        "required": ["name", "confirm"],
    },
}


CREATE_TEAM = {
    "name": "create_team",
    "description": (
        "Provision the authorized new persistent members of a team. Before building, inspect "
        "list_agents and relevant skills/routines and apply the same persistence test to each member: "
        "reuse an existing Bot, a skill, temporary delegation or a routine when sufficient. "
        "A request for a team does not imply a new profile for every specialty or a fixed team size. "
        "Use lead_name for an existing lead; put only justified NEW profiles in members. "
        "Explicit authorized profile creation stays direct. Apply skill 'bot-forge:bot-forge'. "
        "Each new lead/member may have an explicit model route; omission preserves inheritance. "
        "Up to 6 members are built one at a time; failure cleanup is per Bot, not a team transaction. "
        "Report each member's warning and gateway status. Takes several minutes; say so before calling."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "team": {"type": "string", "description": "short team label, e.g. 'Content'"},
            "lead": {
    "type": "object",
    "properties": {
        "display_name": {"type": "string"}, "role": {"type": "string"}, "one_job": {"type": "string"},
        "description": {"type": "string"}, "soul_md": {"type": "string"},
        "model": MODEL,
        "avatar_kind": {"type": "string", "enum": BLOB_KINDS},
        "sandbox": {"type": "string", "enum": ["local", "docker", "singularity", "apptainer"]},
        "toolsets": {"type": "array", "items": {"type": "string", "enum": TOOLSETS}},
        "skill_categories": {"type": "array", "items": {"type": "string"}},
        "approvals": {"type": "array", "items": {"type": "string"}},
        "needs": {"type": "object", "additionalProperties": {"type": "string"}},
        "memory": {"type": "array", "items": {"type": "string"}},
        "routines": {"type": "array", "items": {
            "type": "object",
            "properties": {"name": {"type": "string"}, "schedule": {"type": "string"}, "prompt": {"type": "string"}},
            "required": ["schedule", "prompt"]}},
    },
    "required": ["display_name", "role", "one_job", "soul_md", "toolsets"],
},
            "lead_name": {"type": "string", "description": "profile name of an existing Bot to lead instead"},
            "members": {"type": "array", "maxItems": 6, "items": {
    "type": "object",
    "properties": {
        "display_name": {"type": "string"}, "role": {"type": "string"}, "one_job": {"type": "string"},
        "description": {"type": "string"}, "soul_md": {"type": "string"},
        "model": MODEL,
        "avatar_kind": {"type": "string", "enum": BLOB_KINDS},
        "sandbox": {"type": "string", "enum": ["local", "docker", "singularity", "apptainer"]},
        "toolsets": {"type": "array", "items": {"type": "string", "enum": TOOLSETS}},
        "skill_categories": {"type": "array", "items": {"type": "string"}},
        "approvals": {"type": "array", "items": {"type": "string"}},
        "memory": {"type": "array", "items": {"type": "string"}},
        "routines": {"type": "array", "items": {
            "type": "object",
            "properties": {"name": {"type": "string"}, "schedule": {"type": "string"}, "prompt": {"type": "string"}},
            "required": ["schedule", "prompt"]}},
    },
    "required": ["display_name", "role", "one_job", "soul_md", "toolsets"],
}},
        },
        "required": ["members"],
    },
}

TEACH_AGENT = {
    "name": "teach_agent",
    "description": (
        "Teach a Bot a repeatable procedure it keeps forever — 'remember how I write my weekly report', "
        "'this is how we onboard a client'. Saves a skill in the Bot's own skills folder that it loads when the "
        "job comes up. Use `steps` for a normal how-to; use `body` only when you have full skill markdown. "
        "Prefer this over stuffing long instructions into its SOUL.md."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "name": {"type": "string", "description": "the Bot to teach"},
            "skill": {"type": "string", "description": "short kebab-case skill name, e.g. 'weekly-report'"},
            "description": {"type": "string", "description": "one line: what this skill does"},
            "when": {"type": "string", "description": "when the Bot should reach for it"},
            "steps": {"type": "array", "items": {"type": "string"}, "description": "ordered, concrete steps"},
            "body": {"type": "string", "description": "complete SKILL.md markdown instead of steps"},
        },
        "required": ["name", "skill"],
    },
}


CHECK_POLICIES = {
    "name": "check_policies",
    "description": (
        "Check whether each Bot's shared operating policy is current — read-only. Bot Forge writes the "
        "canonical policy to ~/.hermes/shared/BOT-POLICY.md and inlines it into every Bot's SOUL.md, so a rule "
        "you edit once applies everywhere on the next build. Returns each Bot's fingerprint, which Bots are "
        "stale (built before your latest edit), and which have no shared policy at all. Use after editing the "
        "policy file, to find out which Bots need rebuilding — report the stale names and offer to rebuild them, "
        "don't rebuild without asking."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "policy_path": {
                "type": "string",
                "description": "optional: policy path relative to the Hermes root (default shared/BOT-POLICY.md)",
            }
        },
    },
}

CHECK_AGENTS = {
    "name": "check_agents",
    "description": (
        "Health check for the user's Bots — read-only. Reports each Bot's model, gateway, routines with estimated "
        "runs per day, days since last used, and flags: routines that run too often (every run costs a model "
        "call), paused or never-run routines, unused Bots, a SOUL.md missing the Bot's own name or approval "
        "checkpoints, plugins enabled in its config that are not installed in it (enabled but inert — fix with "
        "update_agent's inherit_plugins). It also returns `waiting_on_you`: everything a Bot got blocked on and "
        "wrote in its journal that nobody has answered yet — report those FIRST, oldest ones by name, because the user "
        "cannot see them without asking — and `handoffs`: work one Bot passed to another that has not ended in ✅ "
        "(needs the user, blocked, scheduled), so the user can see where a task went. Use when the user asks "
        "'how are my bots doing' or 'what needs me', "
        "during a weekly review, or before adding more routines. Suggest fixes; don't apply them without asking."
    ),
    "parameters": {
        "type": "object",
        "properties": {"name": {"type": "string", "description": "optional: check one Bot only"}},
    },
}


CHECK_INSTALL = {
    "name": "check_install",
    "description": (
        "Check whether Bot Forge itself is set up correctly on this machine — read-only. Reports which profiles "
        "have it enabled, whether each gateway is running the current plugin code (if not, its tools are invisible "
        "and a restart is needed), whether Desktop Bot Mode was detected, whether a new Bot's inherited model can "
        "sign in, which sandbox backends are usable, and the bundled templates. Use when the user says the tools "
        "are missing or a new Bot did not work, or right after installing. Report the failing checks and the exact "
        "next commands."
    ),
    "parameters": {"type": "object", "properties": {}},
}


AGENT_JOURNAL = {
    "name": "agent_journal",
    "description": (
        "Maintain a Bot's append-only work journal. New Bot Forge Bots have journaling enabled by default. "
        "Use action='add' after meaningful work to record observable outcomes, evidence, blockers and next steps; "
        "skip routine conversation. Use action='read' when the user asks what a Bot has done, or action='enable' "
        "once for an older Bot. When called inside a Bot's own chat, `name` can be omitted; otherwise pass a Bot "
        "name from list_agents. Never journal credentials, authentication material, facts unrelated to the Bot's "
        "job, private reasoning, or hidden chain-of-thought."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "action": {"type": "string", "enum": ["enable", "add", "read"]},
            "name": {"type": "string", "description": "Bot profile name or title; omit only from that Bot's own chat"},
            "title": {"type": "string", "description": "short factual entry title; required for add"},
            "summary": {"type": "string", "description": "what happened and why it matters; required for add"},
            "status": {"type": "string", "enum": ["planned", "progress", "completed", "blocked", "failed"],
                       "description": "entry outcome; defaults to progress"},
            "evidence": {"type": "array", "items": {"type": "string"},
                         "description": "commands, links, files, measurements, or other user-visible proof"},
            "next_steps": {"type": "array", "items": {"type": "string"}},
            "tags": {"type": "array", "items": {"type": "string"}},
            "date": {"type": "string", "description": "read only: YYYY-MM-DD; omit for newest entries"},
            "query": {"type": "string", "description": "read only: case-insensitive text filter"},
            "limit": {"type": "integer", "minimum": 1, "maximum": 50, "description": "read only; default 10"},
        },
        "required": ["action"],
    },
}


DELEGATE_OUTSIDE = {
    "name": "delegate_outside",
    "description": (
        "Hand a coding job to Claude Code, a different agent running on this machine — 'let Claude "
        "refactor this', 'get Claude to work out why these tests flake'. Use it for work inside one "
        "directory that needs a long autonomous session. It is NOT handoff_agent: Claude Code is not "
        "a Hermes Bot, Hermes does not dispatch its tools, and this Bot's Sentinel policy does not "
        "see them — once it starts, Hermes sees one subprocess. It reads and reports without "
        "changing anything unless may_edit is true, and it can never be given Claude Code's "
        "bypass-permissions mode. It spends the user's Claude subscription. Prefer handoff_agent or "
        "create_team when another Hermes Bot could do the job, and say in your reply that the work "
        "was done outside Hermes."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "task": {"type": "string", "description": (
                "the job, in a sentence or two, including what 'done' looks like")},
            "directory": {"type": "string", "description": (
                "absolute path it runs in; it sees this directory, not the user's whole machine")},
            "context": {"type": "string", "description": (
                "what it needs to know that it cannot read from the directory. Carried as data, "
                "never a key or password — say where the secret lives instead.")},
            "may_edit": {"type": "boolean", "description": (
                "false (default) runs it in plan mode: it reads and reports but changes nothing in "
                "the directory. true lets it edit files. Ask the user before passing true, and tell "
                "them to check the diff afterwards.")},
        },
        "required": ["task", "directory"],
    },
}
