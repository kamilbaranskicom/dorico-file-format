---
name: add-format-property
description: Add a new property to the Dorico file-format spec from a finding (tree diff, FINDING.md), with status, version, verification method, fixture and an automated check.
---

# Add a property to SPEC.md

1. **State one claim** that a check can test: a path, a value, a relation ("`kCueOctaveShift` int -1 shows
   the cue an octave lower"). Split compound findings into several properties.
2. **Pick the ID**: the section prefix already used in SPEC.md for that area (`grep -o '^### [A-Z]*-'
   SPEC.md | sort -u` lists them: CONT, ENC, TREE, MAP, TIME, NOTE, LYR, BAR, MARK, BRK, CUE, PT, PLY, KIT,
   LAY, LIB, CHORD, DYN, LINE, HARP, ...; a new prefix only for a new area) and the next free number. Never
   reuse IDs.
3. **Write the entry** in its section, shaped like its neighbours:
   - heading `### ID · claim`;
   - status line: `` `Hypothesis` · <versions> · fixture: <F..> · check `ID` · repro: pending ``;
   - one paragraph with exact record names and values;
   - `*Verify:*` how anyone repeats it (fixture, action, what to look for).
4. **Add the check** to `experiments/run.py`: `@check("ID", fixtures=[...])` raising AssertionError on
   failure, or `@write("ID")` producing an edited copy plus the expected outcome in Dorico.
5. **Fixture**: if none shows the property, add a recipe to `fixtures/README.md` (exact Dorico steps) and,
   when possible, the fixture made by following it; record the version in `versions.md`.
6. **Run** `python3 experiments/run.py --only ID <files>`; update the property index at the end of SPEC.md.
7. **Status**: Hypothesis now. Observed after passing on several independent files (say how many and
   which versions). Confirmed only after a controlled experiment: write the change with the reference
   writer, open in Dorico, no log errors, predicted result visible. Write the evidence into the entry.
   Set `repro: yes` once the check passes on a committed fixture.
