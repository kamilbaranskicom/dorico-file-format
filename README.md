# dorico-file-format

An independent technical specification of the Steinberg Dorico project file format (`.dorico`,
`score.dtn`, `scorelibrary.dtn`), with the experiments and minimal test files needed to check it.

Dorico's format is undocumented and changes between releases. Steinberg does not offer it as an interchange format
and makes no promise that software reading it keeps working in later versions (MusicXML is the supported way to
move music between programs). This repository records what is known about it in a form that can be **checked
again** on any Dorico version:

- every property has a **verification method**;
- every property says whether it is **Confirmed** by experiment, only **Observed**, or a **Hypothesis**;
- every property names the **Dorico versions** it was checked in;
- **fixtures**, minimal projects made from scratch, let anyone repeat the experiments.

![The first bytes of score.dtn in a fixture: the 8-byte header that is always the same (ENC-1), followed by the number of keys, 3,199 (ENC-2)](docs/score-dtn-header.jpg)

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
| [`experiments/survey.py`](experiments/survey.py) | Surveys a large folder of projects (incrementally) and reports what SPEC.md does not cover yet: checks per Dorico version, new structures and values, version differences. |
| [`reference/dorico_dtn.py`](reference/dorico_dtn.py) | Reference reader and writer (reads the XML variant too). Pure Python 3, no dependencies. |
| [`reference/dtndiff.py`](reference/dtndiff.py) | Tree diff of two projects, for finding new properties. |
| [`docs/catalogue.md`](docs/catalogue.md) | Names used in project files (event types, property overrides, …) with the `fileVersion` range of each; companion files `docs/catalogue-*.md` list event fields, property values, enums, option values, identifier references, library entity ids, format history and container members. |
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

# many projects (any Dorico versions): what is not in SPEC.md yet? Run again to add new files.
python3 experiments/survey.py scan ~/Documents/Dorico
```

Work on copies. Never point the write tools at your only copy of a project.

## Status

Established on Dorico Pro 6.1.10 to 6.2.40 (macOS). The fixtures are being created; until a property's
check passes on a fixture it is marked `repro: pending` in SPEC.md.

### Checked on

| Dorico | OS | Checked | Result |
|---|---|---|---|
| Pro 6.1.10 – 6.2.40 | macOS | properties, fixtures F02, F08, F09, F10 | see SPEC.md |
| 1.x – 6.2.40 (`fileVersion` 1.476 – 1.1456) | macOS, Windows | read-only checks on 1 854 projects (`experiments/survey.py`) | encoding (ENC) unchanged; container differences in CONT-1/2/3/7 |
| 6.x | Windows | write tests **wanted** | |
| 5.x | any | write tests **wanted** | |
| Elements, SE | any | **wanted** | |

Each [result report](https://github.com/kamilbaranskicom/dorico-file-format/issues/new?template=result-on-a-dorico-version.md)
adds a row here.

## How to help (no code needed)

1. **Two minutes:** run the read-only checks on a few of your own projects (copies are not even needed;
   nothing is written) and paste the PASS / FAIL / SKIP lines into a
   [result report](https://github.com/kamilbaranskicom/dorico-file-format/issues/new?template=result-on-a-dorico-version.md)
   with your Dorico version and OS. Leave out the file names if they are private; never attach your projects.
   ```sh
   python3 experiments/run.py ~/Documents/Dorico/*.dorico
   ```
2. **Half an hour:** build a missing fixture by following its recipe in
   [`fixtures/README.md`](fixtures/README.md) (F01, F03–F07 are not built yet; F04 already has a build script in
   `fixtures/build/`) and open a pull request.
3. **With some Python:** pick a property marked `repro: pending` in SPEC.md and add the check or fixture it
   needs; see [CONTRIBUTING.md](CONTRIBUTING.md) and issues labelled
   [good first issue](https://github.com/kamilbaranskicom/dorico-file-format/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).

Questions and ideas: [Discussions](https://github.com/kamilbaranskicom/dorico-file-format/discussions).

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

## A note on modified files

Some experiments here (`@write` in `experiments/run.py`) and the file edits in dorico-bridge produce modified
projects, to learn how Dorico reacts to them. Steinberg advises against changing Dorico projects with any
software other than Dorico, and cannot support projects that were changed that way
([Steinberg's reply on the forum](https://forums.steinberg.net/t/free-tools-to-check-and-script-dorico-projects-and-a-shared-map-of-the-file-format-help-wanted/1047863/3)).
Use such files for experiments only, never as working files, and keep your originals. Reading a project, which
is what the checks do, changes nothing.

Dorico is a trademark of Steinberg Media Technologies GmbH. This project is not affiliated with Steinberg.
