# Dorico project file format (`.dorico`): specification

Unofficial technical description of the project files written by Steinberg Dorico. It was produced by
reading project files, writing modified copies, and watching what Dorico does with them. It is not based on
Steinberg code or documentation.

The specification is a list of **properties**. Each property is one testable claim about the format and has:

- an **ID** (`ENC-4`, `CUE-2`, …). IDs are never reused or renumbered;
- a **status**: Confirmed, Observed or Hypothesis (defined below);
- the **Dorico versions** in which it was checked;
- a **verification method**: how anyone can check the claim again;
- the **fixture** (minimal test project in [`fixtures/`](fixtures/)) and the **check** in
  [`experiments/`](experiments/) that reproduce it, where they exist.

Start with [README.md](README.md) for the scope, the principles and how to run the experiments.

## Status levels

| Status | Meaning | What would change it |
|---|---|---|
| **Confirmed** | Tested by a controlled experiment. We predicted an outcome, changed one thing (in a file, or in Dorico), and the predicted outcome happened: the file opened without errors in `application.log` and the engraved or saved result matched. | One failed repetition on any version: the property is marked *Broken in x.y.z* and re-examined. |
| **Observed** | True in every file we examined. Never contradicted, but never tested by changing it. | One counter-example. |
| **Hypothesis** | Our interpretation. It fits the data, but rests on few cases or on no experiment. Treat it as a guess. | Any experiment. |

**Public reproduction.** Most properties were first established on a private corpus (below). A property
counts as publicly reproduced when its check passes on a fixture in this repository. Each entry says
`repro: yes` or `repro: pending`. The [property index](#property-index) lists both.

## Evidence base

| Name | What it is |
|---|---|
| **Corpus K** | 150 project files of one orchestral project (10 pieces, about 40 players each, and their revisions). Created in Dorico 6.0.22 or 6.1.10; last saved by Dorico **6.1.10** (20 files), **6.2.30** (1), **6.2.31** (44) and **6.2.40** (85). Dorico Pro, macOS. Private (copyrighted music); not published. Some later revisions were written by our tools and then opened in Dorico. |
| **Run R1** | `experiments/run.py` on 135 corpus-K files (70 last saved by 6.2.40, 44 by 6.2.31, 1 by 6.2.30, 20 by 6.1.10), 3 December 2026: CONT-1, CONT-3, ENC-1, ENC-3, ENC-4, ENC-6, ENC-7, ENC-8, ENC-9, TREE-7 passed on all 135; TREE-4 on 95 (see TREE-4). |
| **Write tests W** | About 30 edits of corpus-K files, written with the reference implementation, opened in Dorico Pro 6.2.31 / 6.2.40 on macOS, checked in `application.log` and in exported PDFs. November–December 2026. |
| **Fixtures F** | Minimal projects made from scratch for this repository; see [`fixtures/README.md`](fixtures/README.md). |
| **Survey S2** | `experiments/survey.py` on 40 projects downloaded from a public website offering free Dorico scores (classical works, 1–15 flows), 4 December 2026: last saved by Dorico 6.0.22–6.2.40, `fileVersion` 1.1392–1.1456, with S1 and corpus K as baseline. Read-only checks only. Not published. |
| **Sweep C1** | dorico-bridge `discover sweep` on fixture F10, 7 December 2026, Dorico Pro 6.2.40, macOS: 244 editing commands (no parameters, no dialog), each run once through the Remote Control API on a fresh copy that Dorico had saved first; the saved file before and after the command compared record by record. 80 commands changed the file, 139 ran without changing it, 25 did not run in their context. Results: [dorico-bridge `docs/commands-6.2.md`](https://github.com/kamilbaranskicom/dorico-bridge/blob/main/docs/commands-6.2.md). |
| **Live tests T1** | dorico-lab recipes on copies of F10 and of private projects, 14–20 December 2026, Dorico Pro 6.2.40, macOS: one edit each through the Remote Control API, a dialog or a panel, then the saved files before and after compared record by record (section 20). Not published. |
| **Survey S1** | `experiments/survey.py` on a private collection of 2 258 project files from many sources (macOS and Windows), 4 December 2026: 1 854 distinct projects, `fileVersion` 1.476 to 1.1456 (Dorico 1.x to 6.2.40), plus corpus K as baseline. Read-only checks only. Not published. Scanned again on 5 December 2026 (survey v5: library entity ids, LIB-4..LIB-7, LAY-9, PLAY-1; 2096 distinct projects with S2 and corpus K). |

"Versions" below lists the `lastSavedVersion` values of the files a property was checked on. For write
tests it lists the Dorico version that opened the written file.

## Conventions

- Byte values are hexadecimal. Integers are little-endian. **LEB128** means unsigned LEB128.
- Paths in the tree are written `kScore/flows/array/flow`, using the key names of the records.
- *Positions* and *durations* are in quarter notes unless stated otherwise.

---

## 1. Container (`CONT`)

### CONT-1 · A `.dorico` file is a ZIP archive
`Confirmed` · versions 6.1.10–6.2.40 · fixture: any · check `CONT-1` · repro: pending

The file is a standard ZIP archive with deflate-compressed members. Members seen in every file:
`META-INF/container.xml` and the two trees, `score.dtn` and `scorelibrary.dtn` (or `score.xml` and
`scorelibrary.xml`, CONT-7). Nearly always: `supplementary_data/scoreinfo/scoreinfo.xml`.
Usually also present: `supplementary_data/vstaudioengine/enginedata`, `supplementary_data/workspace/workspace.xml`,
`supplementary_data/preview/preview.pdf`, `supplementary_data/preview/preview.png`, and other XML files under
`supplementary_data/`.

*Observed (S1):* `scoreinfo.xml` is missing in some files: all files with `fileVersion` 1.476 (Dorico 1.x),
all 8 files with `fileVersion` 1.1059–1.1096, and 10 files with `fileVersion` 1.1452 and
1.1456 that also have no preview (origin unknown). Readers should not require it, and the check `CONT-1` does
not. One project stores the tree as XML instead of `.dtn` (CONT-7).

*Verify:* open with any ZIP tool (`unzip -l`). Confirmed because rewritten archives (W) open in Dorico.

### CONT-2 · `container.xml` names `score.dtn` as the root file
`Observed` · 6.1.10–6.2.40 · fixture: any · check `CONT-2` · repro: pending

`META-INF/container.xml` is an OCF-style container with
`rootfile full-path="score.dtn" media-type="application/vnd.steinberg.dorico-project"`.

*Observed (S1):* the root file is `score.xml` in the XML variant (CONT-7), and also in 1 of 6 files with
`fileVersion` 1.476 that nevertheless contain `score.dtn` and no `score.xml`. Readers should look for the
members themselves rather than trust `full-path`.

*Verify:* read the XML.

### CONT-3 · `scoreinfo.xml` records the Dorico version
`Observed` · 6.1.10–6.2.40 · fixture: any · check `CONT-3` · repro: pending

`supplementary_data/scoreinfo/scoreinfo.xml` is plain XML with title, composer, lyricist, arranger and
other credits, player names, creation and save dates, and the elements `createdVersion` and
`lastSavedVersion` (for example `6.1.10`, `6.2.40`).

*Observed (S1):* this form (root element `Score`) is written from Dorico 6.0.22 on. Files with `fileVersion`
1.982 to 1.1301 (1 006 projects, Dorico before 6.0) have a different `scoreinfo.xml`: root `kScore` with only
`kTitle` and `kComposer`, and no version. For those files `kScore/fileVersion` (TREE-7) is the only version
marker, and the check `CONT-3` reports SKIP.

*Verify:* read the XML; save a project in a known Dorico version and compare `lastSavedVersion` with
*Dorico › About*.

### CONT-4 · No checksums or signatures
`Confirmed` · write tests in 6.2.31, 6.2.40 · fixture: F02 · check `CONT-4` (manual step) · repro: pending

Replacing `score.dtn` and/or `scorelibrary.dtn` with different content, and copying every other member
unchanged, gives a file that Dorico opens normally. Nothing else in the archive refers to the bytes of the
`.dtn` members.

*Verify:* change one attribute value (for example a player name), rewrite the archive, open it in Dorico.
The changed value appears and `application.log` shows no error.

### CONT-5 · Previews are not updated by external edits
`Observed` · 6.2.31 · fixture: F02 · check none · repro: pending

`preview.pdf` and `preview.png` are written by Dorico on save. After an external edit they show the old
state until Dorico saves the project again. Dorico does not use them when opening.

*Verify:* edit a fixture externally, compare the preview with the opened project, save in Dorico, compare
again.

### CONT-6 · Member compression should be preserved
`Hypothesis` · — · fixture: — · check none · repro: pending

We always kept each member's original compression method when rewriting the archive. We have not tested
whether Dorico accepts, for example, a stored (uncompressed) `score.dtn`.

*Verify:* rewrite a fixture with `score.dtn` stored, open it in Dorico.

### CONT-7 · XML variant: `score.xml` and `scorelibrary.xml`
`Observed` (1 file) / `Hypothesis` (when Dorico writes it) · 6.1.5 · fixture: — · check `CONT-7` · repro: pending

One project in S1 (created in 2.2.20, last saved by 6.1.5, `fileVersion` 1.1412) has `score.xml` and
`scorelibrary.xml` instead of the two `.dtn` members, and `container.xml` names `score.xml`. Every other member
is as in CONT-1. The XML holds the same tree as the binary encoding:

- one element per record, named by its key, in pre-order (ENC-8 ids are document order);
- an attribute record (ENC-4) is an element without children whose text is the value (no text: `""`);
- a list record is an element with `array="true"`; with no children it is the *empty* record of ENC-4;
- a node record is an element with children and no attribute;
- `array="true"` is the only XML attribute; elements with children have no text;
- roots are `kScore` and `kScoreLibrary`, each with `fileVersion` as the first child.

Read this way (`reference/dorico_dtn.py` reads both encodings; it does not write XML), the project passes every
tree check in `experiments/run.py` (TREE-*, TIME-*, MAP-1, LAY-*, PLY-5, LIB-1, INFO-1). *Hypothesis:* Dorico
can read and write both encodings; what makes it write XML is unknown.

*Verify:* `python3 experiments/run.py --only CONT-7 FILE.dorico` on a project with `score.xml`; compare its
element tree with the record tree of the same project saved again as `.dtn`.

---

## 2. Binary encoding of `.dtn` (`ENC`)

`score.dtn` and `scorelibrary.dtn` use the same encoding.

```
offset 0   8 bytes   header
           u32       key count K
           K × cstr  key table      NUL-terminated UTF-8
           u32       value count V
           V × cstr  value table    NUL-terminated UTF-8
           u32       record count R
           R records                until end of file
```

### ENC-1 · Fixed header
`Observed` · 6.1.10–6.2.40, 300 members · read check also on `fileVersion` 1.476–1.1456 (S1, 1 854 projects) · fixture: any · check `ENC-1` · repro: pending

The first 8 bytes are always `04 00 00 00 01 00 00 00`. They contain no length or checksum. Their meaning
(possibly a format or endianness marker) is unknown.

*Verify:* read the first 8 bytes of both members.

### ENC-2 · String tables
`Confirmed` · 6.1.10–6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, 1 854 projects) · fixture: any · check `ENC-2` · repro: pending

After the header: a u32 count and that many NUL-terminated UTF-8 strings (the **key table**: element and
attribute names), then a u32 count and that many NUL-terminated strings (the **value table**). Keys are
unique. Values are deduplicated in files Dorico saved.

*Verify:* parse the tables; the record section must start exactly where they end (checked by ENC-9).

### ENC-3 · Value 0 is the empty string
`Observed` · 6.1.10–6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, 1 854 projects) · fixture: any · check `ENC-3` · repro: pending

Entry 0 of the value table is `""`. Records with no value point to it.

### ENC-4 · Record layout
`Confirmed` · 6.1.10–6.2.40, write tests 6.2.31/6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, 1 854 projects) · fixture: any · check `ENC-4` · repro: pending

After the u32 record count come the records. Each is one **type byte** followed by LEB128 fields. With `T`
the file's base type byte (ENC-5), arithmetic mod 256:

| Kind | Type byte | Fields | Meaning |
|---|---|---|---|
| attribute | `T−2` | key, value | leaf, `key = values[value]` |
| empty | `T−1` | key, z | node or list without children |
| node | `T` | key, z, n, n × child id | record with named children |
| list | `T+1` | key, z, n, n × child id | record with ordered children |

`key` indexes the key table, `value` the value table, child ids index the records (ENC-8).

*Verify:* parse a file; the parse must consume the file exactly and produce R records (ENC-9). Confirmed
because files written with this layout open in Dorico (W).

### ENC-5 · The base type byte `T` differs between members
`Observed` · 6.1.10–6.2.40, 300 members · read check also on `fileVersion` 1.476–1.1456 (S1, 1 854 projects) · fixture: any · check `ENC-5` · repro: pending

`T` is the type byte of record 0 (the root node). It differs between files and between `score.dtn` and
`scorelibrary.dtn` of the same project. 26 different values were seen for `score.dtn` saved by 6.2.31
alone. Readers must take `T` from the first record. Writers that reuse the file's own `T` produce files
Dorico accepts (W).

*Verify:* print the first record's type byte for several files.

### ENC-6 · `T ≡ 2 (mod 4)`
`Observed` (pattern) / `Hypothesis` (interpretation) · 6.1.10–6.2.40, 300 members · read check also on `fileVersion` 1.476–1.1456 (S1, 1 854 projects) · fixture: any · check `ENC-6` · repro: pending

Every `T` seen ends in binary `10` (values such as `0a`, `0e`, `16`, `3a`, `92`, `f6`). So the two low bits
of a type byte give the record kind: `00` attribute, `01` empty, `10` node, `11` list.
*Hypothesis:* the upper six bits are a per-file value with no meaning for the structure, and a reader can
decode kinds from the low two bits alone.

*Verify:* collect `T` over many files and test `T % 4 == 2`. To test the hypothesis, write a fixture with a
different `T` of the same form (for example `T + 4`) and open it in Dorico.

### ENC-7 · The `z` field is zero
`Observed` · 6.1.10–6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, 1 854 projects) · fixture: any · check `ENC-7` · repro: pending

The field after the key of empty, node and list records was 0 in every record seen. Its meaning is unknown.
Writers copy it unchanged.

### ENC-8 · Record ids are depth-first pre-order positions
`Confirmed` · 6.1.10–6.2.40, write tests 6.2.31/6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, 1 854 projects) · fixture: any · check `ENC-8` · repro: pending

A record's id is its index in the record list; the root is 0. Records are stored in depth-first pre-order:
each node is followed by its first child's whole subtree, then the second child's, and so on. Child ids
always point forward.

