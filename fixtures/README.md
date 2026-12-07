# Fixtures

Minimal Dorico projects made from scratch for this repository. Each one isolates a few properties of
[SPEC.md](../SPEC.md) so that anyone can repeat the experiments. They contain no third-party music.

Every fixture is defined by a **recipe**: the exact steps in Dorico that produce it. Where possible the
recipe is a **builder script** in [`build/`](build/): Dorico Lua that adds the players and the music
through Dorico's own scripting API and commands and saves the file, so no typing into the score is
involved. To rebuild a fixture by hand: Hub > Create New > Empty, with the time signature and number of
bars given in the script's header, then *Script > Run Script...* and choose the script. dorico-bridge
automates the whole sequence. A fixture file must be the unmodified result of its recipe.

Recreating the fixtures in another Dorico version and running the checks on them is the way to test the
specification on that version.

## Common steps

Start every recipe the same way, with Dorico's default preferences:

1. Hub → **New Empty Project**.
2. Add the players listed (Setup mode → *Add Solo Player*, choose the instrument, *Add*).
3. Write mode, select the first bar's rest or press **Shift+M**, enter the time signature, **Enter**.
4. Input the music in the full score layout with concert pitch **off** (Dorico's default).
5. **File › Save As…** using the fixture's file name. Do not save twice.

Record the Dorico version (*Dorico › About Dorico*) and OS in [`versions.md`](versions.md).

Pitch names use C4 = middle C. Durations: w whole, h half, q quarter, e eighth.

## Recipes

### F01-empty.dorico
No players. Steps 1 and 5 only.
Properties: CONT-*, ENC-*, TREE-1, TREE-4, TREE-7, MAP-1, LIB-*.

### F02-flute.dorico
Builder: [`build/F02-flute.lua`](build/F02-flute.lua) (Hub: Empty, 4/4, 2 bars).
Player: **Flute**. Time signature 4/4.
Bar 1: C5 q, D5 e, E5 e, F♯5 h. Bar 2: G5 w.
Properties: NOTE-2, NOTE-3, TIME-1, TIME-3, TIME-5, TIME-6, PLY-3, LAY-1; write tests CONT-4, ENC-10, ENC-12, TREE-5.

### F03-clarinet.dorico
Player: **Clarinet in B♭**. Time signature 4/4.
Bar 1: written D5 w (sounds C5).
Properties: NOTE-1, PLY-4.

### F04-lyrics.dorico
Player: **Soprano**. Time signature 4/4.
Bar 1: C5 q, D5 q, E5 h. Bar 2: F5 w.
Lyrics (Shift+L on the first note): `Ky-` `ri-` `e`, then extend `e` over the F5 (select the syllable,
Alt+→ / Option+→ once, so it becomes a melisma).
Properties: LYR-1, LYR-2, LYR-3, LYR-4, TREE-6.

### F05-timebase.dorico
Player: **Flute**. Time signature 4/4 at bar 1, 3/4 at bar 3. Four bars, rests only
(Shift+B, `4`, Enter to add bars if needed).
- Rehearsal mark at bar 3 (select the bar-3 rest, Shift+A).
- Double barline at the start of bar 3 (Shift+B, `||`).
- System break at the start of bar 4 in the full score (select the bar-4 rest; Engrave mode, *Insert System Break*).
- Bar-number change at bar 4: start counting at 10 (Write › *Create Bar Number Change*, primary, number 10).
Properties: TIME-1, BAR-1, BAR-2, MARK-1, BRK-1.

### F06-cue.dorico
Players: **Flute**, **Oboe**. Time signature 4/4.
Flute bar 1–2: C5 q × 8. Oboe: rests.
Cue: select the oboe's bars 1–2, Shift+C, choose *Flute*, Enter.
Properties: CUE-1, CUE-2 (write test), CUE-3, TIME-4, LAY-2.

### F07-drums.dorico
Player: **Drum Set (Pop)**. Time signature 4/4.
Bar 1: kick on beats 1 and 3 (q), snare on 2 and 4 (q), closed hi-hat e × 8.
Bar 2: snare e-triplet (3 notes) on beat 1, closed hi-hat on beats 2 and 3 (q), open hi-hat on beat 4 (q).
Properties: KIT-1, KIT-2, NOTE-4, PT-1, PT-2, PLY-1.

### F08-chords.dorico
Players: **Piano**, **Double Bass**, **Violin**. Time signature 4/4. Two bars of rests.
Chord symbols: C at bar 1, G7 at bar 2 (Shift+Q on the piano).
Properties: PLY-2.

### F09-cross-staff.dorico
Made from F08: [`build/F09-cross-staff.steps.json`](build/F09-cross-staff.steps.json). Open a copy of
`F08-chords.dorico`, *Edit › Select All*, *Edit › Filter › Bottom Note or Single Notes*, *Edit › Staff ›
Cross to Staff Below* (macOS **Cmd+Shift+↓**, Windows **Ctrl+Shift+↓**), *Edit › Select None*, *File › Save*;
then `dorico-bridge anonymize`.
Result: in the piano, C4 (bar 1) and G3 (bar 2) are drawn on the lower staff; the other notes stay on the upper
staff.
Properties: NOTE-6.

### F10-ensemble.dorico
Builder: [`build/F10-ensemble.lua`](build/F10-ensemble.lua) (Hub: Empty, 4/4, 4 bars), then
[`build/F10-ensemble.steps.json`](build/F10-ensemble.steps.json) (chord symbols generated from all the
instruments, as for F08).
Players: **Flute**, **Violin**, **Soprano**, **Piano**, **Double Bass**. Time signature 4/4, four bars.
- Flute: C5 q, D5 e, E5 e, F♯5 q, G5 q | A5 h, B♭5 q, C6 q | C6 B5 A5 G5 F5 E5 D5 C5 (e) | C5 w.
- Violin: G4 h, A4 h | B4 q, C5 q, D5 h | E5 w | G4 h (then a rest).
- Soprano: C5 q, D5 q, E5 h | F5 w | E5 q, D5 q, C5 h | C5 w.
- Piano (upper staff): C4-E4-G4 h, F4-A4-C5 h | G3-B3-D4-F4 w | A3-C4-E4 h, D4-F4-A4 h | C4-E4-G4 w.
- Double bass (concert pitch): C2 h, F2 h | G2 w | A2 h, D2 h | C2 w.

Something for most editing commands to act on: several staves and instruments, single notes of several
durations, accidentals, chords, an eighth-note run. It is the fixture of dorico-bridge's command sweep
(`discover sweep`), which records what each Dorico command changes in the file.
Properties: none yet (experiments).

## Derived files

`experiments/run.py --write OUTDIR fixtures/*.dorico` produces edited copies of the fixtures for the
write experiments, with the expected outcome of each in `OUTDIR/README.txt`. They are not stored here;
they can always be generated again.
