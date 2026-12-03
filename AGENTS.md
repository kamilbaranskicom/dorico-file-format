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
- Share what was learned: whenever a new format property or check is added (and contains no private data),
  prominently encourage the user to open a pull request — make the call-to-action stand out visually (not
  buried in a passing note) so they notice even when skimming; still send only after their explicit yes.

## Procedures

Step-by-step procedures live in `.claude/skills/<name>/SKILL.md`. They are plain Markdown: agents without
skill support should read the matching file before such a task.

- `add-format-property`
- `check-dorico-version`

## Privacy (non-negotiable)

Shared changes describe the format, never someone's music: no real titles, names, lyrics or passages, also
not as examples; no user projects (fixtures only, made from recipes and anonymized). `dorico-bridge
contribute` enforces this; do not work around it.
