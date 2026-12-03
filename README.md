# dorico-file-format

An independent technical specification of the Steinberg Dorico project file format (`.dorico`,
`score.dtn`, `scorelibrary.dtn`), with the experiments and minimal test files needed to check it.

Dorico's format is undocumented and changes between releases. This repository records what is known about
it in a form that can be **checked again** on any Dorico version:

- every property has a **verification method**;
- every property says whether it is **Confirmed** by experiment, only **Observed**, or a **Hypothesis**;
- every property names the **Dorico versions** it was checked in;
- **fixtures**, minimal projects made from scratch, let anyone repeat the experiments.

Tools built on this knowledge live in a separate repository, [**dorico-bridge**](https://github.com/kamilbaranskicom/dorico-bridge); it can also teach itself new
properties by watching you do something once in Dorico, and send them here as a pull request.

**Help wanted.** Every Dorico user can check the properties on their version (`experiments/run.py`) or add
new ones; see [CONTRIBUTING.md](CONTRIBUTING.md). Only the format is shared, never anyone's music: no real
titles, names, lyrics or projects, only fixtures made from recipes and anonymized.

## Contents

| Path | What |
|---|---|
| [`SPEC.md`](SPEC.md) | The specification: properties with ID, status, versions, verification, fixture, check. |
| [`fixtures/`](fixtures/) | Minimal test projects and the recipe for each ([`fixtures/README.md`](fixtures/README.md)). |
| [`experiments/run.py`](experiments/run.py) | Runs the check of each property on project files; writes edited copies for write experiments. |
| [`reference/dorico_dtn.py`](reference/dorico_dtn.py) | Reference reader and writer. Pure Python 3, no dependencies. |
| [`reference/dtndiff.py`](reference/dtndiff.py) | Tree diff of two projects, for finding new properties. |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How to add a property or report a result on a new version. |

## Quick start

```sh
# round trip and structure checks on any project of yours (read-only)
python3 experiments/run.py MyProject.dorico

# all checks on the fixtures
python3 experiments/run.py --fixtures

# write experiments: edited copies to open in Dorico, with expected outcomes in out/README.txt
python3 experiments/run.py --write out fixtures/F02-flute.dorico

# what did Dorico change?
python3 reference/dtndiff.py before.dorico after.dorico
```

Work on copies. Never point the write tools at your only copy of a project.

## Status

Established on Dorico Pro 6.1.10 to 6.2.40 (macOS). The fixtures are being created; until a property's
check passes on a fixture it is marked `repro: pending` in SPEC.md.

## Principles

- **The file format only.** This project documents Dorico's project files for interoperability. It
  works from what anyone can observe: the files Dorico saves, what Dorico does when it opens a modified
  file, its log, and its user interface. The project's premise is that analysing a file format for
  interoperability is lawful.
- **No reverse engineering of the program's code.** We do not decompile, disassemble, debug or patch
  Dorico. Reading text and data that ship inside the application files (strings, resources, configuration)
  is allowed, like reading any other file; such text is used only to name things, never published in bulk.
  Contributions that rely on decompiling, disassembling or debugging are not accepted.
- **No Steinberg code or proprietary material.** Nothing here is copied from Dorico. Fixtures are made
  from scratch and contain no third-party music.
- **Evidence over belief.** Every property says how it can be checked, how strongly it is established, and
  on which Dorico version.

Dorico is a trademark of Steinberg Media Technologies GmbH. This project is not affiliated with Steinberg.
