-- Helpers for fixture builders. Dorico's built-in Lua (Script menu), Dorico 6.2.
-- A builder runs in a NEW project made in the Hub (Create New > Empty, time signature and bars as the
-- builder's header says). It adds players and music through Dorico's own scripting API and saves with
-- app:save(score, OUT). OUT is set by the caller; run by hand, the fixture goes next to this folder.
FX = {}
FX.app = DoApp.DoApp()
FX.score = FX.app.currentScore
FX.flow = FX.score.flows[1]
local RL, PS, MP, NN = DoCore.RhythmicLength, DoCore.MIDIPitchWithSpelling, DoCore.MIDIPitch, DoCore.NoteName
local LETTER = { C = 0, D = 1, E = 2, F = 3, G = 4, A = 5, B = 6 }
FX.RL = RL

-- Add a player with one instrument (library entity id, e.g. "instrument.wind.flute").
-- Returns the player and the voice streams created for it.
function FX.player(entity)
  local before = #FX.flow.voiceStreams
  local p = FX.score:addPlayer(entity, false, 0)
  local v = {}
  for i = before + 1, #FX.flow.voiceStreams do v[#v + 1] = FX.flow.voiceStreams[i] end
  return p, v
end

-- Note at position/duration in quarter notes ({n, d} rationals or numbers), concert MIDI pitch and letter.
local function rl(x) if type(x) == "table" then return RL(x[1], x[2]) end return RL(x) end
function FX.note(voice, pos, dur, pitch, letter)
  return voice:createNote(rl(pos), rl(dur), PS(MP(pitch), NN(LETTER[letter])))
end

-- Run a Dorico command (names and parameters: Remote Control API getcommands).
function FX.cmd(c) FX.app:doCommand(c) end

function FX.save(default_name)
  local out = OUT
  if not out then
    local dir = debug.getinfo(2, "S").source:match("^@(.*/)build/") or "./"
    out = dir .. default_name
  end
  assert(FX.app:save(FX.score, out), "save failed: " .. out)
  return out
end
