---
name: check-dorico-version
description: Re-test the whole Dorico file-format spec on a new Dorico version (fixtures, checks, write experiments) and update statuses and version lists.
---

# Test the spec on a new Dorico version

0. On a computer people work on, install the new version through dorico-bridge (`dorico-bridge dorico
   snapshot`, `install`, `verify --launch`), so there is a way back if it breaks something.
1. Record the version from *Dorico > About Dorico* (or `dorico-bridge dorico status`) and the OS.
2. Recreate every fixture by its recipe in `fixtures/README.md` (or open the existing fixtures and save
   them once, noting that in versions.md: a resave tests reading, a fresh recipe tests creation too).
3. Round trip first: `python3 reference/dorico_dtn.py check fixtures/F02-flute.dorico` (any built fixture). If it fails, the
   encoding changed: stop and examine ENC-* first (tree diff of old vs new fixture).
4. `python3 experiments/run.py fixtures/*.dorico`: each PASS adds the version to that property's version
   list; each FAIL marks the property *Broken in x.y.z* (keep the old text, add what changed).
5. `python3 experiments/run.py --write out fixtures/*.dorico`, open each file in `out/` in the new Dorico,
   compare with `out/README.txt`, note results per property.
6. Add `kScore/fileVersion` of the new version to TREE-7.
7. Update the property index and `fixtures/versions.md`. Summarise in the commit message: version,
   passed, broken, new observations.
8. In dorico-bridge: `learn_command_names` for the new version, the unit tests, and the KNOWLEDGE rows that
   depend on the log or on command parameters (`LIVE-n`): mark what no longer holds, as here.
