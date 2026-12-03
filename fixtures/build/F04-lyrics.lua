-- F04-lyrics.dorico
-- Hub: Create New > Empty, time signature 4/4, 2 bars. Then Script > Run Script... this file, then enter
-- the lyrics (by hand: select the first note, Shift+L, type "Ky-ri-e", Esc; or let dorico-bridge send
-- the commands in F04-lyrics.steps.json), then save as F04-lyrics.dorico.
-- Bar 1: C5 q, D5 q, E5 h. Bar 2: F5 w.
dofile((FX_DIR or debug.getinfo(1, "S").source:match("^@(.*/)")) .. "_lib.lua")
local _, v = FX.player("instrument.singers.soprano")
FX.note(v[1], 0, 1, 72, "C")
FX.note(v[1], 1, 1, 74, "D")
FX.note(v[1], 2, 2, 76, "E")
FX.note(v[1], 4, 4, 77, "F")
if NO_SAVE then return "built" end
return FX.save("F04-lyrics.dorico")
