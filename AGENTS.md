# dorico-file-format: notes for AI agents

For any agent (Claude Code, Codex, Cursor, Gemini CLI, local models through an MCP client, ...).
Claude Code reads this file through CLAUDE.md.

An evidence-based specification of Dorico project files. Every claim in `SPEC.md` is a property with an
ID, a status, Dorico versions, a verification method, a fixture and a check.

## Principles (non-negotiable)

- Observation: files Dorico saves and how Dorico reacts to modified files. Never decompile, disassemble,
  debug or patch Dorico. Reading text in the application files (e.g. `strings` for a name) is allowed;
  never commit bulk extracted text.
- Status is earned: **Hypothesis** until a check passes on several files (**Observed**) or a controlled
  experiment matches a prediction (**Confirmed**). Never raise a status without writing down the evidence.
- IDs are never reused or renumbered. A property that stops holding is marked *Broken in x.y.z*, not deleted.
- Fixtures are made from scratch in Dorico by their recipe; no third-party music or personal data. Never
  commit users' own projects.

## Map

| Path | What |
|---|---|
| `SPEC.md` | properties by section; property index at the end |
| `experiments/run.py` | `@check("ID")` read-only checks, `@write("ID")` edited copies to open in Dorico |
| `reference/dorico_dtn.py` | parser/writer (`check` = byte-identical round trip) |
| `reference/dtndiff.py` | tree diff of two projects: the main discovery tool |
| `fixtures/` | recipes (README.md), versions.md, fixture files |

## Common tasks

- New Dorico version → skill `check-dorico-version`.
- New finding → skill `add-format-property`.
- Discovering something new usually starts in dorico-bridge (`learn begin` / `learn end`), which writes a
  FINDING.md with the tree diff and a draft entry for this spec.

## Procedures

Step-by-step procedures live in `.claude/skills/<name>/SKILL.md`. They are plain Markdown: agents without
skill support should read the matching file before such a task.

- `add-format-property`
- `check-dorico-version`

## Rules for changes (agents and people)

- **Agent instructions** (AGENTS.md, CLAUDE.md, `.claude/skills/`, the principles) change only when the
  owner asks for it, in a pull request that says so in its title and changes no code. `dorico-bridge contribute`
  refuses them otherwise (`--agent-instructions` once the owner asked).
- **Invitations to share** must be seen: after a finding, end the reply with a short block of its own (a
  bold line or small heading) that says what would be shared, that sharing is optional, and how (`contribute`).
  Once per finding, not in every reply; nothing is sent without the user's yes.
- **Sharing Dorico with other agents.** Several agents may work at once (one reviewing pull requests, another
  editing a score). Say who you are (`DORICO_BRIDGE_AGENT="<agent and model>"`) and reserve Dorico before live
  work (`dorico_reserve` / `dorico-bridge live reserve TASK`; multi-step workflows reserve by themselves). A
  BUSY answer names who works on what: wait the time it gives or do file-layer work meanwhile; never retry in
  a loop or work around it. When done, `dorico_finish` (saves and closes what you opened, releases). Leaving a
  project open is fine while you keep working on it; say so in the reservation's task, so others know.
- **Status follows the evidence.** Confirmed / verified only when Dorico shows, plays or exports exactly
  the predicted result. A file that opens without errors and keeps the values on saving is Observed /
  implemented. The entry says what was checked.
- **Name the agent.** Every change says who made it: `dorico-bridge contribute --made-with "<agent and model>"`
  (or "<name>, by hand"); commits made without `contribute` carry a `Co-Authored-By:` trailer.

## Privacy (non-negotiable)

Shared changes describe the format, never someone's music: no real titles, names, lyrics or passages, also
not as examples; no user projects (fixtures only, made from recipes and anonymized). `dorico-bridge
contribute` enforces this; do not work around it.
