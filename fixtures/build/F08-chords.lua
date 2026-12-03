-- F08-chords.dorico
-- Hub: Create New > Empty, time signature 4/4, 2 bars. Then Script > Run Script... this file, then select
-- all and Write > Generate Chord Symbols from Selection (or let dorico-bridge send F08-chords.steps.json),
-- then save as F08-chords.dorico.
-- Piano: bar 1 C4-E4-G4 (w), bar 2 G3-B3-D4-F4 (w) -> chord symbols C and G7. Double bass and violin: rests.
dofile((FX_DIR or debug.getinfo(1, "S").source:match("^@(.*/)")) .. "_lib.lua")
local _, pv = FX.player("instrument.keyboard.piano")
for _, n in ipairs({ { 60, "C" }, { 64, "E" }, { 67, "G" } }) do FX.note(pv[1], 0, 4, n[1], n[2]) end
for _, n in ipairs({ { 55, "G" }, { 59, "B" }, { 62, "D" }, { 65, "F" } }) do FX.note(pv[1], 4, 4, n[1], n[2]) end
FX.player("instrument.strings.contrabass")
FX.player("instrument.strings.violin")
if NO_SAVE then return "built" end
return FX.save("F08-chords.dorico")