*Verify:* walk the tree from record 0 in pre-order and compare the visiting order with the ids (checked on
a project of 640 000 records). Confirmed because trees renumbered this way after insertions open in Dorico (ENC-10).

### ENC-9 · Byte-identical round trip
`Confirmed` · 6.1.10–6.2.40, 135 files (R1) · read check also on `fileVersion` 1.476–1.1456 (S1, 1 854 projects) · fixture: any · check `ENC-9` · repro: pending

Parsing a member and serialising it again with the same tables, `T` and records gives exactly the original
bytes. This is the first check to run on files from a new Dorico version.

*Verify:* `python3 reference/dorico_dtn.py check FILE.dorico`.

### ENC-10 · Records can be inserted and removed
`Confirmed` · write tests 6.2.31/6.2.40 · fixture: F02 · check `ENC-10` (manual step) · repro: pending

To insert or remove records: build the tree, edit it, renumber all records in pre-order and rewrite the
child id lists. Dorico opens the result. Thousands of records (notes, players, layouts) were added this way.

*Verify:* add a system break (BRK-1) to a fixture, open it in Dorico, check the log and the layout.

### ENC-11 · No value string refers to a record id
`Observed` · write tests 6.2.31/6.2.40 · fixture: — · check none · repro: pending

Renumbering records (ENC-10) has broken nothing we tested, so no value we touched stores a record id. This
is not proven for every structure in the format.

### ENC-12 · New strings can be appended to the tables
`Confirmed` · write tests 6.2.31/6.2.40 · fixture: F02 · check `ENC-12` (manual step) · repro: pending

New keys and values appended to the end of their tables are accepted. Existing indexes do not change.

*Verify:* set a player name to a new unique string, which appends a value, then open the file in Dorico.


### ENC-13 · Empty records are empty lists
`Hypothesis` · 6.1.5 (XML), 6.2.40 · fixture: F02, F08 · check none · repro: pending

In the XML variant (CONT-7) an empty element is either a list (`array="true"`) or an attribute with the value
`""`; there is no empty node. Every key that has an *empty* record (ENC-4) in F02 or F08 and also occurs in the
XML project occurs there as an empty `array="true"` element (37 of 41 keys in F02, 38 of 43 in F08; the rest do
not occur in that project). *Hypothesis:* an *empty* record is always an empty list, so a writer that adds
children to it turns it into a list (TREE-1), never into a node.

*Verify:* save one project in both encodings and compare the kinds record by record.
---

## 3. Conventions in the tree (`TREE`)

### TREE-1 · Arrays
`Observed` · 6.1.10–6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: any · check `TREE-1` · repro: pending

A collection is usually a node holding one list called `array`, whose children are the items:
`kScore/scorePlayers/array/scorePlayer`, `kScore/flows/array/flow`, `kScore/layouts/array/layout`.
An empty collection is an *empty* record (ENC-4); it must become a list before children are added.

### TREE-2 · All values are strings
`Observed` · 6.1.10–6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: any · check `TREE-2` · repro: pending

Forms seen: integers (`"52"`, `"-1"`), booleans (`"true"`, `"false"`), enum names (`"kSystemBreak"`),
rationals (`"8"`, `"1/2"`, `"329/2"`), comma-separated id lists (`"0,2,3,5,9"`), and typed values in
property tables: `string: "kAccent"`, `int: 78`, `double: 0.5`, `bool: true`, `null: `,
`list: {string: "1"}`, `steamVariantList:list: {int: 44}, {int: 0}, {bool: false}`.

### TREE-3 · Property tables; local and global properties
`Observed` (structure) / `Confirmed` (meaning of `context`) · 6.1.10–6.2.40; context 6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: F08 · check `TREE-3` · repro: yes

Many objects have `propertyTable/entries` (a list, or an empty record when nothing is overridden). Each
`entry` has `propertyType` (for example `kNoteSpelling`, `kCueOctaveShift`) and a typed `value`
(TREE-2). Entries set in the Properties panel have a `context` with `layoutIDWithFrameChainID`,
`blockInstanceID`, `propertyOffset` and `assignedStaveType`:

- set **globally**: `layoutIDWithFrameChainID = steamVariantList:list: {int: -1}, {int: -1}, {bool: false}`;
- set **locally** in one layout: `{int: <layoutID>}, {int: 0}, {bool: false}`.

Evidence (6.2.40, F08): Erase background on all chord symbols, once globally and once locally in the
Double Bass part layout (layoutID 2), through the Properties panel; the saved files show exactly these
contexts. The global setting produced two entries per chord symbol (`propertyOffset` `"2:0:0:0"` and
`"2:2:0:0"`), the local one a single entry (`"2:2:0:0"`). *Observed (corpus K):* `propertyOffset` is `"2:<staveID>:0:0"`: one entry per staff that showed the
chord symbols when the property was set (a global Erase background in a project with five chord-showing
staves has five entries).

*Observed (Sweep C1, 6.2.40):* some editing commands write their property locally to the layout they run in
by default, with `{int: 0}, {int: -1}, {bool: false}` (layout 0, frame chain -1): accidental visibility,
forced stem direction (`Edit.FlipItem`) and a forced centred beam; the stem direction entry also names the
note's `blockInstanceID` instead of `-1`. Others write globally (`{int: -1}, {int: -1}`). See CMD-2.

*Verify:* repeat on F08 with `dorico-bridge learn begin/end`, or `dorico-bridge live chords-erase-background
global` and `... local "Double Bass"` on copies, then read the entries (`check TREE-3`).

### TREE-4 · `idGenerators` hold the next free id of each kind
`Observed` · 6.1.10–6.2.40 · fixture: any · check `TREE-4` · repro: pending

`kScore/idGenerators` has one attribute per kind: `instrument`, `player`, `playerGroups`, `layout`, `flow`,
`event`, `eventStream`, `blockInstance`, `block`, `stave`, `frameChain`, `page`, `textFlow`, `eventGroup`,
`doodle`, `doodleGroup`. In every file Dorico saved, each counter is greater than the largest id of its kind
(`eventID` for `event`, `streamID` for `eventStream`, and so on).

Evidence: in R1 the check passed on 95 files and failed on 40. All 40 are intermediate revisions written by
our own tools before they raised the counters (the bug that led to TREE-5); the current revision of every
piece passes. In S1 the check passed on all 1 854 projects (`fileVersion` 1.476–1.1456).

*Verify:* compare each counter with the maximum of the matching id attribute.

### TREE-5 · Counters that are too low lead to reused ids
`Hypothesis` · — · fixture: F02 · check `TREE-5` (manual step) · repro: pending

Dorico opens files whose counters are lower than ids already in use (seen in W, before writers raised
them). *Hypothesis:* the next object created in Dorico then reuses an existing id. Writers must set each
counter to at least the largest id + 1.

*Verify:* lower `idGenerators/event` in a fixture below the largest `eventID`, open it, input one note,
save, and look for duplicate `eventID`s.

### TREE-6 · Element ids are per table
`Observed` · 6.1.10–6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: F04 · check `TREE-6` · repro: pending

`elementID`s in `flow/elementTables` are numbered within each table and have no counter in
`idGenerators`. Writers use the table's largest id + 1.

### TREE-7 · `fileVersion` per Dorico version
`Observed` · see table · fixture: any · check `TREE-7` · repro: pending

`kScore/fileVersion`:

| Saved by | `fileVersion` |
|---|---|
| 6.0.22 | `1.1392` |
| 6.1.0 | `1.1416` |
| 6.1.5 | `1.1412` (CONT-7) |
| 6.1.10 | `1.1417` |
| 6.2.0 | `1.1444` (S2) |
| 6.2.10 | `1.1449` |
| 6.2.20 | `1.1450` |
| 6.2.30, 6.2.31 | `1.1452` |
| 6.2.40 | `1.1456` |

Older files record no Dorico version (CONT-3). `fileVersion` values seen in them (S1): 1.476, 1.982, 1.1059,
1.1070, 1.1096, 1.1243, 1.1283, 1.1285, 1.1294, 1.1296, 1.1298, 1.1299, 1.1300, 1.1301. New tree paths appear
with new values: `experiments/survey.py` lists the paths added in each `fileVersion` (S1: 1 160 in 1.982,
281 in 1.1392).

*Verify:* read `kScore/fileVersion` and `lastSavedVersion` (CONT-3).

---

## 4. Top-level map of `score.dtn` (`MAP`)

### MAP-1 · Children of `kScore`
`Observed` · 6.1.10–6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: any · check `MAP-1` · repro: pending

```
kScore
├── fileVersion                  TREE-7
├── instrumentScoreOrderEntityID optional (393 of 2 052 projects in S1, fileVersion 1.1059 on)
├── layoutSortOrder              from fileVersion 1.1059 (S1)
├── idGenerators                 TREE-4
├── info, scoreOptions
├── library                      embedded library entities (LIB-2)
├── scorePlayers/array/scorePlayer          PLY-*
├── scorePlayerGroups/array/scorePlayerGroup   name, groupID, playerIDs, insertionIndex
├── flows/array/flow                        flowID, flowName, flowPlayers, elementTables, notationOptions,
│                                           blocks, blockInstances, eventStreams, flowInfo, …
├── textFlows
├── layouts/array/layout                    LAY-*
├── playModeData                            playback (endpoints, tracks, mixer channels)
└── playModeDataExtra (from 1.1059), printingModeData, cycleLocators (from 1.1392 = 6.0.22)
```

Names and the `fileVersion` range in which each was seen: [`docs/catalogue.md`](docs/catalogue.md) (CAT-1).

---

## 5. Time, streams and events (`TIME`)

### TIME-1 · Positions are quarter notes from the start of the flow
`Confirmed` · write tests 6.2.31/6.2.40 · fixture: F02, F05 · check `TIME-1` · repro: pending

Positions and durations are rationals in quarter notes, counted from the start of the flow. A 4/4 bar
is 4, a 6/8 bar is 3. Bar numbers are not stored; they follow from the time signatures (BAR-1) and
bar-number changes (BAR-2).

*Verify:* in F05, compute the position of a bar from its time signatures and compare it with the
position of the rehearsal mark placed there. Confirmed because events written at computed positions
(breaks, cues, notes) appeared in the predicted bars (W).

### TIME-2 · Stream types
`Observed` (catalogue) / `Confirmed` (marked rows) · 6.1.10–6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: F02, F05, F06 · check `TIME-2` · repro: pending

`flow/eventStreams/array/eventStream` has `streamID`, `eventStreamType`, `blockInstanceIDs`.

| `eventStreamType` | Holds |
|---|---|
| `kGlobalTimebaseStream` | one per flow: bar divisions, rehearsal marks*, system and frame breaks*, chord symbols, key changes, tempo |
| `kPlayerStream` | one per player |
| `kInstrumentStaveStream` | one per staff: cues*, dynamics, slash regions, harp pedals |
| `kVoiceStream` | one per voice: notes*, rests, lyrics*, slurs, tuplets*, playing techniques*, glissandi, trills |
| `kAutomationStream` | Play-mode automation lanes (observed empty in projects saved by 6.2.40; present from `fileVersion` 1.1243 on, absent in older files, S1) |

\* Confirmed by writing that event type into that stream (W).

### TIME-3 · Blocks and block instances
`Observed` · 6.1.10–6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: F02 · check `TIME-3` · repro: pending

A stream holds block instances (`blockInstances/array/blockInstance`: `blockInstanceID`, `blockID`,
`streamID`, `position`). Each places a block (`blocks/array/block`: `blockID`, `parentEventStreamType`,
`events`). An event's flow position is `instance.position + event.position`. In every file seen, each
stream had exactly one instance at position 0. Files with several instances per stream were not seen: not in
S1 and S2 either (2 093 projects, 39 of them with 2 to 15 flows; the check `TIME-3` passed on all).

### TIME-4 · Staff and voice streams are mapped in `flowPlayers`
`Confirmed` · write tests 6.2.31/6.2.40 · fixture: F06 · check `TIME-4` · repro: pending

```
flow/flowPlayers/array/flowPlayer
  playerID, eventStreamID                          (player stream)
  flowPlayerInstruments/flowPlayerInstrument
    instrumentID
    staveStreamInfos/staveStreamInfo   staveStreamID, instrumentID, nthStaveInInstrument, staveID, ossia, divisiIndex, extraStaveIndex
    voiceStreamInfos/voiceStreamInfo   voiceStreamID, instrumentID, defaultLogicalStaveID (= staveID), voiceDirection, slashType
```

*Verify:* events written into the stream found this way appear on the expected staff (W: cues into the
first staff of each player, drum notes into each kit piece's voice).

### TIME-5 · Common event fields
`Observed` · 6.1.10–6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: F02 · check `TIME-5` · repro: pending

Every event starts with `eventID`, `position`, `secondaryPosition`, `duration`, `secondaryEndOffset`,
`propertyTable`, followed by type-specific fields.

### TIME-6 · Events are sorted by position
`Observed` · 6.1.10–6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: F02 · check `TIME-6` · repro: pending

`events` lists in files Dorico saved are sorted by position. Writers keep them sorted. Whether Dorico
needs this has not been tested.

---

## 6. Notes, rests, tuplets and articulations (`NOTE`, `ART`)

### NOTE-1 · Pitch is a MIDI note number at concert pitch
`Confirmed` (MIDI semitones) / `Observed` (concert pitch) · 6.2.40 · fixture: F02, F03 · check `NOTE-1` · repro: pending

`NoteEventDefinition/pitch` is a MIDI note number (60 = middle C). Transposing a whole 41-player
project down a minor third with *Write › Transpose* lowered every `pitch` of all 38 pitched instruments,
transposing ones included, by exactly 3, and changed `kNoteSpelling` down a third (G→E, F→D); kit notes
were unchanged (6.2.40, 3 December 2026). For transposing instruments the stored pitch is the sounding
(concert) pitch: B♭ clarinet notes are stored a major second below their written pitch (Observed).

*Verify:* F03 contains a B♭ clarinet with written D5; the stored pitch must be 72 (C5).

### NOTE-2 · Spelling is a property
`Observed` · 6.1.10–6.2.40 · fixture: F02 · check `NOTE-2` · repro: pending

The note name is stored as `kNoteSpelling` in the note's property table (`string: "F"`). Other note
properties seen: `kNoteAccidentalVisibility(_v3)`, `kNoteheadSetOverride`, `kArticulationForce`,
`kEventPlayingTechnique`, `kNoteForcedVoiceDirection`, `kNoteOrRestEndsVoice`. CMD-2 lists the note properties
that editing commands write, with their values. Commands that change a pitch (`NoteEdit.PitchUp`, `...Down`,
`...Chromatic`) or respell a note (`NoteEdit.RespellUsingNoteNameAbove`/`Below`) rewrite `kNoteSpelling` to the
new letter; a chromatic step up from C writes pitch 61 with spelling `"D"` (D♭) (Sweep C1).

### NOTE-3 · Durations are sounding values; notation is computed
`Confirmed` · write tests 6.2.40 · fixture: F02 · check `NOTE-3` (manual step) · repro: pending

`duration` is the note's length in quarters. The file stores no ties for split notes, dots or beams;
Dorico notates the duration itself (a quarter starting off the beat may be drawn as two tied eighths).

*Verify:* write a note of duration 1 at position 1/2 into a fixture and look at the result.

### NOTE-4 · Tuplets
`Confirmed` · write tests 6.2.40 · fixture: F07 · check `NOTE-4` · repro: pending

A `TupletEventDefinition` in the same voice (position, duration = span) with
`tupletDefinition = steamVariantList:list: {int: 3}, {int: 2}, {list: {int: 7}, {int: 0}}, {bool: true}`
makes Dorico notate the notes in its span as a 3:2 tuplet (here eighths). The notes keep their real
positions and durations (`46/3`, `1/3`).

### NOTE-5 · Note playback velocity override
`Confirmed` · 6.2.40 · fixture: F02 · check `NOTE-5` · repro: pending

A per-note MIDI playback velocity override is stored as an entry in the note's `propertyTable/entries`
with `propertyType = kNoteVelocity` and `value = int: <1..127>`, with no `context` child. Notes without
an override omit the entry. Dorico wrote these entries itself when two notes of a copy of
`F02-flute.dorico` were set to 40 and 120 in the Key Editor's velocity lane (tree diff against the
original). *Confirmed:* the copy written by `experiments/run.py --write --only NOTE-5` opened without errors
in `application.log`, and its MIDI export (File › Export › MIDI, logged as
`File.Export?FilterID=MIDIFileExportFilter`) plays the first two notes with velocities 40 and 120 and the
others with the default 100.

