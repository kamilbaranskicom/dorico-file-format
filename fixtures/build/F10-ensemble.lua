-- F10-ensemble.dorico
-- Hub: Create New > Empty, time signature 4/4, 4 bars. Then Script > Run Script... this file, then let
-- dorico-bridge send F10-ensemble.steps.json (or follow it by hand), then save as F10-ensemble.dorico.
-- A small ensemble with something for most editing commands to act on: single notes of several durations,
-- accidentals, chords, an eighth-note run, voices on several staves. Concert pitch; C4 = MIDI 60.
--   Flute:        C5 q, D5 e, E5 e, F#5 q, G5 q | A5 h, Bb5 q, C6 q | C6 B5 A5 G5 F5 E5 D5 C5 (e) | C5 w
--   Violin:       G4 h, A4 h | B4 q, C5 q, D5 h | E5 w | G4 h.
--   Soprano:      C5 q, D5 q, E5 h | F5 w | E5 q, D5 q, C5 h | C5 w
--   Piano:        C4-E4-G4 h, F4-A4-C5 h | G3-B3-D4-F4 w | A3-C4-E4 h, D4-F4-A4 h | C4-E4-G4 w
--   Double bass:  C2 h, F2 h | G2 w | A2 h, D2 h | C2 w
dofile((FX_DIR or debug.getinfo(1, "S").source:match("^@(.*/)")) .. "_lib.lua")

local _, fl = FX.player("instrument.wind.flute")
for _, n in ipairs({ { 0, 1, 72, "C" }, { 1, { 1, 2 }, 74, "D" }, { { 3, 2 }, { 1, 2 }, 76, "E" }, { 2, 1, 78, "F" },
                     { 3, 1, 79, "G" }, { 4, 2, 81, "A" }, { 6, 1, 82, "B" }, { 7, 1, 84, "C" } }) do
  FX.note(fl[1], n[1], n[2], n[3], n[4])
end
local run = { { 84, "C" }, { 83, "B" }, { 81, "A" }, { 79, "G" }, { 77, "F" }, { 76, "E" }, { 74, "D" }, { 72, "C" } }
for i, n in ipairs(run) do FX.note(fl[1], { 16 + i - 1, 2 }, { 1, 2 }, n[1], n[2]) end
FX.note(fl[1], 12, 4, 72, "C")

local _, vn = FX.player("instrument.strings.violin")
for _, n in ipairs({ { 0, 2, 67, "G" }, { 2, 2, 69, "A" }, { 4, 1, 71, "B" }, { 5, 1, 72, "C" }, { 6, 2, 74, "D" },
                     { 8, 4, 76, "E" }, { 12, 2, 67, "G" } }) do
  FX.note(vn[1], n[1], n[2], n[3], n[4])
end

local _, sp = FX.player("instrument.singers.soprano")
for _, n in ipairs({ { 0, 1, 72, "C" }, { 1, 1, 74, "D" }, { 2, 2, 76, "E" }, { 4, 4, 77, "F" }, { 8, 1, 76, "E" },
                     { 9, 1, 74, "D" }, { 10, 2, 72, "C" }, { 12, 4, 72, "C" } }) do
  FX.note(sp[1], n[1], n[2], n[3], n[4])
end

local _, pv = FX.player("instrument.keyboard.piano")
local chords = { { 0, 2, { { 60, "C" }, { 64, "E" }, { 67, "G" } } }, { 2, 2, { { 65, "F" }, { 69, "A" }, { 72, "C" } } },
                 { 4, 4, { { 55, "G" }, { 59, "B" }, { 62, "D" }, { 65, "F" } } },
                 { 8, 2, { { 57, "A" }, { 60, "C" }, { 64, "E" } } }, { 10, 2, { { 62, "D" }, { 65, "F" }, { 69, "A" } } },
                 { 12, 4, { { 60, "C" }, { 64, "E" }, { 67, "G" } } } }
for _, c in ipairs(chords) do
  for _, n in ipairs(c[3]) do FX.note(pv[1], c[1], c[2], n[1], n[2]) end
end

local _, cb = FX.player("instrument.strings.contrabass")
for _, n in ipairs({ { 0, 2, 36, "C" }, { 2, 2, 41, "F" }, { 4, 4, 43, "G" }, { 8, 2, 45, "A" }, { 10, 2, 38, "D" },
                     { 12, 4, 36, "C" } }) do
  FX.note(cb[1], n[1], n[2], n[3], n[4])
end

if NO_SAVE then return "built" end
return FX.save("F10-ensemble.dorico")
