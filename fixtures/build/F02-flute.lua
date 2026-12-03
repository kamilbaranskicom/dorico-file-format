-- F02-flute.dorico
-- Hub: Create New > Empty, time signature 4/4, 2 bars. Then Script > Run Script... this file.
-- Bar 1: C5 q, D5 e, E5 e, F#5 h. Bar 2: G5 w.
dofile((FX_DIR or debug.getinfo(1, "S").source:match("^@(.*/)")) .. "_lib.lua")
local _, v = FX.player("instrument.wind.flute")
FX.note(v[1], 0, 1, 72, "C")
FX.note(v[1], 1, {1, 2}, 74, "D")
FX.note(v[1], {3, 2}, {1, 2}, 76, "E")
FX.note(v[1], 2, 2, 78, "F")
FX.note(v[1], 4, 4, 79, "G")
if NO_SAVE then return "built" end
return FX.save("F02-flute.dorico")