*Verify:* run `experiments/run.py --write out --only NOTE-5 fixtures/F02-flute.dorico`, open the written
copy in Dorico, and check in the Key Editor velocity lane that the first two notes show velocities 40
and 120 with no errors in `application.log`.


### NOTE-6 · Cross-staff notes: `logicalStaveIDOverride`
`Confirmed` · `fileVersion` 1.476–1.1456 (S1, S2); experiments 6.2.40 · fixture: F09 · check `NOTE-6` · repro: yes

Every `NoteEventDefinition` has `logicalStaveIDOverride` (all 2 073 projects with notes in S1, S2 and corpus K;
`RestEventDefinition` has it too). `-1` means the note is on its voice's own staff
(`voiceStreamInfo/defaultLogicalStaveID`, TIME-4). Any other value is the `staveID` (`staveStreamInfo/staveID`)
of the staff the note is drawn on: Dorico's cross-staff notation (*Edit › Staff › Cross to Staff Above/Below*,
macOS Cmd+Shift+↑/↓, Windows Ctrl+Shift+↑/↓; *Reset to Original Staff* removes it). The note stays in its
voice stream; pitch and duration do not change.

*Confirmed* (6.2.40, 4 December 2026): in a copy of F08, *Cross to Staff Below* on the bottom notes of the two
piano chords changed exactly two records, `logicalStaveIDOverride` `-1 → 1` on those notes (`1` = the piano's
lower staff); this is F09. Crossing *all* notes of F09 (`Edit.SelectAll`, then `Edit.CrossStaffBelow`, 5 December
2026) also made Dorico add two bar rests (`BarRestEventDefinition`) to an empty block of another stream; why was
not examined. The reverse experiment, `experiments/run.py --write --only NOTE-6` on F08 (sets the
E4 of the first chord to the lower staff with the reference writer), opened without log errors and the
exported PDF shows that E4 on the lower staff while C4 and G4 stay on the upper staff.

*Observed* (S1, S2): the value is `-1` for almost every note; otherwise, in practice, another staff of the same
instrument (two-staff pianos, harps, celestas; a three-staff organ: 70 of 3 676 notes, all between the two
manual staves, none to or from the pedal staff). Rare: the voice's own staff (20 notes in one project) and a
staff of another instrument of the same work (one note in a piano duet).

*Verify:* `python3 experiments/run.py --only NOTE-6 fixtures/F09-cross-staff.dorico` reports 2 notes on
another staff; `reference/dtndiff.py fixtures/F08-chords.dorico fixtures/F09-cross-staff.dorico` shows the two
overrides.

### ART-1 · Note articulations as property overrides
`Observed` · `fileVersion` 1.476–1.1456 (S1, S2 and corpus) · fixture: — · check `ART-1` · repro: pending

Articulations on a note are stored as `entry` records inside `NoteEventDefinition/propertyTable/entries`
(TREE-3):
- Duration articulations: `propertyType = "kArticulationDuration"` (`value = string: "kStaccato"`, `"kTenuto"`,
  `"kStaccatissimo"`, `"kStaccatoTenuto"`).
- Force articulations: `propertyType = "kArticulationForce"` (`value = string: "kAccent"`, `"kMarcato"`).
- Jazz articulations: `propertyType = "kNoteOutwardJazzArticulationType"` (`"kFallBend"`, `"kFallSmooth"`,
  `"kDoitBend"`, `"kDoitSmooth"`) and `kNoteInwardJazzArticulationType` (`"kScoop"`, `"kLift"`, `"kPlopSmooth"`).

*Verify:* `python3 experiments/run.py --only ART-1 FILE` checks that every articulation `entry` on
`NoteEventDefinition` has a `string: "k..."` value.

---

## 7. Lyrics (`LYR`)

### LYR-1 · Lyric event and element
`Confirmed` · write tests 6.2.31 · fixture: F04 · check `LYR-1` · repro: pending

A `LyricEventDefinition` in a voice stream (`position`, `duration`, `lyricElementID`) points at a
`LyricElementDefinition` in `flow/elementTables/…/LyricElementTableDefinition/array`. The element has
`elementID`, `referencingEventIDs`, `text`, `syllableType` (`kWholeWord`, `kStart`, `kMiddle`, `kEnd`),
`lineLocation`, `lineType`, `lineNumber` and `richText/paragraphs/paragraph/fragments/fragment/content`.

### LYR-2 · Event duration greater than 0 means a melisma
`Confirmed` · write tests 6.2.31 · fixture: F04 · check `LYR-2` · repro: pending

A lyric event with `duration` > 0 is held over the following notes: Dorico aligns it as a melisma and may
draw an extender line. Setting `duration` to 0 on a one-note syllable aligned it with other voices whose
syllables had duration 0.

### LYR-3 · `text` and `richText` hold the same text
`Hypothesis` · — · fixture: F04 · check `LYR-3` · repro: pending

Both fields hold the syllable. We changed both together. Which one Dorico displays when they differ has not
been tested.

*Verify:* change only `richText…/content` in F04 and see what is shown.

### LYR-4 · Underscore is an elision
`Observed` · 6.2.31 · fixture: F04 · check none · repro: pending

An underscore in the text (`z_sma`) is drawn as an elision slur.

---

## 8. Time-base events and staff signatures (`BAR`, `MARK`, `BRK`, `KEY`, `TEMPO`, `CLEF`)

### BAR-1 · Bar divisions pair an event with an element
`Confirmed` · write tests 6.2.31 · fixture: F05 · check `BAR-1` · repro: pending

`BarDivisionEventDefinition` (`position`, `barDivisionElementID`) points at a
`BarDivisionElementDefinition` (`elementID`, `referencingEventIDs`) in the BarDivision element table. Its
`barDivisionData` holds `timeSignature/…` (numerator, denominator) and `barlineChangeIfAny/type`
(`kNormal`, `kDouble`, `kFinal`, `kStartRepeat`, `kEndRepeat`, `kEndAndStartRepeat`, `kDashed`, `kTriple`, …).
`propertyTable` may hide the time signature (`kTimeSignatureHide`). A barline was added by cloning an element
and an event and linking them both ways.

*Round trip (11.12.2026, fixture F10):* `kDouble`, `kThick` and `kFinal` written at bars 2, 3 and 4 (the bar's own
division reused, or the element in force cloned with a hidden time signature; dorico-bridge `edit.set_barline`)
were still there after Dorico opened and saved the copy (`dorico-bridge roundtrip`, plan
`data/plans/roundtrip-marks-barlines.json`).

### BAR-2 · Bar-number changes
`Confirmed` (reading) · 6.2.31/6.2.40 · fixture: F05 · check `BAR-2` · repro: pending

`barDivisionData/barNumberChangeIfAny` holds `type` (`kRestartSequence`), `sequence`
(`kUsePrimarySequence`, `kUseSubordinateSequence`) and the new number. Bar labels computed from these
fields (including subordinate labels such as `0a`) matched the numbers in Dorico's PDFs.

### MARK-1 · Rehearsal marks
`Confirmed` · write tests 6.2.31 · fixture: F05 · check `MARK-1` · repro: pending

`RehearsalMarkEventDefinition` (`position`, `data/customSuffix`, for example `": INTRO"`). The letter or
number is not stored; Dorico computes it. Changing `customSuffix` changed the printed suffix.

*Round trip (11.12.2026, fixture F10):* new marks (a new event with `customSuffix` `": VERSE 1"` and
`": CHORUS 1"`; dorico-bridge `edit.add_rehearsal_mark`) at bars 2 and 3 were kept when Dorico opened and saved
the copy (`dorico-bridge roundtrip`).

### BRK-1 · Breaks belong to one layout
`Confirmed` · write tests 6.2.31/6.2.40 · fixture: F05 · check `BRK-1` · repro: pending

`BreakEventDefinition` in the time-base stream: `position`, `breakType` (`kSystemBreak`, `kFrameBreak`),
`layoutIDWithFrameChainID = steamVariantList:list: {int: <layoutID>}, {int: 0}, {bool: false}`, and a
`propertyTable`. A break written for one layout appears only in that layout. A cloned layout does not
inherit the original's breaks.

Setting *Wait for next system break* adds an entry to `propertyTable/entries`: `propertyType =
"kWaitForSystemBreak"`, `value = "null: "`, and `context` with the same `layoutIDWithFrameChainID`,
`blockInstanceID = "-1"` and `propertyOffset = ""`. *Verified (6.2.40):* writing a `kSystemBreak` with
`kWaitForSystemBreak` followed by a closing `kSystemBreak` or `kFrameBreak` kept irregular 5- and 6-bar
phrases on a single system in Dorico's exported PDFs, with no errors in `application.log`.

### KEY-1 · Key signatures (`TonalityDivision`)
`Observed` · `fileVersion` 1.476–1.1456 (S1, S2 and corpus) · fixture: F02, F08, F09, F10 (the default key only) · check `KEY-1` · repro: pending

A key signature is stored as a `TonalityDivisionEventDefinition` (`position`, `tonalityDivisionElementID`)
in `kGlobalTimebaseStream` (or in `kInstrumentStaveStream` for local instrument key signatures), pointing to a
`TonalityDivisionElementDefinition` (`elementID`) in `flow/elementTables/…/TonalityDivisionElementTableDefinition/array`.
Its `tonalityDivisionData/keySignature` holds `root` (`tonalityType`: `kKeySigMajor`, `kKeySigMinor`,
`kKeySigCustom`, `kKeySigAtonal`; inner `root` with `noteName` and `accidentalID`) and `accidentals` (list of
`accidental/noteNameAndAccidental` entries or empty).

*Verify:* `python3 experiments/run.py --only KEY-1 FILE` resolves every `tonalityDivisionElementID` to a
`TonalityDivisionElementDefinition` with `tonalityDivisionData/keySignature/root`.

### TEMPO-1 · Immediate and gradual tempo events
`Observed` · `fileVersion` 1.476–1.1456 (S1, S2 and corpus) · fixture: — · check `TEMPO-1` · repro: pending

Tempo changes live in `kGlobalTimebaseStream`:
- `ImmediateTempoChangeEventDefinition` (`position`, `duration = 0`) has a `data` node with `type` (`kAbsolute`,
  `kRelative`, `kReset`, `kEquation`), `presetID`, `text`, and (when `absoluteTempo` is present) `tempoValue`
  and `beatUnits` (`steamVariantList:list: {list: {int: unit}, {int: dots}}`).
- *Hypothesis:* `tempoValue` is microseconds per beat (`BPM ≈ 60 000 000 / tempoValue`): the values in 25 real
  projects (300 000–810 810, all with `unit` 8) give 74–200 BPM. Only `unit` 8 has been seen there; reading it as
  a quarter note, and the meaning of other values, needs a file with a known tempo in another beat unit.
- `GradualTempoChangeEventDefinition` (`position`, `duration` > 0) has `data` with `presetID`, `text`, and
  `finalTempoPercent`.

*Verify:* `python3 experiments/run.py --only TEMPO-1 FILE` checks `data` fields on tempo events.

### CLEF-1 · Clef changes in staff streams
`Observed` · `fileVersion` 1.476–1.1456 (S1, S2 and corpus) · fixture: — · check `CLEF-1` · repro: pending

Clefs live as `ClefEventDefinition` records (`position`, `forceAfterGraceNotes`) in `kInstrumentStaveStream`
blocks, with an `entityIDs` child holding `idForTransposingLayouts` (for example `clef.treble`, `clef.bass`,
`clef.alto`) and optionally `idForNonTransposingLayouts`.

*Verify:* `python3 experiments/run.py --only CLEF-1 FILE` checks `entityIDs/idForTransposingLayouts` on every
`ClefEventDefinition`.

### REP-1 · Repeat markers and repeat endings
`Observed` · `fileVersion` 1.476–1.1456 (corpus) · fixture: — · check `REP-1` · repro: pending

Form jumps and volta brackets live in `kGlobalTimebaseStream`:
- `RepeatMarkerEventDefinition` (`position`, `duration = 0`) carries either a section marker attribute
  `sectionType` (`kFine`, `kCoda`, `kSegno`) or a `jumpTypeAndQualification` child (`jumpType`: `kDalSegno`,
  `kDaCapo`, `kToCoda`, …; `jumpQualification`: `kEndOfFlow`, …).
- `RepeatEndingLineEventDefinition` (`position`, `duration`) marks a first/second-ending bracket span in
  quarter notes; repeat barlines (`kStartRepeat`, `kEndRepeat`, `kEndAndStartRepeat`) live in `BAR-1`.

*Verify:* `python3 experiments/run.py --only REP-1 FILE` checks `sectionType` or `jumpTypeAndQualification` on
`RepeatMarkerEventDefinition` and positive durations on `RepeatEndingLineEventDefinition`.

### PAUSE-1 · Fermatas, breath marks and caesuras (`PauseEventDefinition`)
`Observed` · `fileVersion` 1.476–1.1456 (corpus) · fixture: — · check `PAUSE-1` · repro: pending

