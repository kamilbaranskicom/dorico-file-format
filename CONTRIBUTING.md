# Contributing

## Ground rules

Observation of files and of Dorico's behaviour (see Principles in README.md). Reading text that ships in
the application files is fine; decompiling, disassembling, debugging or patching Dorico is not, and findings
obtained that way are not accepted. Do not commit bulk text extracted from the application.

## Report a result on another Dorico version

The quickest report needs no fixtures: run `python3 experiments/run.py` on a few projects saved by your
Dorico (read-only) and open an issue with the PASS / FAIL / SKIP lines, your Dorico version and OS. Leave out
private file names; never attach the projects. The full report:

1. Make the fixtures with your Dorico by following their recipes in `fixtures/README.md`.
2. Run `python3 experiments/run.py fixtures/*.dorico` and, for write experiments,
   `python3 experiments/run.py --write out fixtures/*.dorico`, then open each file in `out/` in Dorico.
3. Open an issue with the Dorico version, OS, the output, and the outcome of each write experiment.

A FAIL does not delete a property. It is marked *Broken in x.y.z* and the entry is updated once the new
behaviour is understood.

## Add a property

1. Find it. The usual method: save a fixture, change one thing in Dorico, save under a new name, and run
   `reference/dtndiff.py` on the two files.
2. Add an entry to `SPEC.md` with the next free ID in its section and status **Hypothesis**. Fill in
   versions, verification method and fixture. IDs are never reused or renumbered.
3. Add a check to `experiments/run.py` (decorator `@check("ID")` for read-only checks,
   `@write("ID")` for edited copies that must be opened in Dorico).
4. If no fixture shows the property, add a recipe to `fixtures/README.md` and the fixture made from it.
5. Raise the status only with evidence:
   - **Observed**: the check passes on every file you examined; say how many and which versions;
   - **Confirmed**: a controlled experiment matched its prediction (file opened without errors in
     `application.log`, the result in Dorico matched); describe it in the entry.

## Fixture rules

- Made from scratch in Dorico, following a recipe; no third-party music, no personal data in Project Info.
- Saved once, then anonymized with `dorico-bridge anonymize` (Dorico stores the path it was saved to, which
  contains the user name, and a preview image); no other change. Dorico version recorded in
  `fixtures/versions.md`.
- Small. Remove nothing by hand from a saved fixture: edited files are produced by `run.py --write`.

## What may be shared

This repository describes a file format. Everything in it must be about the format, never about someone's
music:

- No real titles, names (composers, lyricists, performers, users), lyrics or passages of real pieces, also not
  as examples in SPEC.md, checks or issues. Use made-up values (`Song`, `Jan Kowalski`, `la la la`).
- No projects other than fixtures made from recipes; never a project you work on, even anonymized:
  anonymizing removes Project Info and paths, not the music, the text or names given to styles and templates.
- `dorico-bridge contribute` enforces this: it refuses changes that contain the names, titles or lyric
  phrases of the projects used in learning sessions, or of projects you list with
  `dorico-bridge private-terms add PROJECT` (the list stays on your computer).

## Rules for changes (agents and people)

- **Agent instructions** (AGENTS.md, CLAUDE.md, `.claude/skills/`, the principles) change only when the
  owner asks for it, in a pull request that says so in its title and changes no code. `dorico-bridge contribute`
  refuses them otherwise (`--agent-instructions` once the owner asked).
- **Invitations to share** must be seen: after a finding, end the reply with a short block of its own (a
  bold line or small heading) that says what would be shared, that sharing is optional, and how (`contribute`).
  Once per finding, not in every reply; nothing is sent without the user's yes.
- **Status follows the evidence.** Confirmed / verified only when Dorico shows, plays or exports exactly
  the predicted result. A file that opens without errors and keeps the values on saving is Observed /
  implemented. The entry says what was checked.
- **Name the agent.** Every change says who made it: `dorico-bridge contribute --made-with "<agent and model>"`
  (or "<name>, by hand"); commits made without `contribute` carry a `Co-Authored-By:` trailer.
