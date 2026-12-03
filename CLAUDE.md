# dorico-file-format: notes for Claude Code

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