`PauseEventDefinition` appears in `kGlobalTimebaseStream` (system-wide fermatas and caesuras) and in
`kInstrumentStaveStream` (staff-level breath marks). Its `pauseData` child holds `pauseType` (`kFermata`,
`kBreathMark`, `kCaesura`) together with subtype attributes such as `fermataDuration` (`kNormal`, `kLong`,
`kShort`, `kLongHenze`, `kVeryLong`), `breathMarkAppearance` (`kComma`, `kUpBow`, `kTick`), or
`caesuraAppearance` (`kNormal`, …).

*Verify:* `python3 experiments/run.py --only PAUSE-1 FILE` checks `pauseData/pauseType` on every
`PauseEventDefinition`.

### OTT-1 · Octave lines (`OttavaLineEventDefinition`)
`Observed` · `fileVersion` 1.476–1.1456 (corpus) · fixture: — · check `OTT-1` · repro: pending

`OttavaLineEventDefinition` (`position`, `duration`, `entityID`, `logicalStaveIDOverride`) lives in
`kInstrumentStaveStream` blocks. Observed `entityID` values are `line.ottava.up.8`, `line.ottava.down.8`,
`line.ottava.up.15`, and `line.ottava.down.15`. Notes within the span still store concert pitch (`NOTE-1`).

*Verify:* `python3 experiments/run.py --only OTT-1 FILE` checks `entityID` and `duration` on every
`OttavaLineEventDefinition`.

### PED-1 · Pedal lines (`PedalLineEventDefinition`)
`Observed` · `fileVersion` 1.476–1.1456 (corpus) · fixture: — · check `PED-1` · repro: pending

`PedalLineEventDefinition` (`position`, `duration`, `pedalLineType`, e.g. `kSustainPedal`) lives in
`kInstrumentStaveStream` blocks.

*Verify:* `python3 experiments/run.py --only PED-1 FILE` checks `pedalLineType` on every
`PedalLineEventDefinition`.

---

## 9. Cues (`CUE`)

### CUE-1 · Cue events live in the destination staff stream
`Confirmed` · write tests 6.2.31/6.2.40 · fixture: F06 · check `CUE-1` · repro: pending

`CueEventDefinition` (`position`, `duration`) in the `kInstrumentStaveStream` of the staff that shows the
cue, with `kCuedStave` (`int: <staveID of the source staff>`) in its property table.

### CUE-2 · Octave and stem direction
`Confirmed` · write tests 6.2.40 · fixture: F06 · check `CUE-2` · repro: pending

`kCueOctaveShift` (`int: -1` = one octave lower) and `kCueVoiceDirection` (`string: "kForceStemsDown"` or
`"kForceStemsUp"`) change the cue as named. Other cue properties seen: `kCueAlternativeStartText`,
`kCueShowOctaveTransposition`, `kCueTransposingLayoutClef`, `kCueConcertLayoutClef`.

### CUE-3 · Cue visibility is a layout option
`Observed` · 6.2.31 · fixture: F06 · check `CUE-3` · repro: pending

`layoutOptions/cueLayoutOptions/showCues`.

---

## 10. Playing techniques (`PT`)

### PT-1 · Technique glyph events
`Confirmed` · write tests 6.2.40 · fixture: F07 · check `PT-1` · repro: pending

`PlayingTechniqueEventDefinition` (`position`, `duration`, `appearanceEntityID` such as
`pta.unpitchedOpen`, `appearanceType` `kGlyph`, `data` `""`) in a voice stream draws the technique's sign at
that position: `pta.unpitchedOpen` drew the "o" above an open hi-hat note.

### PT-2 · `kEventPlayingTechnique` on a note selects the percussion notehead
`Observed` · 6.2.40 · fixture: F07 · check `PT-2` · repro: pending

A note property `kEventPlayingTechnique` (`string: "pt.open2"`) chooses the technique's notehead from the
kit's percussion data and does not draw a sign. With `pt.open2` on a hi-hat the result was a normal black
notehead in our kit. It is independent of PT-1.

---

## 11. Players, instruments and kits (`PLY`, `KIT`)

### PLY-1 · `automaticBaseName`
`Confirmed` · write tests 6.2.31 · fixture: F07 · check `PLY-1` (manual step) · repro: pending

With `automaticBaseName = "true"`, Dorico renames players automatically: adding a second drum-set player
renamed the first one from "Drum Set" to "Drum Set 1", together with its part layout. Setting it to
`"false"` kept the name.

### PLY-2 · Chord-symbol visibility per player
`Confirmed` · write tests 6.2.31 · fixture: F08 · check `PLY-2` · repro: pending

`scorePlayer/chordSymbolPlayerInstrumentVisibility`: `kShowIfPlayerHasRhythmSectionInstrument` (default),
`kShowForAllInstruments`, `kDoNotShowForAnyInstruments`. With the default, a double bass player shows chord
symbols (Dorico counts it as a rhythm-section instrument). `chordSymbolPlayerLayoutVisibility`:
`kShowInFullScoreAndParts`, `kShowInFullScoreOnly`, `kShowInPartsOnly` (Observed).

### PLY-3 · Instrument entity and names
`Observed` / `Hypothesis` (aliases) · 6.1.10–6.2.40 · fixture: F02 · check `PLY-3` · repro: pending

`instrument/entityID` names a library instrument (`instrument.strings.contrabass`). `nameData` and
`formattedNameData` hold the displayed names. *Hypothesis:* alias entities
(`instrument.strings.contrabass.alias.contrabass`) differ only in the default name.

### PLY-4 · Written range data
`Observed` · 6.1.10–6.2.40 · fixture: F03 · check `PLY-4` · repro: pending

Instruments carry `standardRange` and `advancedRange` at concert pitch (B♭ clarinet: D3–F6 advanced) and a
transposition interval whose diatonic number counts like interval names (2 = second, 5 = fifth,
8 = octave).

### PLY-5 · Vertical score order lives in `scorePlayerGroups`
`Confirmed` · 6.1.10–6.2.40; write tests 6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: F08 · check `PLY-5` · repro: yes

`kScore/scorePlayerGroups/array/scorePlayerGroup` stores the Setup-mode player list and controls the vertical
stave order of any layout whose `useCustomPlayerOrder` is `"false"` (including the Full Score). The ungrouped
root group has `groupID = "-1"`, `insertionIndex = "0"`, and a comma-separated `playerIDs` attribute (e.g.
`"0,2,1"`). Named player groups (such as a vocal group with `groupID = "1"`) carry their own comma-separated
`playerIDs` and a 0-based `insertionIndex` giving the position in the `groupID = "-1"` list at which the group
is inserted. Reordering `Full score`'s `layoutPlayers/array` alone does not change stave order in exported
PDFs while `useCustomPlayerOrder` is `"false"`; reordering `scorePlayerGroup/playerIDs` (and updating each
named group's `insertionIndex`) immediately reorders the staves in Dorico's exported Full Score PDF, with no
errors in `application.log` (6.2.40).

Moving players with Setup-mode commands, and player groups: CMD-6.

*Verify:* run `experiments/run.py --write out --only PLY-5 fixtures/F08-chords.dorico`, open the written copy
in Dorico, and check that the Full Score staves appear in reversed order (`Double Bass`, `Violin`, `Piano`)
with no errors in `application.log`.

### KIT-1 · Kit notes are in each piece's voice stream with pitch 71
`Confirmed` · write tests 6.2.40 · fixture: F07 · check `KIT-1` · repro: pending

A drum-set player has one instrument with `percussionKit` plus one instrument per piece. The kit records
each piece's `instrumentEntityID`, `stavePosition`, `destinationVoiceDirection` and notehead set. Notes are
`NoteEventDefinition`s with `pitch` 71 and spelling `B` in the piece's own voice stream; the staff
position comes from the kit. Notes written this way for kick, snare, toms and cymbals appeared on the
kit's lines. The kit's own voice streams were empty.

### KIT-2 · Drum MIDI map
`Observed` · 6.2.40 · fixture: F07 · check `KIT-2` · repro: pending

`drumKitNoteMapDefinitions` (library) maps MIDI note numbers to piece and technique, for example
hi-hat + `pt.open2` = 46.

---

## 12. Layouts (`LAY`)

### LAY-1 · Layout records
`Observed` · 6.1.10–6.2.40 · fixture: F02 · check `LAY-1` · repro: pending

`layouts/array/layout`: `layoutID`, `layoutName`, `layoutType` (`kFullScoreLayout`, `kPartLayout`,
`kCustomScoreLayout`; no other value in S1), `layoutNumber`, `flowIDs`,
`layoutPlayers/array/LayoutPlayerDefinition/playerID` and `layoutOptions` (the Layout Options dialog:
`flowHeadingBehaviour`, casting off, `cueLayoutOptions`, `customPlayerOrder`, `staffLabelLayoutOptions`,
frame chains and page templates). Enum options are stored by name (`kAlwaysInsertHeadings`).

### LAY-2 · A part layout can be cloned for a new player
`Confirmed` · write tests 6.2.31 · fixture: F06 · check `LAY-2` (manual step) · repro: pending

Cloning a part layout, giving it a new `layoutID` and `layoutName`, and pointing its
`LayoutPlayerDefinition` at another player produced a working part layout.

### LAY-3 · Layout Options are stored per layout, by option name
`Confirmed` · 6.1.10–6.2.40; write test 6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: F02 · check `LAY-3` · repro: pending

Every `layout/layoutOptions` holds the whole Layout Options dialog for that layout, grouped as in the dialog:
`barNumberLayoutOptions` (`barNumberFrequency` `kEverySystem` | `kEveryBar` | `kEveryNBars` with
`barNumberInterval`, `barNumberPlacement`, `barNumberEnclosureType`, ...), `pageSizeAndMarginOptions`,
`pageNumberOptions`, `barlineLayoutOptions`, `staffLabelLayoutOptions`, `verticalStaveGapOptions`,
`verticalJustificationOptions` (`justificationThreshold`, `staveGapJustificationThreshold`: thresholds for
vertical justification; their unit is not verified yet), plus single
values such as `defaultSpaceSize` and `pagePairSetEntityID`. Defaults for new layouts are in
`scoreOptions/defaultLayoutOptionsMap`. *Verified:* changing `barNumberFrequency` of F02's full score from
`kEverySystem` to `kEveryBar` in the file made Dorico show the bar number of bar 2 in the exported PDF, with
no errors in `application.log`.

### LAY-4 · Page size in points
`Confirmed` · write test 6.2.40 · fixture: F02 · check `LAY-3` · repro: pending

`pageSizeAndMarginOptions/pageWidth` and `pageHeight` are PostScript points, rounded down by Dorico for its
presets (A4 = 594 × 841, A3 = 841 × 1189; the exported PDFs are 595 × 842 and 842 × 1191). Setting
612 × 792 in the file produced a 612 × 792 pt (Letter) PDF. Landscape is width > height.

### LAY-5 · Page templates hold text frames with tokens
`Observed` · 6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: F02 · check `LAY-5` · repro: pending

`layoutOptions/pagePairSetEntityID` names a `PagePairDefinitionSetDefinition` (`entityID`, `name`,
`parentEntityID`) in `library/pagePairDefinitionSets` of `score.dtn` (the same sets are in
`scorelibrary.dtn`). Its `frameChainDefinitions/textFrameChains` are the text frames:
`frameChainDefinitionID` and `contentSource/defaultContent/paragraphs/paragraph` with `paragraphStyleID` and
`fragments/fragment/content` plus `textFragmentStyle/localStyle` (`fontName`, `fontStyle`, `fontSize`, and
optional `foreground/name` as a hex colour string such as `#808080`, confirmed in 6.2.40 PDFs). Tokens are
written `{@name@}` in the content, in camel case (`{@flowComposer@}`; Dorico's documentation also accepts
lower case). Resolving `{@projectX@}` from `info/x` and `{@flowX@}` from `flow/flowInfo/x` reproduced the
headers of 10 projects' PDFs.

### LAY-6 · Export folders are absolute paths in `workspace.xml`
`Observed` · 6.2.40 · 3 projects · check: none (outside the trees) · repro: pending

`supplementary_data/workspace/workspace.xml` stores where Print/Export writes: `GraphicDestinationFolder/value`
for layouts with their own setting, `defaultgraphicdestinationdirectory` per layout, and
`folderpathforexportedfiles`. Layouts without an entry export next to the project file. Because the paths are
absolute, a copy of a project exports into the original's folder unless they are changed.

### LAY-7 · Per-system horizontal indents (`systemIndents`)
`Confirmed` · write tests 6.2.40 · fixture: F02 · check `LAY-7` · repro: pending

Engrave-mode horizontal indents on individual systems (e.g. narrowing a short 2- or 3-bar system inside a
4-bars-per-system layout) are stored inside each `layout`'s `spacingAdjustments` list:

```
layout/spacingAdjustments/
  flowSpacingAdjustments (flowID = "0")/
    flowAdjustments/
      adjustments (empty or list)
      horizontalAdjustments/
        adjustment/
          location/frameChainID (frameChainDefinitionID = "0", isLayoutSpecific = "false")
          adjustments (empty or list)
          systemIndentsList/
            systemIndents (position = "<bar start>", leftIndent = "0", rightIndent = "47")
```

`position` is the rational quarter-note start position of the system's first bar; `leftIndent` and
`rightIndent` are in staff spaces. *Verified (6.2.40):* writing a `systemIndents` entry with `rightIndent`
47–50 at a 2-bar system's start position narrowed that system to half page width in Dorico's exported PDFs,
with no errors in `application.log`.

### LAY-8 · Layout list order and `layoutNumber` prefix
`Confirmed` · 6.2.40 · fixture: F08 · check `LAY-8` · repro: yes

The order of `layout` records inside `kScore/layouts/array` sets the layout list order in Setup mode, and each
layout's `layoutNumber` attribute (a positive integer string) sets the number used by `{@layoutNumber@}` tokens
and by Dorico's Print/Export PDF filename prefix (e.g. `[01 Full score].pdf`, `[02 Flute].pdf`). Reordering
`layouts/array` and assigning explicit `layoutNumber` values opened without errors in `application.log`
(6.2.40) and exported PDFs with the exact new numeric prefixes in the new order.

*Observed (S1):* `layoutNumber` is absent in files with `fileVersion` 1.476 and present from 1.982 on.

*Verify:* run `experiments/run.py --write out --only LAY-8 fixtures/F08-chords.dorico`, open in Dorico, and
export PDFs; filenames carry the assigned numbers (`01`, `10`, `20`, `30`) in the reordered sequence.

### LAY-9 · Frame chain ids are unique within a page set
`Observed` · `fileVersion` 1.476–1.1456 (S1, S2 and corpus K) · fixture: any · check `LAY-9` · repro: yes

Within one `frameChainDefinitions` node (page templates, LAY-5) every `frameChainDefinitionID` is different,
across all its lists (music and text frame chains).

*Verify:* `python3 experiments/run.py --only LAY-9 FILE`.

### INFO-1 · Project Info
`Confirmed` · 6.1.10–6.2.40; write test 6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: F02 · check `INFO-1` · repro: pending

`kScore/info` holds the project fields (`title`, `subtitle`, `dedication`, `composer`, `arranger`,
`lyricist`, `artist`, `copyist`, `publisher`, `editor`, `copyright`, `workNumber`, `composerDates`,
`compositionYear`, `otherInfo`, and dates, versions and paths written by Dorico); each `flow/flowInfo` holds
the same fields for that flow. Setting `info/composer` in the file showed it in the PDF header.

---

## 13. Library (`LIB`)

### LIB-1 · `scorelibrary.dtn`
`Confirmed` (encoding) / `Observed` (content) · 6.1.10–6.2.40 · read check also on `fileVersion` 1.476–1.1456 (S1, S2) · fixture: any · check `LIB-1` · repro: pending

Same encoding as `score.dtn` (ENC-9 holds for it), root `kScoreLibrary`. Children include `instruments`,
`instrumentNames`, `instrumentFamilies`, `instrumentScoreOrders`, `playingTechniques`,
`playingTechniqueAppearanceCollectionDefinition`, `noteheadSetDefinitions`,
`percussionInstrumentDataCollectionDefinition`, `drumKitNoteMapDefinitions`, `expressionMapDefinitions`,
`paragraphStyles`.

### LIB-2 · Embedded copy in `score.dtn`
`Observed` · 6.1.10–6.2.40 · fixture: any · check `LIB-2` · repro: pending

`kScore/library` holds library entities as well. Only entities a project uses are copied into it.

### LIB-3 · Copying a user-defined instrument
`Confirmed` (sufficient) / `Hypothesis` (necessary) · write tests 6.2.31 · fixture: — · check none · repro: pending

Copying these four items made a user-defined instrument usable in another project: its
`InstrumentEntityDefinition`; the `InstrumentNameEntityDefinition` its `nameID` points to; its id in the
family's `instrumentDefinitionIDs`; its id in each score order's `instrumentIDs`. Whether all four are
required was not tested.

*Write test (6.2.40):* a user percussion instrument with a user parent, copied from a corpus-K project into a
copy of F02 together with every stored entity it refers to (LIB-5: its parent, both name entities, its
percussion data) and added to the three score orders' `instrumentIDs`, in both members, opened without
library errors in `application.log`; after Dorico saved the file, all of them were still there. This does not
show that the instrument can be used: it shows that Dorico keeps such a copy. `dorico-bridge entities copy`
does this for any entity.

### LIB-4 · Entity ids: one prefix per collection, `.user.` for user-made entities
`Observed` · `fileVersion` 1.476–1.1456 (S1, S2 and corpus K) · fixture: any · check none (survey) · repro: pending

Library entities are identified by a string `entityID`, unique within a collection (`<collection>/entities/<Kind>`).
Every collection uses one prefix before the first dot: `pt.` (playingTechniques), `paragraph.`
(paragraphStyles), `font.` (fontstyles), `linestyle.`, `notehead.`, `noteheadset.`, `clef.`, `comp.`
(compositeDefinitions), `instrument.`, `instrumentname.`, `xmap.`, `pageset.`, and so on (all of them in
[`docs/catalogue-entities.md`](docs/catalogue-entities.md)). A few older collections have two spellings
(`accidental system.` and `accidental-system.`, `temperament definition.` and `temperament-definition.`).
`percussionInstrumentDataCollectionDefinition` holds `percussion-instrument-data.` and `instrumentname.` ids.
Entities made by the user carry `.user.` after the prefix, usually followed by 32 hexadecimal digits
(`paragraph.user.1a2b…`) and sometimes by a name made from the entity's name (`pt.user.<name>`). `entityID` also appears outside
the library, on a player's `instrument` (PLY-3) and on some events (`line.`, `ornament.`): there it names the
library entity used.

*Verify:* as CAT-1; then read the first table of `catalogue-entities.md`.

### LIB-5 · References by entity id
`Observed` · `fileVersion` 1.476–1.1456 (S1, S2 and corpus K) · fixture: any · check none (survey) · repro: pending

Entities refer to other entities by id, as a single id or as a list separated by `", "` (comma and space).
Some keys say so (`…EntityID`, `…EntityIDs`, `techniqueID`); many do not: `nameID`, `fontStyle`,
`techniqueIDs`, `percussionInstrumentDataID`, `defaultNoteheadSet`, `barNumbersParagraphStyle`, `instrumentIDs`
and others listed in `catalogue-entities.md`. A reference is recognised by its value naming an entity the project
stores.

A reference can name an entity the project does not store: a built-in Dorico entity that the project does not
use (most `instrumentEntityID` values of percussion kit components, `pta.unpitchedOpen`; Dorico supplies these),
or a user-made entity that no longer exists (`techniqueID` in 192 of 2096 projects, `lineStyleEntityID` in 16,
`pagePairSetEntityID` in 11, `compositeEntityID` in 9). Built-in score orders list user-made instruments that are
not stored (`instrument.user.sampler`) in files saved by Dorico itself. A reader must tolerate both; a writer
that copies an entity must copy the stored entities it refers to that the destination lacks.

*Verify:* as CAT-1; then read the second table of `catalogue-entities.md`.

### LIB-6 · `parentEntityID`: an entity inherits from its parent
`Observed` (structure) / `Hypothesis` (meaning of `inheritanceMask`) · `fileVersion` 1.476–1.1456 (S1, S2 and corpus K) · fixture: any · check none (survey) · repro: pending

Entities carry `parentEntityID` (empty: no parent) and `inheritanceMask`. Paragraph styles inherit from
`paragraph.defaulttext`, `paragraph.stafflabels`, `paragraph.title`, `paragraph.lyrics` and others; font
styles from `font.defaulttext`, `font.defaultmusic`, `font.defaultmusictext`, `font.lyrics`; playing
techniques from `pt.natural`; expression maps from `xmap.default`; percussion kits from
`kit-definition.kit.drum.set`; user-made instruments from a built-in instrument or from another user-made
one. Most other collections never have a parent. **The parent is always stored in the project** (2096 projects,
no exception), so a copied entity needs its parents copied first. `inheritanceMask` (e.g. `0x7FFBF79`) probably
marks which fields come from the parent; not tested.

*Verify:* as CAT-1; then read the third table of `catalogue-entities.md`.

### LIB-7 · Composite ids start with `comp.`
`Observed` · `fileVersion` 1.476–1.1456 (S1, S2 and corpus K) · fixture: any · check `LIB-7` · repro: yes

Every `compositeID` and `compositeEntityID` value starts with `comp.` (the prefix of `compositeDefinitions`,
LIB-4). For a `RestDefinition`, `compositeID` is `comp.` followed by its own `entityID` after the first dot
(`rest.rest16th` → `comp.rest16th`).

*Verify:* `python3 experiments/run.py --only LIB-7 FILE`.

---

## 14. Chord symbols (`CHORD`)

### CHORD-1 · Chord symbol events
`Observed` · 6.2.40 · fixture: F08 · check `CHORD-1` · repro: yes

`ChordSymbolEventDefinition` (in the flow's time-base block) with `rowIndex` and, nested below it, `quality` (`kMajor`, …),
`interval` (`kNone`, `k7`, …), `noteName` (`C`), `accidentalType` (`kNatural`), custom-chord fields
(`customChordDataEntityID`, `customChordName`, `customChordIntervals`) and the played pitches as
rationals (`numerator`/`denominator`). In F08 Dorico generated C (`kMajor`, `kNone`) at 0 and G7
(`kMajor`, `k7`) at 4 from the piano notes.

### CHORD-2 · Erase background
`Confirmed` · 6.2.40 · fixture: F08 · check `CHORD-2` · repro: yes

Erase background on a chord symbol is the property `kChordSymbolEraseBackground` with the value
`null: ` (a flag property: present = on), in the event's property table with a global or local context
(TREE-3). Set through the Properties panel by hand and by the same commands sent through the Remote
Control API, Dorico wrote identical entries.

### CHORD-3 · Instrument-specific chord symbols
`Confirmed` · 6.2.40 · fixture: F08 · check none (manual step) · repro: yes

A chord symbol entered for one instrument only (chord popover with "input to one instrument only") is a
`ChordSymbolInInstrumentStaveStreamEventDefinition` in the block of that instrument's
`kInstrumentStaveStream` (TIME-4), with the same fields as CHORD-1 (`chordSymbolData/primaryChord/
definition` and `root`, `playedPrimaryPitches`, `chordDiagramData`). The time-base chord symbol stays as it
is and is still shown for the other players. Evidence (6.2.40): a demonstration on F08 (G7 → G for the
double bass); the same record written by a tool (copy of the time-base event, renamed, simplified, new
event id, in the double bass staff block) opened without log errors, and the exported PDFs showed G in
the Double Bass part and G7 in the full score and the piano part.

*Verify:* `dorico-bridge chords-simplify F08-chords.dorico out.dorico --players "Double Bass" --max kNone`,
open, export PDFs, compare the chord text of the parts (`pdftotext`).

### CHORD-4 · Alterations
`Observed` · 6.2.40 · fixture: — · check none · repro: pending

`definition/alterations` is a list of `alteration` records with `type` (`kAltered`, `kSuspended`, …) and
`degreeAndAdjustment` (`degree`, `adjustment` `kSharp`/`kFlat`/`kUnaltered`); e.g. C13(♯11): `quality
kMajor`, `interval k13`, alteration `kAltered` 11 `kSharp`; Bsus4(9): `quality kNoThird`, `interval k9`,
alteration `kSuspended` 4. Seen in corpus K.

### CHORD-5 · Slash chords (`alteredBass`), `kMaj7`, and direct chord insertion
`Confirmed` · 6.2.40 · fixture: F08 · check `CHORD-5` · repro: yes

An alternate (slash-chord) bass note is stored as a sibling of `root` inside `chordSymbolData/primaryChord`:
`alteredBass` with `noteName` (`"E"`, `"F"`, …) and `accidentalType` (`"kNatural"`, `"kSharp"`, `"kFlat"`, …).
Major-seventh chords use `quality = "kMajor"` and `interval = "kMaj7"`. Inserting new
`ChordSymbolEventDefinition` records directly into the flow's `kGlobalTimebaseStream` block `events` list
(sorted by rational `position`, fresh `eventID`, empty `playedPrimaryPitches` and `playedSecondaryPitches`)
opened without errors in `application.log` (6.2.40) and engraved natively in exported PDFs, including Dorico's
automatic abbreviation of consecutive same-root slash chords (e.g. `G/B` followed by `G/A` engraved as `/A`).

*Verify:* run `experiments/run.py --write out --only CHORD-5 fixtures/F08-chords.dorico`, open in Dorico, and
export PDFs; the inserted `C/E` and `Fmaj7` symbols appear cleanly with no log errors.

### CHORD-6 · Power-chord / open-fifth appearance (`openFifthAppearance`)
`Confirmed` · 6.2.40 · fixture: F08 · check `CHORD-6` · repro: yes

Project-wide Engraving Options for chord symbols live at
`/kScore/scoreOptions/engravingOptions/chordSymbolEngravingOptions`. Its `openFifthAppearance` attribute
controls how open-fifth chords (`quality = "kNoThird"`, `interval = "kNone"`, no alterations) are engraved:
`"kOmit3"` (default, printed as `C(no3)` / `G(no3)`) or `"k5"` (printed as `C5` / `G5`, including in
transposing parts). Changing `openFifthAppearance` from `"kOmit3"` to `"k5"` with the reference writer
opened without errors in `application.log` (6.2.40) and switched all open-fifth chord symbols in exported
PDFs from `(no3)` to `5` across both concert-pitch and transposing layouts.

*Verify:* run `experiments/run.py --write out --only CHORD-6 fixtures/F08-chords.dorico`, open in Dorico, and
export PDFs; the open-fifth chord at bar 1 prints as `C5` (not `C(no3)`) with no log errors.

---

## 15. Dynamics (`DYN`)

### DYN-1 · Dynamic group events in staff streams
`Confirmed` · 6.2.40 · fixture: — · check `DYN-1` · repro: pending

Dynamics on a staff are stored as `DynamicGroupEventDefinition` records (`position`, `dynamicGroupID`) in that
player's `kInstrumentStaveStream` block, pointing to a `DynamicGroupElementDefinition` (`elementID`,
`referencingEventIDs`, `intensity`, `subito`) in the flow's element tables. Shifting a
`DynamicGroupEventDefinition`'s rational `position` within its block (keeping the block's `events` sorted by
`position`, TIME-6) moves the dynamic horizontally on that staff without affecting other staves sharing the
same group element. *Verified (6.2.40):* shifting woodwind `DynamicGroupEventDefinition` records by `+1/2`
quarter (from beat 1 to the second eighth) moved the printed `f` to the second eighth in exported PDFs, with
no errors in `application.log`.

*Verify:* shift a `DynamicGroupEventDefinition`'s `position` by `+1/2` in a score with dynamics (re-sorting
the block's `events`), open in Dorico, and confirm the dynamic moves to the off-beat in the exported PDF.

### DYN-2 · Dynamic group element payloads (`Immediate`, `Gradual`, `Combined`, `Force`)
`Observed` · `fileVersion` 1.476–1.1456 (S1, S2 and corpus) · fixture: — · check `DYN-2` · repro: pending

`DynamicGroupEventDefinition` records appear in both `kInstrumentStaveStream` and `kVoiceStream` blocks.
Each referenced `DynamicGroupElementDefinition` holds a `subElements` list containing one or more dynamic
items relative to the group's start position:
- `ImmediateChangeDynamicDefinition`: `position` (relative to the group), `intensity`
  (`steamVariantList:list: {int: family}, {optional int}, {bool: mezzo}, {optional int: count}` where family `0` =
  forte and `1` = piano; `mezzo = true` gives `mf`/`mp`, and `count` gives `f`/`ff`/`fff` or `p`/`pp`/`ppp`),
  `intensityModifier`, `commonDef/subito`, and optional `propertyTable` overrides such as `kDynamicCustomTextAfter`.
  The family is confirmed by commands in Dorico 6.2.40: `NoteInput.CreateDynamic?Definition=mf` wrote
  `{int: 0}, {}, {bool: true}, {}`, and `EventEdit.DynamicIntensityIncrease` changed it to
  `{int: 0}, {}, {bool: false}, {int: 1}` (f). The second value has not been seen set.
- `GradualChangeDynamicDefinition`: `position`, `duration`, `type` (`kCrescOrDim`, `kMessaDiVoce`), `direction`
  (`kGradualDynamicUp` / `kGradualDynamicDown`), `hasNiente`, `showsPocoAPoco`, `hasFlaredEnd`, and `commonDef/subito`.
- `CombinedDynamicDefinition`: `position`, `direction` (`kDown`, …), `startIntensity`, `endIntensity`, and
  `commonDef/subito` (for markings such as `fp` (`kDown`, `1`, `1`), `ffp` (`kDown`, `2`, `1`), `fffp` (`kDown`, `3`, `1`)).
- `ForceDynamicDefinition`: `position`, `type` (`kForceDynamicSfz`, `kForceDynamicFz`, `kForceDynamicRfz`),
  `intensityLevel` (`1` = single `f`, `2` = double `ff`, e.g. `sfz`/`sffz`), and `commonDef/subito`.

*Verify:* `python3 experiments/run.py --only DYN-2 FILE` inspects `subElements` of every
`DynamicGroupElementDefinition`.

### DYN-3 · Linked dynamic groups (`referencingEventIDs`)
`Observed` (corpus `fileVersion` 1.476–1.1456) / `Confirmed` (commands in 6.2.40) · fixture: — · check `DYN-3` · repro: pending

Several `DynamicGroupEventDefinition` events across staves within a flow can point to the same
`DynamicGroupElementDefinition` (`dynamicGroupID == elementID`, scoped per flow table as in TREE-6). The element's `referencingEventIDs` holds a comma-separated list of the
referencing `eventID`s (`len > 1` when linked across staves). *Observed in 6.2.40 command sweeps on F10:*
`Edit.LinkElements` merged separate elements into one (`dynamicGroupID` updated, `referencingEventIDs` joined,
the merged element deleted), `Edit.RemoveFromDynamicGroup` allocated separate elements and updated `eventID`s,
and `Edit.GroupDynamicsTogether` updated `scoreSubElementID` inside `subElements`.

*Verify:* `python3 experiments/run.py --only DYN-3 FILE` checks that `referencingEventIDs` on every referenced
`DynamicGroupElementDefinition` lists the `DynamicGroupEventDefinition` event ids that point to it.

## 16. Playback data (`PLAY`)

### PLAY-1 · Plugin rack slots: `slotID` is the position, and a key
`Observed` (position) / `Confirmed` (uniqueness) · `fileVersion` 1.476–1.1456 (S1, S2 and corpus K); experiments 6.2.40 · fixture: F08, F09 · check `PLAY-1` · repro: yes

In `kScore/playModeData/pluginRackContents/entries`, each entry's `slotID` is its position in the list,
counting from 0 (2077 projects; the others have no plugin rack entries).

*Confirmed* (6.2.40, 5 December 2026, `dorico-bridge discover experiment edit`, on F08 as Dorico saves it, which
has two entries): `slotID`s changed to 5 and 7 opened without log errors and Dorico kept them when it saved.
Both changed to 5: Dorico deleted the second entry when it saved, a HALion Sonic instance with all its
programs, without an error. `slotID` identifies a rack entry: a writer must keep the values unique; they need not
equal the position.

*Verify:* `python3 experiments/run.py --only PLAY-1 FILE`; the experiments: `dorico-bridge discover experiment
edit F08 EDIT.py` with `d.set(entry, "slotID", ...)` on the entries.

## 17. Catalogue (`CAT`)

### CAT-1 · Names used in project files
`Observed` · `fileVersion` 1.476–1.1456 (S1, S2 and corpus K) · fixture: — · check none · repro: pending

[`docs/catalogue.md`](docs/catalogue.md) lists the children of `kScore`, the `idGenerators` counters, stream
types, event types, element tables, layout types and `propertyType` values found in the projects, with the
number of projects and the `fileVersion` range of each, and whether this specification mentions the name.
Companion files list, for the same projects: the fields of each event type and the kind of each value
([`catalogue-events.md`](docs/catalogue-events.md)); the kinds and enum values of each property override
([`catalogue-properties.md`](docs/catalogue-properties.md)); every enum attribute with its values
([`catalogue-enums.md`](docs/catalogue-enums.md)); library entity ids, references between entities and
parents ([`catalogue-entities.md`](docs/catalogue-entities.md), LIB-4..LIB-7); ZIP members and XML elements
([`catalogue-container.md`](docs/catalogue-container.md)). The lists say that a name exists and what kind of
value it holds, not what it means: each name used in a property needs its own entry. Event types and
property overrides depend on the music, so a short range or a low count does not show when a name was
introduced (CAT-3 does).

*Verify:* `python3 experiments/survey.py scan DIR` and then `python3 experiments/survey.py catalogue --catalogue-out OUT`
on any collection of projects; compare with the files in `docs/`.

### CAT-2 · Identifier references resolve
`Observed` · `fileVersion` 1.476–1.1456 (S1, S2 and corpus K) · fixture: — · check none (survey) · repro: pending

Integer identifiers (`…ID` keys) are defined by the list item they belong to (`block/blockID`,
`eventStream/streamID`, `instrument/instrumentID`, `scorePlayer/playerID`, an event's `eventID`, …) and referred
to elsewhere under the same name or an alias (`voiceStreamID` → `streamID`, `defaultLogicalStaveID` and
`logicalStaveIDOverride` → `staveID`, `barDivisionElementID` → `elementID`). For every reference,
[`docs/catalogue-ids.md`](docs/catalogue-ids.md) gives the number of projects in which all values resolve, the
number with at least one value that does not, and references to identifiers defined nowhere in `score.dtn`
(playback ids). String ids of library entities are covered by LIB-5. `-1` means "none" and is ignored.

Most references resolve in every project. Files saved by Dorico itself (S1, S2) also keep references to
things that no longer exist: `cycleLocators/flowID` (52 projects), the `blockInstanceID` of a property
override's `context` (19), `instrumentID` in `playModeData` and `flowPlayerInstrument` (37), `layoutID` in staff
size overrides (2). Readers must tolerate dangling references; whether Dorico cleans them up on opening is
not known.

*Verify:* as CAT-1; then read `catalogue-ids.md`. A *broken* count above zero names a reference to examine.

### CAT-3 · Format history and option values by `fileVersion`
`Observed` · `fileVersion` 1.476–1.1456 (S1, S2 and corpus K) · fixture: — · check none (survey) · repro: pending

[`docs/catalogue-history.md`](docs/catalogue-history.md) lists the tree paths that appear (or disappear) at a
`fileVersion` and are then present in at least 90% of the projects of every later `fileVersion`.
[`docs/catalogue-options.md`](docs/catalogue-options.md) gives, for each option whose value is a number, a
boolean or an enum, the most common value per `fileVersion` and the options whose most common value changed.
The most common value is usually the default of the Dorico version that wrote the file, but it is not proof
of the default.

*Verify:* as CAT-1.

---

## 18. What editing commands write (`CMD`)

Each entry below comes from Sweep C1: one Dorico command, run once on a fresh copy of F10 with everything
(or all notes) selected, and the records that differ between Dorico's own save before and after it. These are
observations of single runs: what the command wrote in that context, not everything it can write. The full
list, with the commands that changed nothing, is in dorico-bridge `docs/commands-6.2.md`.

### CMD-1 · Running a command and saving
`Observed` · 6.2.40 · fixture: F10 · check: Sweep C1 · repro: yes (`dorico-bridge discover sweep`)

A command that Dorico runs (logged as `notifyPostCommandExecute`) but that changes nothing still leads to a
save in which only `kScore/info/lastSavedDate` changes. A record-by-record comparison of two saves therefore
shows exactly what a command wrote, once `info/lastSavedDate` and the playback state (`playModeData`, …) are
left out. Checked again on 7 December 2026 for five commands that changed nothing in Sweep C1, without any
filter: one changed record each, `lastSavedDate`.

### CMD-2 · Note properties written by editing commands
`Observed` · 6.2.40 · fixture: F10 · check: Sweep C1 · repro: yes

Each command added one entry per selected note to `propertyTable/entries` (TREE-3). Scope: *global* =
`layoutIDWithFrameChainID {int: -1}, {int: -1}`, *layout 0* = `{int: 0}, {int: -1}`, *none* = no `context`.

| Command | `propertyType` | `value` | Scope |
|---|---|---|---|
| `Edit.ToggleHideStem` | `kNoteHideStem` | `string: "true"` | global |
| `Edit.ToggleHideNotehead` | `kNoteHideNotehead` | `bool: true` | global |
| `Edit.FlipItem` (stems) | `kNoteForcedVoiceDirection` | `string: "kForceStemsUp"` | layout 0, the note's `blockInstanceID` |
| `Edit.StemForceCentredBeam` | `kNoteForcedCentreBeam` | `string: "true"` | layout 0 |
| `Edit.BreakBeam`, `Edit.SplitBeam` | `kBeamNone` | `null: ` | global |
| `Edit.HideAccidental` | `kNoteAccidentalVisibility` and `kNoteAccidentalVisibility_v3` | `"kHide"`, `"kHide"` | layout 0 |
| `Edit.ShowAccidental`, `Edit.ToggleAccidentalVisibility` | the same two | `"kShow"`, `"kShow"` | layout 0 |
| `Edit.ShowAccidentalInParentheses` | the same two | `"kParenthesise"`, `"kRoundBrackets"` | layout 0 |
| `Edit.ShowAccidentalInBrackets` | the same two | `"kParenthesise"`, `"kSquareBrackets"` | layout 0 |
| `Edit.ToggleRoundBracketsForNotehead` | `kNoteheadParenthesisStyle` | `string: "kCurve"` | global |
| `Edit.ToggleSquareBracketsForNotehead` | `kNoteheadParenthesisStyle` | `string: "kBracket"` | global |
| `Edit.SingleNoteTremoloOneStroke` … `FourStrokes` | `kNoteSingleStemTremolo` | `string: "list: {int: 1..4}, {bool: false}"` | global |
| `Edit.SingleNoteTremoloZOnStem` | `kNoteSingleStemTremolo` | `string: "list: {int: 0}, {bool: true}"` | global |
| `Edit.ToggleLaissezVibrerTie` | `kNoteEndHasLVTie` | `string: "true"` | none |
| `Edit.ToggleSuppressPlayback` | `kEventMuted` | `string: "kAlways"` | none |
| `Edit.AddVibratoBarScoop` | `kNoteGuitarVibratoBarScoop` | `string: "true"` | none |
| `NoteEdit.IncreasePlayStartOffset` / `Decrease…` | `kEventPlayStartOffset` | `int: 25` / `int: -25` | none |
| `NoteEdit.IncreasePlayEndOffset` / `Decrease…` | `kEventPlayEndOffset` | `int: 25` / `int: -25` | none |

Accidental visibility is written twice: `kNoteAccidentalVisibility` has one value for both kinds of
brackets, `kNoteAccidentalVisibility_v3` tells them apart (*Hypothesis:* the older property is kept for
older Dorico versions). The global entries have `propertyOffset = "0:0:1:0"` and, where present,
`assignedStaveType = kNormal`.

### CMD-3 · Events that editing commands create
`Observed` · 6.2.40 · fixture: F10 · check: Sweep C1 · repro: yes

| Command | Record (in a time-base or staff stream) | Fields worth noting |
|---|---|---|
| `Edit.CreateSystemBreak`, `Edit.CreateFrameBreak` | `BreakEventDefinition` | `breakType` `kSystemBreak` / `kFrameBreak`, `layoutIDWithFrameChainID {int: 0}, {int: 0}` (BRK-1) |
| `Page.LockLayout` (Engrave mode) | `BreakEventDefinition` (`kFrameBreak`) | `propertyTable` entries `kWaitForFrameBreak` and `kWaitForSystemBreak`, value `null: `, scope layout 0 |
| `Edit.CreateStartCutaway`, `Edit.CreateEndCutaway`, `Edit.CreateManualCutaway` | `CutawayEventDefinition` | `changeType` `kStart` / `kEnd`, `layoutID`, property `kCutawayAppliesToAllStavesInInstrument` |
| `Edit.CreateCoordinationLine` | `CoordinationLineEventDefinition` | `bottomStaveID`, `duration = 0` |
| `Edit.RemoveStaff` | `StaveCountChangeEventDefinition` | `staveCount = 0`, `stavesToHide` (staff ids, e.g. `3,4`) |
| `Edit.RestoreUnison` | `DivisiEventDefinition` | `duration = 0` |
| `Edit.MakeNewRepeatEndingLine` | `BarDivisionEventDefinition` (`barDivisionElementID = 1`) | properties `kRepeatEndingLineNumSegments` (`int: 2`), `kRepeatEndingLineSegmentDuration`, `kTimeSignatureHide` |

Each new event raised `kScore/idGenerators/event` by one (TREE-4).

### CMD-4 · Font styles are added when they are first needed
`Observed` · 6.2.40 · fixture: F10 · check: Sweep C1 · repro: yes

A new project's `scorelibrary.dtn` does not hold a font style for every kind of item. The first coordination
line added `FontStyleEntityDefinition[entityID=font.verticalline]`, and the first repeat ending added
`font.repeatendings`, both with `fontname = Academico`, `italic = false`, `colour = kDefault` and
`inheritanceMask = 0x183` (LIB-6). A tool that writes such an item directly should add the style too, or
check that Dorico adds it on opening (not tested).

### CMD-5 · Layout options toggled by commands
`Observed` · 6.2.40 · fixture: F10 · check: Sweep C1 · repro: yes

Commands that toggle a layout option change one value under `kScore/layouts/layout/layoutOptions` (LAY-3):
`Edit.ToggleBarConsolidation` sets `barConsolidationBehaviour` from `kNeverConsolidate` to
`kConsolidateEmptyBarsIntoMultiRests` and `showMultiRests` to `true`; `Edit.ToggleLayoutCondensing` sets
`condensingLayoutOptions/enableCondensing` to `true`; `Edit.ToggleLayoutTransposition` sets `transpositionType`
from `kScoreInC` to `kTransposingScore`. `Project.Layout.New` adds a layout and raises
`kScore/idGenerators/layout` by one (TREE-4).

### CMD-6 · Player order and groups
`Observed` · 6.2.40 · fixture: F10 · check: Sweep C1 · repro: yes

Moving a player in Setup mode (`Setup.MoveDown`, `Setup.MoveToBottom`) rewrites
`scorePlayerGroup[groupID=-1]/playerIDs` (PLY-5) and removes `kScore/instrumentScoreOrderEntityID`: a custom
order replaces the score order. `Project.SetInstrumentScoreOrder` without parameters also removes it.
`Project.PlayerGroup.New`, run with nothing selected in Write mode, added a `scorePlayerGroup` (`groupID` from
`idGenerators/playerGroups`, `name = Group 1`, `insertionIndex = 0`) holding the first player (id 0), and
removed that id from the group with id -1.

### CMD-7 · Voices, staves and durations
`Observed` · 6.2.40 · fixture: F10 · check: Sweep C1 · repro: yes

- `Edit.ChangeVoice` (no parameters) moves the selected notes into new voices: new blocks and block instances
  in new streams (`blockInstanceID` 1018…), the notes removed from their old blocks (TIME-3, TIME-4).
- `Edit.ChangeVoiceDirection` toggles `voiceStreamInfo/voiceDirection` between `kPreferStemsUp` and
  `kPreferStemsDown` for the voices of the selection.
- `Edit.ChangeVoiceToUpstem1`, `…Downstem1`, `…UpstemSlash1` and the other `ChangeVoiceTo…` commands ran (in
  2–4 ms) and changed nothing in the selected notes, with everything or all notes selected.
- `Edit.CrossStaffBelow` sets `logicalStaveIDOverride` (NOTE-6) on the notes that have a staff below in the
  same instrument (the piano), and on no other notes.
- `EventEdit.MoveToStaveAbove`/`Below` and `CopyToStave…` add entries to the flow's
  `automationStreamTable/entries` with `automationTarget = kIRV:<instrumentID>:-1` (*Hypothesis:* one automation
  stream per instrument that receives notes).
- Durations and positions that are not whole quarter notes are written as fractions:
  `EventEdit.DurationLengthenByGrid` writes `duration = 5/2`, `EventEdit.MoveRight` `position = 1/2`
  (TIME-1). Lengthening notes (`DurationDouble`, `DurationLengthen`) removes the notes they now cover.
- `EventEdit.ClearPlayedPitchesOfChordSymbol` empties `chordSymbolData/playedPrimaryPitches` (a list of
  pitches stored as `numerator` and `denominator`) (CHORD-1).
- With everything selected (not with only the notes), `Edit.CrossStaffAbove` writes four explicit
  `BarRestEventDefinition` records (`duration = 4`, one per bar) in the piano's second voice
  stream, the voice of its empty lower staff. Each has the property `kEventLogicalStaveIDOverride = int: 3`,
  which moves the rests to the upper staff (the rest counterpart of NOTE-6). `Edit.CrossStaffReset` writes
  the same four bar rests with an empty property table. So implicit rests become records when a command acts
  on them. (Checked on fresh copies, 8 December 2026.)
- `Edit.RemoveRests` with everything selected wrote one property, `kNoteOrRestEndsVoice = string:
  "kEndImmediately"` (NOTE-2), on the violin's last note (a half note followed by a rest in the last bar): the
  voice ends after the note and the rest is no longer shown. It wrote no rest record and removed none.

---

## 19. Slurs (`SLUR`)

### SLUR-1 · Slur events in voice streams
`Observed` · `fileVersion` 1.476–1.1456 (S1, S2 and corpus) · fixture: — · check `SLUR-1` · repro: pending

Slurs are stored as `SlurEventDefinition` records (`position`, `duration`, `slurElementID`) inside `kVoiceStream`
blocks, pointing to a `SlurElementDefinition` (`elementID`, `referencingEventIDs`) in
`flow/elementTables/…/SlurElementTableDefinition/array`. Styling overrides (such as `kSlurCurvatureStyle`,
`kSlurLineType`, `kSlurStartTieChainPosition`, `kSlurEndTieChainPosition`) live in the element's `propertyTable`.

*Verify:* `python3 experiments/run.py --only SLUR-1 FILE` resolves every `slurElementID` in `SlurEventDefinition`
to a `SlurElementDefinition`.

---

## 20. Other notations and settings (`LINE`, `HARP`, `GLISS`, …)

The entries of this section come from live editing tests in December 2026 (Dorico Pro 6.2.40, macOS): one thing done in Dorico on a copy of a
project, the saved files before and after compared record by record. Each was done on at least two projects, as a rule F10 (or a project made
from it) and a private one; what is said about values that Dorico refuses or ignores rests on these runs. The checks read the records in any
file that has them. Repeat markers, fermatas, octave lines and pedal lines are described separately (REP-1, PAUSE-1, OTT-1, PED-1, in review).

### LINE-1 · Horizontal and vertical lines (`HorizontalLineEventDefinition`, `VerticalLineEventDefinition`)
`Observed` · 6.2.40 · fixture: — · check `LINE-1` · repro: pending

A horizontal line lives in a `kInstrumentStaveStream` block: `position`, `duration`, `lineStyleEntityID` (`linestyle.solidLine`,
`linestyle.wedgeSymmetricalThinThick`, …), `systemLine`, `startAttachmentType` / `endAttachmentType` (`kRhythmicPosition`, `kNote`,
`kBarline`) and `fromNoteEventAndBlockInstanceIDs` / `toNoteEventAndBlockInstanceIDs` (`list: {int: eventID}, {int: blockInstanceID}`,
both `-1` unless attached to noteheads). With noteheads the duration reaches the START of the last note, otherwise its end. A line across
all staves is in the global time-base stream with `systemLine = true`. A vertical line lives in a `kVoiceStream` block with `duration = 0`,
`startVoiceID`, `endVoiceID` and `lineStyleEntityID` (`linestyle.solidVerticalLine`, `linestyle.brace.left`). Position, text and end
offsets are properties (`kHorizontalLinePlacement`, `kHorizontalLineText`, `kVerticalLineSide`, …).

*Verify:* `python3 experiments/run.py --only LINE-1 FILE`: every line has a `lineStyleEntityID` starting with `linestyle.`; horizontal lines have both attachment types.

### HARP-1 · Harp pedal diagrams (`HarpPedalEventDefinition`)
`Observed` · 6.2.40 · fixture: — · check `HARP-1` · repro: pending

In a `kInstrumentStaveStream` block, `duration = 0`. `pedalSettings` always holds the full state, seven fields `cPedal` … `bPedal`, each
`kTop` (flat), `kMiddle` (natural) or `kBottom` (sharp), also when only one pedal was typed.

*Verify:* `python3 experiments/run.py --only HARP-1 FILE`: all seven pedals are there, with one of the three values.

### GLISS-1 · Glissando lines (`GlissandoLineEventDefinition`)
`Observed` · 6.2.40 · fixture: — · check `GLISS-1` · repro: pending

In a `kVoiceStream` block. The line is tied to its two notes by `fromNoteEventAndBlockInstanceIDs` and `toNoteEventAndBlockInstanceIDs`
(`list: {int: eventID}, {int: blockInstanceID}`); `duration` is the distance between them. Dorico's lengthen and shorten commands leave it
unchanged. Type: property `kGlissandoLineType` (`kFlatLine`, `kWavyLine`).

*Verify:* `python3 experiments/run.py --only GLISS-1 FILE`: both note references are there and `duration` is positive.

### ARP-1 · Arpeggio signs (`ArpeggioEventDefinition`)
`Observed` · 6.2.40 · fixture: — · check `ARP-1` · repro: pending

In a `kVoiceStream` block at the position of the chord, `duration = 0`, `startVoiceID`, `endVoiceID` and `arpeggioType`: `kUpArpeggio`,
`kDownArpeggio`, `kNoArpeggio` (non-arpeggiate bracket), `kSlurArpeggio`.

*Verify:* `python3 experiments/run.py --only ARP-1 FILE`: `arpeggioType` is one of the four values.

### TRILL-1 · Trill intervals (`TrillEventDefinition`, `kTrillInterval`)
`Observed` · 6.2.40 · fixture: — · check `TRILL-1` · repro: pending

A trill is one event with a `duration`. Its interval is the property `kTrillInterval`, `list: {string: "1/4"}, {int: 2}`: the size as a
fraction of the octave (`1/4` = 3 of 12 semitones, `5/12` = a fourth) and the number of scale steps. An interval that changes inside the
trill is a further entry of the same property whose `context/propertyOffset` (`"0:2:1:0"`) gives the place; the event stays one.

*Verify:* `python3 experiments/run.py --only TRILL-1 FILE`: every `kTrillInterval` value has the form `list: {string: …}, {int: …}`.

### GRACE-1 · Grace notes (`GraceNoteEventDefinition`)
`Observed` · 6.2.40 · fixture: — · check `GRACE-1` · repro: pending

A record of its own in the `kVoiceStream` block, not a `NoteEventDefinition`: `position` of the note it belongs to, `duration = 0`,
a negative `secondaryPosition` (`-1` for a single grace note), `pitch`, `notatedDuration`, `slashed`, `logicalStaveIDOverride`. Turning a note into a grace note gives it a new
`eventID` and moves it to the start of the NEXT note.

*Verify:* `python3 experiments/run.py --only GRACE-1 FILE`: `duration` is 0 and `pitch`, `notatedDuration` and `slashed` are there.

### BREP-1 · Bar repeat regions (`GenerativeBarRepeatEventDefinition`)
`Observed` · 6.2.40 · fixture: — · check `BREP-1` · repro: pending

In a `kInstrumentStaveStream` block over whole bars: `numberOfBarsToRepeat` (`k1`, `k2`, …), `barGroupingMultiple` (`k1`, `k2`, …) and
`numberBarsOnly` (`true` = only the bars are numbered, no repeat sign).

*Verify:* `python3 experiments/run.py --only BREP-1 FILE`: the three fields are there and `duration` is positive.

### SLASH-1 · Slash regions (`GenerativeSlashEventDefinition`)
`Observed` · 6.2.40 · fixture: — · check `SLASH-1` · repro: pending

In a `kInstrumentStaveStream` block: `position` and `duration` only; everything else is a property (`kGenerativeSlashRegionShowOtherVoices`,
…). Splitting a region shortens the event and adds a second one for the rest. Slashes written as a **slash voice** are ordinary notes in the
block of that voice, with no region event.

*Verify:* `python3 experiments/run.py --only SLASH-1 FILE`: `duration` is positive.

### FEEL-1 · Rhythmic feel (`RhythmicFeelEventDefinition`)
`Observed` · 6.2.40 · fixture: — · check `FEEL-1` · repro: pending

`feelEntityID` (`rhythmicfeel.swing.light`, `rhythmicfeel.swing.2_1_fixed`, `rhythmicfeel.straight`, with `.16ths` for sixteenths), `duration = 0`:
it holds until the next one. In the global time-base stream it is for all players, in a `kInstrumentStaveStream` block for one instrument. Swing on a
selected range is a pair: the feel at the start and an event with an empty `feelEntityID` at the end.

*Verify:* `python3 experiments/run.py --only FEEL-1 FILE`: `feelEntityID` is empty or starts with `rhythmicfeel.`.

### GTR-1 · Guitar techniques on notes
`Observed` · 6.2.40 · fixture: — · check `GTR-1` · repro: pending

Hammer-on, pull-off and tapping are the note property `kNoteGuitarTechnique` (`kHammerOn`, `kPullOff`, `kTap`, `kLeftHandTap`) on the note where the
technique is heard, with a slur over the notes. `kNoteStringIndex` counts strings from 0 = the highest; `kNoteDead` is a muted note.
Dorico does not refuse an unknown technique name sent by a command: it stores `kHammerOn`.

*Verify:* `python3 experiments/run.py --only GTR-1 FILE`: every `kNoteGuitarTechnique` has one of the four values.

### GTR-2 · Strings and tuning of a fretted instrument
`Observed` · 6.2.40 · fixture: — · check `GTR-2` · repro: pending

`instrument/frettedInstrumentData` in `scorePlayers`: `frettedInstrumentDataEntityID`, `tuning/name`, `tuning/stringTunings/stringTuning[n]`
(`openPitchSpelling`, `openRationalMIDIPitch`; 0 = the highest string) and `strings/string[n]` (`startingFret`, `numberOfFrets`). A change
that matches no factory tuning also adds a `FrettedInstrumentDataEntityDefinition` with a `.user.` id (LIB-4) to the library.

*Verify:* `python3 experiments/run.py --only GTR-2 FILE`: as many `string` as `stringTuning` records, each with a numeric open pitch.

### HARM-1 · Harmonics as note properties
`Observed` · 6.2.40 · fixture: — · check `HARM-1` · repro: pending

`kNoteHarmonicType` (`kNatural`, `kArtificial`) turns a note into a harmonic. `kNoteHarmonic` (`int`) is the partial of an artificial one;
the look is `kNoteNaturalHarmonicStyle` (`kDiamondNotehead`, `kWhiteDiamondNotehead`, `kCircleAbove`) or `kNoteArtificialHarmonicStyle` (`kPinch`,
`kSingleNoteheadStopped`, `kSingleNoteheadSounding`), and `kNoteShowHarmonicParenthesisedSoundingPitch`. The entries made by the popover have no `context`.
A partial, node or string typed for a NATURAL harmonic (`nh p=3`, `n=2`, `s=3`) was not written to the file.

*Verify:* `python3 experiments/run.py --only HARM-1 FILE`: `kNoteHarmonicType` is `kNatural` or `kArtificial`.

### NOTE-7 · A tie to a note that does not follow directly (`kNoteTiedToEvent`)
`Observed` · 6.2.40 · fixture: — · check `NOTE-7` · repro: pending

An ordinary tie is one longer note (NOTE-3). Two notes of the same pitch with a gap between them, or in two voices, stay two events; the first has the
property `kNoteTiedToEvent`, `list: {int: eventID}, {int: blockInstanceID}` of the second.

*Verify:* `python3 experiments/run.py --only NOTE-7 FILE`: the event named by every `kNoteTiedToEvent` exists.

### NOTE-8 · Fractional pitch
`Observed` · 6.2.40 · fixture: — · check `NOTE-8` · repro: pending

In a tonality system other than 12-EDO `pitch` is a fraction: `119/2` is a quarter tone below 60. In 24-EDO an accidental chosen by its
id can also leave one `kNoteAccidentalOverride` entry per layout (value `accidental.24et.western.…`). A reader must not parse `pitch` as an integer.

*Verify:* `python3 experiments/run.py --only NOTE-8 FILE`: `pitch` of every note is a number or a fraction.

### DIV-1 · Divisi (`DivisiEventDefinition`)
`Observed` · 6.2.40 · fixture: — · check `DIV-1` · repro: pending

In a `kInstrumentStaveStream` block, `duration = 0`: holds until the next one. `sections` has the lists `soloists`, `sections`, `soloistGroups`, `sectionsGroups`
(each part with a `label`) and `groupNameVisibility` / `sectionNumberVisibility` (`kFollowOptions`, `kShow`, `kHide`). The return to unison is the
same event with all four lists empty. The notes of each part are in voice blocks of their own.

*Verify:* `python3 experiments/run.py --only DIV-1 FILE`: the four lists and the two visibility fields are there.

### COND-1 · Condensing changes (`CondensingChangeEventDefinition`)
`Observed` · 6.2.40 · fixture: — · check `COND-1` · repro: pending

In the global time-base stream, for one layout (`layoutIDWithFrameChainID`). `perGroupChangeData/groupData` has one record per group: `groupID` (the players' ids,
`7,8`), `forcedAllocation/type` (`kDoNotCondense`, `kForcedAllocation`) with `staves/stave/upStem|downStem/playerIdx`, and `optionsChange/overrides`. A change in the
middle of a system is in the file, but the exported PDF shows it only from the next system.

*Verify:* `python3 experiments/run.py --only COND-1 FILE`: every `groupData` has a `groupID` and a `forcedAllocation`.

### SPC-1 · Note spacing changes (`NoteSpacingChangeEventDefinition`)
`Observed` · 6.2.40 · fixture: — · check `SPC-1` · repro: pending

In the global time-base stream, for one layout. Each option is a property pair: `kNoteSpacing<Name>NewValue` for a new value, `kNoteSpacing<Name>Reset` (`null`) for the return to
the layout's options, with `<Name>` = `CrotchetSize`, `CustomRatio`, `FloorSize`, `GraceNoteSpacingScale`, `CueNoteSpacingScale`, `GenerateSpacingRodsForLyrics`.

*Verify:* `python3 experiments/run.py --only SPC-1 FILE`: `layoutIDWithFrameChainID` is there (the check has not been run on a file with one yet; the fields come from compared saves).

### MARK-2 · Markers and comments
`Observed` · 6.2.40 · fixture: — · check `MARK-2` · repro: pending

`MarkerEventDefinition` (global time-base stream): text in the property `kMarkerText`; `timePosition` in seconds as well as `position`, which follows from the tempo.
`CommentEventDefinition` (staff stream): `commentText`, `author`, `authorInitials`. **Privacy:** the author comes from the settings of the program, so a project
with comments names the person who wrote them.

*Verify:* `python3 experiments/run.py --only MARK-2 FILE`: every marker has a `timePosition`, every comment an `author` field (run on markers; not yet on a file with a comment).

### TEMPO-2 · `flags` of an immediate tempo
`Observed` · 6.2.40 · fixture: — · check `TEMPO-2` · repro: pending

`ImmediateTempoChangeEventDefinition/data/flags` is a sum: 1 = text shown, 2 = metronome mark shown, 4 = metronome mark in parentheses, 8 = "ca.". 0 = a hidden tempo.
A range (`q=96-112`) is `tempoValue` + `tempoValueRange`. "meno mosso" is written with `relativePercent` 110, the same as "più mosso" (Dorico 6.2.40).

*Verify:* `python3 experiments/run.py --only TEMPO-2 FILE`: `flags` is an integer from 0 to 15.

### TREE-8 · Properties that are always global
`Observed` · 6.2.40 · fixture: — · check none · repro: pending

Not every property can be local. With the Properties panel set to Local (TREE-3), these are still written without a layout: playback
(`kEventMuted`, play offsets, `kNoteVelocity`), `kNoteEndHasLVTie`, `kNoteHarmonicType`, jazz articulations, notehead brackets, hidden notehead, stem and rhythm dot; the interval and playback of a trill;
almost all properties of a cue; text, placement and direction of a line. Fields outside `propertyTable` (tempo `data`, rehearsal mark `data`) have no layout at all. The reverse holds for five properties of a
system break (`kHideSystemicBarline`, `kGlobalSpaceSizeChange`, `kWaitForSystemBreak`, `kForcedStaffLabelLength`, `kForcedPlayerGroupLabelVisibility`): always for the open layout.

### PRINT-1 · Print settings are in `workspace.xml`
`Observed` · 6.2.40 · fixture: — · check none · repro: pending

`supplementary_data/workspace/workspace.xml`, not `score.dtn`: `layoutprintoptions/printoptions/<Name>/value` per layout (`layoutid`), with `<Name>` = `JobType`, `PageOrientation`, `PageRange`, `GraphicFormat`,
`GraphicResolution`, `Scaling`, `CropMarks`, `Border`, `Watermark`, … The full set is written at the first real change; before that a project has none. "View options" is also stored in
`scoreOptions/viewOptions/hideViewOptionsWhenPrinting`.

### PROOF-1 · Proofreading state
`Observed` · 6.2.40 · fixture: — · check none · repro: pending

Two files beside `score.dtn`: `supplementary_data/proofing/filter.xml`, the 20 categories with `checked`, and `supplementary_data/proofing/suppressions.xml`, the ignored issues (kind, position, event ids).
Because the filter travels with the project, an empty list in the panel can mean an active filter, not a clean score.

## Property index

| ID | Status | Versions | Fixture | Repro |
|---|---|---|---|---|
| CONT-1 | Confirmed | 6.1.10–6.2.40 | any | pending |
| CONT-2 | Observed | 6.1.10–6.2.40 | any | pending |
| CONT-3 | Observed | 6.1.10–6.2.40 | any | pending |
| CONT-4 | Confirmed | 6.2.31, 6.2.40 | F02 | pending |
| CONT-5 | Observed | 6.2.31 | F02 | pending |
| CONT-6 | Hypothesis | — | — | pending |
| CONT-7 | Observed / Hypothesis | 6.1.5 | — | pending |
| ENC-1 | Observed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| ENC-2 | Confirmed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| ENC-3 | Observed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| ENC-4 | Confirmed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| ENC-5 | Observed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| ENC-6 | Observed / Hypothesis | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| ENC-7 | Observed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| ENC-8 | Confirmed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| ENC-9 | Confirmed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| ENC-10 | Confirmed | 6.2.31, 6.2.40 | F02 | pending |
| ENC-11 | Observed | 6.2.31, 6.2.40 | — | pending |
| ENC-12 | Confirmed | 6.2.31, 6.2.40 | F02 | pending |
| ENC-13 | Hypothesis | 6.1.5 (XML), 6.2.40 | F02, F08 | pending |
| TREE-1 | Observed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| TREE-2 | Observed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| TREE-3 | Observed / Confirmed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | F08 | yes |
| TREE-4 | Observed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| TREE-5 | Hypothesis | — | F02 | pending |
| TREE-6 | Observed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | F04 | pending |
| TREE-7 | Observed | 6.0.22–6.2.40 | any | pending |
| MAP-1 | Observed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| TIME-1 | Confirmed | 6.2.31, 6.2.40 | F02, F05 | pending |
| TIME-2 | Observed / Confirmed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | F02, F05, F06 | pending |
| TIME-3 | Observed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | F02 | pending |
| TIME-4 | Confirmed | 6.2.31, 6.2.40 | F06 | pending |
| TIME-5 | Observed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | F02 | pending |
| TIME-6 | Observed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | F02 | pending |
| NOTE-1 | Confirmed / Observed | 6.2.40 | F02, F03 | pending |
| NOTE-2 | Observed | 6.1.10–6.2.40 | F02 | yes |
| NOTE-3 | Confirmed | 6.2.40 | F02 | pending |
| NOTE-4 | Confirmed | 6.2.40 | F07 | pending |
| NOTE-5 | Confirmed | 6.2.40 | F02 | pending |
| NOTE-6 | Confirmed | fileVersion 1.476–1.1456; experiments 6.2.40 | F09 | yes |
| LYR-1 | Confirmed | 6.2.31 | F04 | pending |
| LYR-2 | Confirmed | 6.2.31 | F04 | pending |
| LYR-3 | Hypothesis | — | F04 | pending |
| LYR-4 | Observed | 6.2.31 | F04 | pending |
| BAR-1 | Confirmed | 6.2.31; round trip 11.12.2026 | F05, F10 | pending |
| BAR-2 | Confirmed | 6.2.31, 6.2.40 | F05 | pending |
| MARK-1 | Confirmed | 6.2.31; round trip 11.12.2026 | F05, F10 | pending |
| BRK-1 | Confirmed | 6.2.31, 6.2.40 | F05 | pending |
| CUE-1 | Confirmed | 6.2.31, 6.2.40 | F06 | pending |
| CUE-2 | Confirmed | 6.2.40 | F06 | pending |
| CUE-3 | Observed | 6.2.31 | F06 | pending |
| PT-1 | Confirmed | 6.2.40 | F07 | pending |
| PT-2 | Observed | 6.2.40 | F07 | pending |
| PLY-1 | Confirmed | 6.2.31 | F07 | pending |
| PLY-2 | Confirmed | 6.2.31, 6.2.40 | F08 | yes |
| PLY-3 | Observed / Hypothesis | 6.1.10–6.2.40 | F02 | pending |
| PLY-4 | Observed | 6.1.10–6.2.40 | F03 | pending |
| PLY-5 | Confirmed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | F08 | yes |
| KIT-1 | Confirmed | 6.2.40 | F07 | pending |
| KIT-2 | Observed | 6.2.40 | F07 | pending |
| LAY-1 | Observed | 6.1.10–6.2.40 | F02 | pending |
| LAY-2 | Confirmed | 6.2.31 | F06 | pending |
| LAY-3 | Confirmed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | F02 | pending |
| LAY-4 | Confirmed | 6.2.40 | F02 | pending |
| LAY-5 | Observed | 6.2.40; read check fileVersion 1.476–1.1456 | F02 | pending |
| LAY-6 | Observed | 6.2.40 | — | pending |
| LAY-7 | Confirmed | 6.2.40 | F02 | pending |
| LAY-8 | Confirmed | 6.2.40 | F08 | yes |
| LAY-9 | Observed | fileVersion 1.476–1.1456 | any | yes |
| LIB-1 | Confirmed / Observed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | any | pending |
| INFO-1 | Confirmed | 6.1.10–6.2.40; read check fileVersion 1.476–1.1456 | F02 | pending |
| LIB-2 | Observed | 6.1.10–6.2.40 | any | pending |
| LIB-3 | Confirmed / Hypothesis | 6.2.31; write test 6.2.40 | — | pending |
| LIB-4 | Observed | fileVersion 1.476–1.1456 | any | pending |
| LIB-5 | Observed | fileVersion 1.476–1.1456 | any | pending |
| LIB-6 | Observed / Hypothesis | fileVersion 1.476–1.1456 | any | pending |
| LIB-7 | Observed | fileVersion 1.476–1.1456 | any | yes |
| CHORD-1 | Observed | 6.2.40 | F08 | yes |
| CHORD-2 | Confirmed | 6.2.40 | F08 | yes |
| CHORD-3 | Confirmed | 6.2.40 | F08 | yes |
| CHORD-4 | Observed | 6.2.40 | — | pending |
| CHORD-5 | Confirmed | 6.2.40 | F08 | yes |
| CHORD-6 | Confirmed | 6.2.40 | F08 | yes |
| DYN-1 | Confirmed | 6.2.40 | — | pending |
| DYN-2 | Observed | fileVersion 1.476–1.1456 | — | pending |
| DYN-3 | Observed / Confirmed | fileVersion 1.476–1.1456; commands 6.2.40 | — | pending |
| SLUR-1 | Observed | fileVersion 1.476–1.1456 | — | pending |
| ART-1 | Observed | fileVersion 1.476–1.1456 | — | pending |
| KEY-1 | Observed | fileVersion 1.476–1.1456 | F02, F08, F09, F10 | pending |
| TEMPO-1 | Observed / Hypothesis | fileVersion 1.476–1.1456 | — | pending |
| CLEF-1 | Observed | fileVersion 1.476–1.1456 | — | pending |
| REP-1 | Observed | fileVersion 1.476–1.1456 | — | pending |
| PAUSE-1 | Observed | fileVersion 1.476–1.1456 | — | pending |
| OTT-1 | Observed | fileVersion 1.476–1.1456 | — | pending |
| PED-1 | Observed | fileVersion 1.476–1.1456 | — | pending |
| PLAY-1 | Observed / Confirmed | fileVersion 1.476–1.1456; experiments 6.2.40 | F08, F09 | yes |
| CAT-1 | Observed | fileVersion 1.476–1.1456 | — | pending |
| CAT-2 | Observed | fileVersion 1.476–1.1456 | — | pending |
| CAT-3 | Observed | fileVersion 1.476–1.1456 | — | pending |
| CMD-1 | Observed | 6.2.40 | F10 | yes |
| CMD-2 | Observed | 6.2.40 | F10 | yes |
| CMD-3 | Observed | 6.2.40 | F10 | yes |
| CMD-4 | Observed | 6.2.40 | F10 | yes |
| CMD-5 | Observed | 6.2.40 | F10 | yes |
| CMD-6 | Observed | 6.2.40 | F10 | yes |
| CMD-7 | Observed / Hypothesis | 6.2.40 | F10 | yes |
| LINE-1 | Observed | 6.2.40 | — | pending |
| HARP-1 | Observed | 6.2.40 | — | pending |
| GLISS-1 | Observed | 6.2.40 | — | pending |
| ARP-1 | Observed | 6.2.40 | — | pending |
| TRILL-1 | Observed | 6.2.40 | — | pending |
| GRACE-1 | Observed | 6.2.40 | — | pending |
| BREP-1 | Observed | 6.2.40 | — | pending |
| SLASH-1 | Observed | 6.2.40 | — | pending |
| FEEL-1 | Observed | 6.2.40 | — | pending |
| GTR-1 | Observed | 6.2.40 | — | pending |
| GTR-2 | Observed | 6.2.40 | — | pending |
| HARM-1 | Observed | 6.2.40 | — | pending |
| NOTE-7 | Observed | 6.2.40 | — | pending |
| NOTE-8 | Observed | 6.2.40 | — | pending |
| DIV-1 | Observed | 6.2.40 | — | pending |
| COND-1 | Observed | 6.2.40 | — | pending |
| SPC-1 | Observed | 6.2.40 | — | pending |
| MARK-2 | Observed | 6.2.40 | — | pending |
| TEMPO-2 | Observed | 6.2.40 | — | pending |
| TREE-8 | Observed | 6.2.40 | — | pending |
| PRINT-1 | Observed | 6.2.40 | — | pending |
| PROOF-1 | Observed | 6.2.40 | — | pending |

## Open questions

- What the header bytes (ENC-1) and the `z` field (ENC-7) mean, and how `T` is chosen (ENC-5, ENC-6).
- `enginedata` (audio engine state).
- When Dorico writes the XML variant (CONT-7), and which Dorico versions match `fileVersion` 1.476–1.1301.
- Fixtures for section 20: no fixture has lines, harp pedals, glissandi, guitar techniques, divisi or condensing changes yet.
- Several flows; several block instances per stream (TIME-3).
- Whether writing every kind of layout option directly is safe.
- Commands that act on dynamics (grouping, linking, intensity) changed the dynamic group records
  (`DynamicGroupEventDefinition`, `elementTables/DynamicGroupElementTableDefinition`) in a second sweep, whose
  results are being repeated because its contexts were not always applied; to be described after the repeat.
- What the editing commands that changed nothing in Sweep C1 need (another selection, mode, an item of their
  kind in the fixture, or parameters), and what `NoteInput` commands write: they are not in the sweep yet.

New findings go in as new IDs with status Hypothesis until an experiment confirms them. See
[CONTRIBUTING.md](CONTRIBUTING.md).
