#!/usr/bin/env python3
"""
Run the checks of SPEC.md against Dorico project files.

    python3 experiments/run.py FILE.dorico [FILE.dorico ...]     # read-only checks
    python3 experiments/run.py --fixtures                        # every fixtures/*.dorico
    python3 experiments/run.py --write OUTDIR FILE.dorico        # also write the edited copies used
                                                                  # by the "manual step" experiments
    python3 experiments/run.py --only ENC-6,TREE-4 FILE.dorico

Each check prints PASS, FAIL or SKIP with the property id. A FAIL on a file saved by a new Dorico version
means the property must be re-examined (see SPEC.md, "Status levels"). Write experiments produce files that
must be opened in Dorico; the expected outcome is printed next to each file and written to OUTDIR/README.txt.
Pure Python 3, no dependencies; uses reference/dorico_dtn.py.
"""
import argparse
import glob
import io
import os
import re
import struct
import sys
import zipfile
from fractions import Fraction
from xml.etree import ElementTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "reference"))
from dorico_dtn import Doc, parse, parse_xml, serialize, read_string_table, XML_MEMBERS  # noqa: E402

CHECKS = {}
WRITES = {}


def check(pid, fixtures=None):
    """Register a read-only check. fixtures: only run on files whose name starts with one of these."""
    def deco(f):
        CHECKS[pid] = (f, fixtures)
        return f
    return deco


def write(pid, fixtures=None):
    def deco(f):
        WRITES[pid] = (f, fixtures)
        return f
    return deco


class Skip(Exception):
    pass


class Ctx:
    """Lazy access to one project file."""
    def __init__(self, path):
        self.path = path
        self.name = os.path.basename(path)
        self.zip = zipfile.ZipFile(path)
        self._docs, self._raw = {}, {}

    def raw(self, member):
        if member not in self._raw:
            if member not in self.zip.namelist() and XML_MEMBERS.get(member) in self.zip.namelist():
                raise Skip("%s is stored as %s (XML variant, CONT-7)" % (member, XML_MEMBERS[member]))
            self._raw[member] = self.zip.read(member)
        return self._raw[member]

    def doc(self, member="score.dtn"):
        if member not in self._docs:
            self._docs[member] = Doc(self.path, member)
        return self._docs[member]

    def scoreinfo(self, tag):
        if "supplementary_data/scoreinfo/scoreinfo.xml" not in self.zip.namelist():
            return None                                           # missing in some files (CONT-1)
        s = self.raw("supplementary_data/scoreinfo/scoreinfo.xml").decode("utf-8")
        m = re.search(r"<%s>(.*?)</%s>" % (tag, tag), s)
        return m.group(1) if m else None

    def type_byte(self, member):
        raw = self.raw(member)
        _, p = read_string_table(raw, 8)
        _, p = read_string_table(raw, p)
        return raw[p + 4]

    def path_of(self, d, target):
        """Path string of a node (slow; for messages only)."""
        def rec(n, path):
            here = path + "/" + d.name(n) if path else d.name(n)
            if n is target:
                return here
            for c in d.children(n):
                r = rec(c, here)
                if r:
                    return r
        return rec(d.root, "")


MEMBERS = ("score.dtn", "scorelibrary.dtn")


def expect(cond, msg):
    if not cond:
        raise AssertionError(msg)


# ------------------------------------------------------------------------------------------- container

@check("CONT-1")
def _(c):
    names = set(c.zip.namelist())
    trees = {"score.xml", "scorelibrary.xml"} if "score.dtn" not in names and "score.xml" in names \
        else {"score.dtn", "scorelibrary.dtn"}                                            # CONT-7
    need = {"META-INF/container.xml"} | trees      # scoreinfo.xml is missing in some files (S1)
    expect(need <= names, "missing members: %s" % sorted(need - names))
    expect(c.zip.testzip() is None, "ZIP CRC error")
    return "%d members%s" % (len(names), "" if "supplementary_data/scoreinfo/scoreinfo.xml" in names
                             else ", no scoreinfo.xml")


@check("CONT-2")
def _(c):
    s = c.raw("META-INF/container.xml").decode("utf-8")
    root = "score.xml" if "score.dtn" not in c.zip.namelist() else "score.dtn"           # CONT-7
    expect(('full-path="%s"' % root) in s, "rootfile is not %s" % root)
    expect("application/vnd.steinberg.dorico-project" in s, "unexpected media type")


@check("CONT-3")
def _(c):
    if "supplementary_data/scoreinfo/scoreinfo.xml" not in c.zip.namelist():
        raise Skip("no scoreinfo.xml (CONT-1)")
    if c.raw("supplementary_data/scoreinfo/scoreinfo.xml").lstrip().split(b"?>")[-1].lstrip().startswith(b"<kScore"):
        raise Skip("scoreinfo.xml without version (written before Dorico 6.0)")
    cv, lv = c.scoreinfo("createdVersion"), c.scoreinfo("lastSavedVersion")
    expect(lv and re.fullmatch(r"\d+\.\d+\.\d+", lv), "no lastSavedVersion")
    return "created %s, last saved %s" % (cv, lv)


@check("CONT-7")
def _(c):
    names = c.zip.namelist()
    if "score.xml" not in names:
        raise Skip("not the XML variant")
    out = []
    for m, root in (("score.xml", "kScore"), ("scorelibrary.xml", "kScoreLibrary")):
        raw = c.zip.read(m)
        for e in ElementTree.fromstring(raw).iter():
            expect(set(e.attrib) <= {"array"} and e.get("array", "true") == "true",
                   "%s: unexpected attributes %s on %s" % (m, e.attrib, e.tag))
            expect(not len(e) or not (e.text or "").strip(), "%s: text in non-leaf %s" % (m, e.tag))
        _, K, V, recs, _ = parse_xml(raw)
        expect(K[recs[0][1]] == root, "%s: root is %s" % (m, K[recs[0][1]]))
        first = recs[recs[0][3][0]]
        expect(K[first[1]] == "fileVersion" and first[0] == "a", "%s: first child is not fileVersion" % m)
        kinds = {}
        for r in recs:
            kinds[r[0]] = kinds.get(r[0], 0) + 1
        out.append("%s %d records %s" % (m, len(recs), kinds))
    return "; ".join(out)


# ------------------------------------------------------------------------------------------- encoding

@check("ENC-1")
def _(c):
    for m in MEMBERS:
        expect(c.raw(m)[:8] == bytes.fromhex("0400000001000000"), "%s header %s" % (m, c.raw(m)[:8].hex()))


@check("ENC-2")
def _(c):
    out = []
    for m in MEMBERS:
        raw = c.raw(m)
        K, p = read_string_table(raw, 8)
        V, p = read_string_table(raw, p)
        expect(len(set(K)) == len(K), "%s: duplicate keys" % m)
        out.append("%s %d keys %d values (%d duplicate values)" % (m, len(K), len(V), len(V) - len(set(V))))
    return "; ".join(out)


@check("ENC-3")
def _(c):
    for m in MEMBERS:
        raw = c.raw(m)
        _, p = read_string_table(raw, 8)
        V, _ = read_string_table(raw, p)
        expect(V and V[0] == "", "%s: value 0 is %r" % (m, V[0] if V else None))


@check("ENC-4")
def _(c):
    out = []
    for m in MEMBERS:
        h, K, V, recs, T = parse(c.raw(m))     # raises on unknown type bytes or count mismatch
        kinds = {}
        for r in recs:
            kinds[r[0]] = kinds.get(r[0], 0) + 1
        out.append("%s %d records %s" % (m, len(recs), kinds))
    return "; ".join(out)


@check("ENC-5")
def _(c):
    return "T(score)=%02x T(library)=%02x" % (c.type_byte("score.dtn"), c.type_byte("scorelibrary.dtn"))


@check("ENC-6")
def _(c):
    for m in MEMBERS:
        t = c.type_byte(m)
        expect(t % 4 == 2, "%s: T=%02x, T %% 4 = %d" % (m, t, t % 4))


@check("ENC-7")
def _(c):
    for m in MEMBERS:
        _, _, _, recs, _ = parse(c.raw(m))
        bad = [i for i, r in enumerate(recs) if r[0] != "a" and r[2] != 0]
        expect(not bad, "%s: %d records with z != 0 (first id %d)" % (m, len(bad), bad[0] if bad else -1))


@check("ENC-8")
def _(c):
    for m in MEMBERS:
        _, _, _, recs, _ = parse(c.raw(m))
        order, stack = [], [0]
        while stack:
            i = stack.pop()
            order.append(i)
            if recs[i][0] in "nl":
                expect(all(k > i for k in recs[i][3]), "%s: record %d has a backward child id" % (m, i))
                stack.extend(reversed(recs[i][3]))
        expect(order == list(range(len(recs))), "%s: ids are not pre-order positions" % m)


@check("ENC-9")
def _(c):
    for m in MEMBERS:
        raw = c.raw(m)
        expect(serialize(*parse(raw)) == raw, "%s: round trip differs" % m)


# ------------------------------------------------------------------------------------------- tree

@check("TREE-1")
def _(c):
    d = c.doc()
    for path in ("scorePlayers", "flows", "layouts"):
        n = d.child(d.root, path)
        expect(n is not None, "kScore/%s missing" % path)
        a = d.child(n, "array")
        expect(a is not None and a[0] in "le", "kScore/%s/array is not a list" % path)


@check("TREE-2")
def _(c):
    d = c.doc()
    bad, n = [], 0
    for f in flows(d):
        for inst in blocks_of(d, f).values():
            for _, b in inst:
                for e in events(d, b):
                    for k in ("position", "duration"):
                        v = d.get(e, k)
                        n += 1
                        if v is None or not re.fullmatch(r"-?\d+(/\d+)?", v):
                            bad.append((d.name(e), k, v))
    expect(not bad, "non-rational event positions/durations: %r" % bad[:5])
    return "%d values" % n


@check("TREE-4")
def _(c):
    d = c.doc()
    gen = d.child(d.root, "idGenerators")
    expect(gen is not None, "no idGenerators")
    attr = {"instrument": "instrumentID", "player": "playerID", "layout": "layoutID", "flow": "flowID",
            "event": "eventID", "eventStream": "streamID", "blockInstance": "blockInstanceID",
            "block": "blockID", "stave": "staveID"}
    low = []
    for g, a in attr.items():
        v = d.get(gen, g)
        if v is None:
            continue
        top = d.max_id(a)
        if int(v) <= top:
            low.append("%s=%s but max %s=%d" % (g, v, a, top))
    expect(not low, "; ".join(low))
    return "%d counters" % len(d.children(gen))


@check("TREE-6")
def _(c):
    d = c.doc()
    for t in d.find("array"):
        ids = [d.get(e, "elementID") for e in d.children(t)]
        ids = [int(i) for i in ids if i is not None]
        expect(len(ids) == len(set(ids)), "duplicate elementIDs in one table")


@check("TREE-7")
def _(c):
    return "fileVersion %s, lastSavedVersion %s" % (c.doc().get(c.doc().root, "fileVersion"), c.scoreinfo("lastSavedVersion"))


@check("MAP-1")
def _(c):
    d = c.doc()
    expect(d.name(d.root) == "kScore", "root is %s" % d.name(d.root))
    names = [d.name(x) for x in d.children(d.root)]
    need = ["fileVersion", "idGenerators", "scorePlayers", "flows", "layouts", "library"]
    expect(all(n in names for n in need), "missing: %s" % [n for n in need if n not in names])
    return ", ".join(names)


# ------------------------------------------------------------------------------------------- time

def streams(d, flow):
    return {d.get(s, "streamID"): d.get(s, "eventStreamType")
            for s in d.children(d.child(d.child(flow, "eventStreams"), "array"))}


def blocks_of(d, flow):
    """streamID -> list of (instance position, block node)."""
    blocks = {d.get(b, "blockID"): b for b in d.children(d.child(d.child(flow, "blocks"), "array"))}
    out = {}
    for bi in d.children(d.child(d.child(flow, "blockInstances"), "array")):
        out.setdefault(d.get(bi, "streamID"), []).append((Fraction(d.get(bi, "position")), blocks[d.get(bi, "blockID")]))
    return out


def events(d, block):
    ev = d.child(block, "events")
    return d.children(ev) if ev is not None else []


def flows(d):
    return d.children(d.child(d.child(d.root, "flows"), "array"))


@check("TIME-2")
def _(c):
    d = c.doc()
    known = {"kGlobalTimebaseStream", "kPlayerStream", "kInstrumentStaveStream", "kVoiceStream", "kAutomationStream"}
    for f in flows(d):
        types = list(streams(d, f).values())
        expect(types.count("kGlobalTimebaseStream") == 1, "flow without exactly one time-base stream")
        expect(set(types) <= known, "unknown stream types %s" % (set(types) - known))


@check("TIME-3")
def _(c):
    d = c.doc()
    multi = 0
    for f in flows(d):
        for sid, inst in blocks_of(d, f).items():
            if len(inst) != 1 or inst[0][0] != 0:
                multi += 1
    expect(multi == 0, "%d streams with several or shifted block instances" % multi)


@check("TIME-5")
def _(c):
    d = c.doc()
    first = ["eventID", "position", "secondaryPosition", "duration", "secondaryEndOffset", "propertyTable"]
    n = 0
    for f in flows(d):
        for inst in blocks_of(d, f).values():
            for _, b in inst:
                for e in events(d, b):
                    names = [d.name(x) for x in d.children(e)][:6]
                    expect(names == first, "%s starts with %s" % (d.name(e), names))
                    n += 1
    return "%d events" % n


@check("TIME-6")
def _(c):
    d = c.doc()
    for f in flows(d):
        for inst in blocks_of(d, f).values():
            for _, b in inst:
                pos = [Fraction(d.get(e, "position")) for e in events(d, b)]
                expect(pos == sorted(pos), "unsorted events in block %s" % d.get(b, "blockID"))


# ------------------------------------------------------------------------------------------- notes

def notes(d):
    out = []
    for f in flows(d):
        for inst in blocks_of(d, f).values():
            for p0, b in inst:
                for e in events(d, b):
                    if d.name(e) == "NoteEventDefinition":
                        out.append(e)
    return out


def prop(d, e, ptype):
    pt = d.child(e, "propertyTable")
    ent = d.child(pt, "entries") if pt is not None else None
    for x in (d.children(ent) if ent is not None else []):
        if d.get(x, "propertyType") == ptype:
            return d.get(x, "value")


@check("NOTE-1", fixtures=["F03"])
def _(c):
    d = c.doc()
    p = [d.get(e, "pitch") for e in notes(d)]
    expect(p == ["72"], "expected one note with pitch 72 (written D5 for B-flat clarinet), got %s" % p)


@check("NOTE-2", fixtures=["F02"])
def _(c):
    d = c.doc()
    got = [(d.get(e, "pitch"), prop(d, e, "kNoteSpelling")) for e in notes(d)]
    expect(all(s is not None for _, s in got), "notes without kNoteSpelling: %s" % got)
    return str(got)


@check("NOTE-5")
def _(c):
    d = c.doc()
    found = []
    for e in notes(d):
        v = prop(d, e, "kNoteVelocity")
        if v is None:
            continue
        m = re.fullmatch(r"int:\s*(\d+)", v)
        expect(m is not None and 1 <= int(m.group(1)) <= 127, "unexpected kNoteVelocity value %r" % v)
        found.append((d.get(e, "eventID"), int(m.group(1))))
    if not found:
        raise Skip("no kNoteVelocity overrides in this file")
    return "%d velocity override(s): %s" % (len(found), found[:10])


@check("NOTE-6")
def _(c):
    d = c.doc()
    notes = moved = 0
    for f in flows(d):
        own, staves = {}, set()
        for s in d.find("staveStreamInfo", f):
            staves.add(d.get(s, "staveID"))
        for v in d.find("voiceStreamInfo", f):
            own[d.get(v, "voiceStreamID")] = d.get(v, "defaultLogicalStaveID")
        for sid, inst in blocks_of(d, f).items():
            for _, b in inst:
                for e in events(d, b):
                    if d.name(e) != "NoteEventDefinition":
                        continue
                    ov = d.get(e, "logicalStaveIDOverride")
                    expect(ov is not None, "note %s without logicalStaveIDOverride" % d.get(e, "eventID"))
                    expect(ov == "-1" or ov in staves, "note %s: override %s is not a staveID" % (d.get(e, "eventID"), ov))
                    notes += 1
                    moved += ov not in ("-1", own.get(sid))
    if not notes:
        raise Skip("no notes")
    return "%d notes, %d on another staff" % (notes, moved)


@check("LYR-1", fixtures=["F04"])
def _(c):
    d = c.doc()
    els = d.find("LyricElementDefinition")
    texts = [(d.get(e, "text"), d.get(e, "syllableType")) for e in els]
    expect(len(els) == 3, "expected 3 lyric elements, got %s" % texts)
    return str(texts)


@check("LYR-2", fixtures=["F04"])
def _(c):
    d = c.doc()
    durs = [d.get(e, "duration") for e in d.find("LyricEventDefinition")]
    expect(durs[:2] == ["0", "0"] and Fraction(durs[2]) > 0, "durations %s; expected 0, 0, >0 (melisma)" % durs)


@check("CUE-1", fixtures=["F06"])
def _(c):
    d = c.doc()
    cues = d.find("CueEventDefinition")
    expect(len(cues) == 1, "expected one cue, got %d" % len(cues))
    expect(prop(d, cues[0], "kCuedStave") is not None, "cue without kCuedStave")
    return "kCuedStave=%s" % prop(d, cues[0], "kCuedStave")


@check("MARK-1", fixtures=["F05"])
def _(c):
    d = c.doc()
    m = d.find("RehearsalMarkEventDefinition")
    expect(len(m) == 1 and d.get(m[0], "position") == "8", "expected one rehearsal mark at position 8 (bar 3)")


@check("BRK-1", fixtures=["F05"])
def _(c):
    d = c.doc()
    b = d.find("BreakEventDefinition")
    expect(len(b) == 1 and d.get(b[0], "breakType") == "kSystemBreak", "expected one system break")
    return "position %s" % d.get(b[0], "position")


@check("KIT-1", fixtures=["F07"])
def _(c):
    d = c.doc()
    p = {d.get(e, "pitch") for e in notes(d)}
    expect(p == {"71"}, "kit note pitches %s, expected only 71" % p)


@check("PLY-2", fixtures=["F08"])
def _(c):
    d = c.doc()
    vis = {d.get(p, "displayName"): d.get(p, "chordSymbolPlayerInstrumentVisibility")
           for p in d.children(d.child(d.child(d.root, "scorePlayers"), "array"))}
    return str(vis)


@check("PLY-5")
def _(c):
    d = c.doc()
    sp_ids = [d.get(p, "playerID") for p in d.children(d.child(d.child(d.root, "scorePlayers"), "array"))]
    spg = d.child(d.root, "scorePlayerGroups")
    expect(spg is not None, "no scorePlayerGroups")
    groups = d.children(d.child(spg, "array"))
    expect(any(d.get(g, "groupID") == "-1" for g in groups), "no ungrouped root group (-1)")
    seen = []
    for g in groups:
        pids = [x.strip() for x in (d.get(g, "playerIDs") or "").split(",") if x.strip()]
        seen.extend(pids)
    expect(len(seen) == len(set(seen)), "duplicate playerIDs across scorePlayerGroups: %s" % seen)
    expect(set(seen) == set(sp_ids), "scorePlayerGroups %s != scorePlayers %s" % (seen, sp_ids))
    return "%d group(s), %d players" % (len(groups), len(seen))


@check("CHORD-1", fixtures=["F08"])
def _(c):
    d = c.doc()
    ev = d.find("ChordSymbolEventDefinition")
    def first(e, name):
        for x in d.walk(e):
            if x[0] == "a" and d.name(x) == name:
                return d.val(x)
    got = [(d.get(e, "position"), first(e, "noteName"), first(e, "quality"), first(e, "interval")) for e in ev]
    expect(got == [("0", "C", "kMajor", "kNone"), ("4", "G", "kMajor", "k7")], "chord symbols %s" % got)
    return str(got)


@check("CHORD-5", fixtures=["F08"])
def _(c):
    d = c.doc()
    evs = d.find("ChordSymbolEventDefinition")
    expect(evs, "no ChordSymbolEventDefinition")
    slash_cnt = 0
    for e in evs:
        pc = d.child(d.child(e, "chordSymbolData"), "primaryChord")
        expect(pc is not None and d.child(pc, "definition") is not None and d.child(pc, "root") is not None,
               "malformed primaryChord")
        ab = d.child(pc, "alteredBass")
        if ab is not None:
            expect(d.get(ab, "noteName") and d.get(ab, "accidentalType"), "incomplete alteredBass")
            slash_cnt += 1
    return "%d chord(s), %d slash" % (len(evs), slash_cnt)


@check("CHORD-6", fixtures=["F08"])
def _(c):
    d = c.doc()
    opts = d.find("chordSymbolEngravingOptions")
    expect(len(opts) == 1, "expected 1 chordSymbolEngravingOptions, got %d" % len(opts))
    val = d.get(opts[0], "openFifthAppearance")
    expect(val in ("kOmit3", "k5"), "unexpected openFifthAppearance: %r" % val)
    return "openFifthAppearance=%s" % val


@check("DYN-1")
def _(c):
    d = c.doc()
    evs = d.find("DynamicGroupEventDefinition")
    if not evs:
        raise Skip("no DynamicGroupEventDefinition in this file")
    els = {d.get(x, "elementID") for x in d.find("DynamicGroupElementDefinition")}
    missing = [d.get(e, "dynamicGroupID") for e in evs if d.get(e, "dynamicGroupID") not in els]
    expect(not missing, "dangling dynamicGroupIDs: %s" % missing[:10])
    return "%d dynamic events -> %d elements" % (len(evs), len(els))


@check("DYN-2")
def _(c):
    d = c.doc()
    els = d.find("DynamicGroupElementDefinition")
    if not els:
        raise Skip("no DynamicGroupElementDefinition in this file")
    imm = grad = comb = force = 0
    for el in els:
        subs = d.child(el, "subElements")
        expect(subs is not None, "DynamicGroupElementDefinition without subElements")
        for sub in d.children(subs):
            nm = d.name(sub)
            if nm == "ImmediateChangeDynamicDefinition":
                expect(d.get(sub, "intensity") is not None, "ImmediateChangeDynamicDefinition without intensity")
                imm += 1
            elif nm == "GradualChangeDynamicDefinition":
                expect(d.get(sub, "direction") is not None, "GradualChangeDynamicDefinition without direction")
                grad += 1
            elif nm == "CombinedDynamicDefinition":
                expect(d.get(sub, "direction") is not None and d.get(sub, "startIntensity") is not None,
                       "CombinedDynamicDefinition missing direction or startIntensity")
                comb += 1
            elif nm == "ForceDynamicDefinition":
                expect(d.get(sub, "type") is not None and d.get(sub, "intensityLevel") is not None,
                       "ForceDynamicDefinition missing type or intensityLevel")
                force += 1
    return "%d elements (%d immediate, %d gradual, %d combined, %d force)" % (len(els), imm, grad, comb, force)


@check("DYN-3")
def _(c):
    d = c.doc()
    if not d.find("DynamicGroupEventDefinition"):
        raise Skip("no DynamicGroupEventDefinition in this file")
    total_groups = linked = 0
    for f in flows(d):
        evs = d.find("DynamicGroupEventDefinition", f)
        if not evs:
            continue
        by_el = {}
        for e in evs:
            by_el.setdefault(d.get(e, "dynamicGroupID"), set()).add(d.get(e, "eventID"))
        els = {d.get(x, "elementID"): x for x in d.find("DynamicGroupElementDefinition", f)}
        for gid, eids in by_el.items():
            el = els.get(gid)
            expect(el is not None, "dangling dynamicGroupID %r" % gid)
            refs = {x.strip() for x in (d.get(el, "referencingEventIDs") or "").split(",") if x.strip()}
            expect(eids <= refs, "dynamic element %s referencingEventIDs %s misses %s" % (gid, refs, eids - refs))
            total_groups += 1
            if len(eids) > 1:
                linked += 1
    return "%d dynamic groups (%d linked across multiple events)" % (total_groups, linked)


@check("SLUR-1")
def _(c):
    d = c.doc()
    evs = d.find("SlurEventDefinition")
    if not evs:
        raise Skip("no SlurEventDefinition in this file")
    els = {d.get(x, "elementID") for x in d.find("SlurElementDefinition")}
    missing = [d.get(e, "slurElementID") for e in evs if d.get(e, "slurElementID") not in els]
    expect(not missing, "dangling slurElementIDs: %s" % missing[:10])
    return "%d slur events -> %d elements" % (len(evs), len(els))


@check("ART-1")
def _(c):
    d = c.doc()
    props = {"kArticulationDuration", "kArticulationForce",
             "kNoteOutwardJazzArticulationType", "kNoteInwardJazzArticulationType"}
    cnt = 0
    for e in d.find("NoteEventDefinition"):
        pt = d.child(e, "propertyTable")
        for en in d.children(d.child(pt, "entries")) if pt is not None else []:
            if d.get(en, "propertyType") in props:
                v = d.get(en, "value") or ""
                expect(v.startswith('string: "k'), "unexpected articulation value %r" % v)
                cnt += 1
    if not cnt:
        raise Skip("no note articulation overrides in this file")
    return "%d articulation overrides" % cnt


@check("KEY-1")
def _(c):
    d = c.doc()
    evs = d.find("TonalityDivisionEventDefinition")
    if not evs:
        raise Skip("no TonalityDivisionEventDefinition in this file")
    els = {}
    for el in d.find("TonalityDivisionElementDefinition"):
        els[d.get(el, "elementID")] = el
    missing = []
    for e in evs:
        tid = d.get(e, "tonalityDivisionElementID")
        if tid not in els:
            missing.append(tid)
        else:
            ks = d.child(d.child(els[tid], "tonalityDivisionData"), "keySignature")
            expect(ks is not None and d.child(ks, "root") is not None, "malformed keySignature in element %s" % tid)
    expect(not missing, "dangling tonalityDivisionElementIDs: %s" % missing[:10])
    return "%d key events -> %d elements" % (len(evs), len(els))


@check("TEMPO-1")
def _(c):
    d = c.doc()
    imm = d.find("ImmediateTempoChangeEventDefinition")
    grad = d.find("GradualTempoChangeEventDefinition")
    if not imm and not grad:
        raise Skip("no tempo change events in this file")
    for e in imm:
        dt = d.child(e, "data")
        expect(dt is not None and d.get(dt, "type") is not None, "ImmediateTempoChange without data/type")
    for e in grad:
        dt = d.child(e, "data")
        expect(dt is not None and d.get(dt, "finalTempoPercent") is not None, "GradualTempoChange without finalTempoPercent")
    return "%d immediate, %d gradual tempo events" % (len(imm), len(grad))


@check("CLEF-1")
def _(c):
    d = c.doc()
    evs = d.find("ClefEventDefinition")
    if not evs:
        raise Skip("no ClefEventDefinition in this file")
    for e in evs:
        eids = d.child(e, "entityIDs")
        expect(eids is not None and d.get(eids, "idForTransposingLayouts") is not None,
               "ClefEventDefinition without idForTransposingLayouts")
    return "%d clef events" % len(evs)


@check("REP-1")
def _(c):
    d = c.doc()
    markers = d.find("RepeatMarkerEventDefinition")
    endings = d.find("RepeatEndingLineEventDefinition")
    if not markers and not endings:
        raise Skip("no repeat markers or endings in this file")
    for m in markers:
        st = d.get(m, "sectionType")
        jq = d.child(m, "jumpTypeAndQualification")
        jt = d.get(jq, "jumpType") if jq is not None else None
        expect(st or jt, "RepeatMarkerEventDefinition %s missing sectionType and jumpType" % d.get(m, "eventID"))
    for e in endings:
        expect(Fraction(d.get(e, "duration") or "0") > 0, "RepeatEndingLineEventDefinition %s non-positive duration" % d.get(e, "eventID"))
    return "%d repeat markers, %d endings" % (len(markers), len(endings))


@check("PAUSE-1")
def _(c):
    d = c.doc()
    evs = d.find("PauseEventDefinition")
    if not evs:
        raise Skip("no PauseEventDefinition in this file")
    for e in evs:
        pd = d.child(e, "pauseData")
        expect(pd is not None and d.get(pd, "pauseType") is not None,
               "PauseEventDefinition %s without pauseData/pauseType" % d.get(e, "eventID"))
    return "%d pause events" % len(evs)


@check("OTT-1")
def _(c):
    d = c.doc()
    evs = d.find("OttavaLineEventDefinition")
    if not evs:
        raise Skip("no OttavaLineEventDefinition in this file")
    for e in evs:
        eid = d.get(e, "entityID") or ""
        expect(eid.startswith("line.ottava."), "unexpected OttavaLineEventDefinition entityID %r" % eid)
        expect(Fraction(d.get(e, "duration") or "0") > 0, "OttavaLineEventDefinition %s non-positive duration" % d.get(e, "eventID"))
    return "%d ottava lines" % len(evs)


@check("PED-1")
def _(c):
    d = c.doc()
    evs = d.find("PedalLineEventDefinition")
    if not evs:
        raise Skip("no PedalLineEventDefinition in this file")
    for e in evs:
        expect(d.get(e, "pedalLineType") is not None, "PedalLineEventDefinition %s without pedalLineType" % d.get(e, "eventID"))
    return "%d pedal lines" % len(evs)


@check("TREE-3")
def _(c):
    d = c.doc()
    ctx = {"global": 0, "local": 0, "other": 0}
    for e in d.find("entry"):
        cx = d.child(e, "context")
        if cx is None:
            continue
        v = d.get(cx, "layoutIDWithFrameChainID") or ""
        ctx["global" if v.startswith("steamVariantList:list: {int: -1}") else "local" if v.startswith("steamVariantList:list: {int:") else "other"] += 1
    return str(ctx)


@write("CHORD-2/TREE-3", fixtures=["F08"])
def _(c, out):
    d = c.doc()
    for e in d.find("ChordSymbolEventDefinition"):
        ent = d.list_of(d.child(e, "propertyTable"), "entries")
        for off in ("2:0:0:0", "2:2:0:0"):
            ent.append(d.Node("entry", [
                d.A("propertyType", "kChordSymbolEraseBackground"), d.A("value", "null: "),
                d.Node("context", [d.A("layoutIDWithFrameChainID", "steamVariantList:list: {int: -1}, {int: -1}, {bool: false}"),
                                   d.A("blockInstanceID", "-1"), d.A("propertyOffset", 'string: "%s"' % off),
                                   d.A("assignedStaveType", "kNormal")])]))
    d.save(out)
    return "Both chord symbols have Erase background switched on in every layout (Properties panel shows it set globally)."


@check("LAY-3")
def _(c):
    d = c.doc()
    out = []
    for l in d.find("layout"):
        lo = d.child(l, "layoutOptions")
        ps, bn = d.child(lo, "pageSizeAndMarginOptions"), d.child(lo, "barNumberLayoutOptions")
        assert ps is not None and bn is not None, "layout %s lacks page size or bar number options" % d.get(l, "layoutName")
        w, h = float(d.get(ps, "pageWidth")), float(d.get(ps, "pageHeight"))
        assert 100 < w < 3000 and 100 < h < 3000, (w, h)
        assert d.get(bn, "barNumberFrequency").startswith("k")
        out.append("%s %gx%g %s" % (d.get(l, "layoutName"), w, h, d.get(bn, "barNumberFrequency")))
    return "; ".join(out)


@check("LAY-5")
def _(c):
    d = c.doc()
    sets = {d.get(s, "entityID") for s in d.find("PagePairDefinitionSetDefinition")}
    for l in d.find("layout"):
        sid = d.get(d.child(l, "layoutOptions"), "pagePairSetEntityID")
        assert sid in sets, "layout %s uses unknown page set %s" % (d.get(l, "layoutName"), sid)
    tokens = set()
    for x in d.walk():
        if x[0] == "a" and d.name(x) == "content":
            tokens |= set(re.findall(r"\{@([^{}@]*)@\}", d.val(x) or ""))
    assert tokens, "no tokens in text frames"
    return ", ".join(sorted(tokens))


@check("LAY-7")
def _(c):
    d = c.doc()
    found = []
    for l in d.find("layout"):
        sa = d.child(l, "spacingAdjustments")
        if sa is None or sa[0] == "e":
            continue
        for si in d.find("systemIndents", sa):
            pos, li, ri = d.get(si, "position"), d.get(si, "leftIndent"), d.get(si, "rightIndent")
            expect(pos is not None and re.fullmatch(r"-?\d+(/\d+)?", pos), "bad systemIndents position %r" % pos)
            expect(li is not None and ri is not None, "missing leftIndent/rightIndent")
            found.append((d.get(l, "layoutName"), pos, li, ri))
    if not found:
        raise Skip("no systemIndents in this file")
    return "%d indents: %s" % (len(found), found[:4])


@check("LAY-8")
def _(c):
    d = c.doc()
    lays = d.children(d.child(d.child(d.root, "layouts"), "array"))
    expect(lays, "no layouts")
    if all(d.get(l, "layoutNumber") is None for l in lays):
        raise Skip("no layoutNumber in this file (fileVersion %s)" % d.get(d.root, "fileVersion"))
    nums = []
    for l in lays:
        num = d.get(l, "layoutNumber")
        expect(num is not None and num.isdigit() and int(num) >= 1, "bad layoutNumber %r" % num)
        expect(d.get(l, "useCustomPlayerOrder") in ("true", "false"), "missing useCustomPlayerOrder")
        nums.append("%s:%s" % (num, d.get(l, "layoutName")))
    return ", ".join(nums[:6])


@check("INFO-1")
def _(c):
    d = c.doc()
    info = next(n for n in d.find("info") if d.child(n, "title") is not None)
    for f in ("title", "composer", "lyricist", "copyright"):
        assert d.child(info, f) is not None, f
    assert all(d.child(fl, "flowInfo") is not None for fl in d.find("flow"))
    return "title=%r" % d.get(info, "title")


@check("LIB-1")
def _(c):
    d = c.doc("scorelibrary.dtn")
    expect(d.name(d.root) == "kScoreLibrary", "library root is %s" % d.name(d.root))


@check("LIB-7")
def _(c):
    n = rests = 0
    for member in MEMBERS:
        d = c.doc(member)
        for x in d.walk():
            if x[0] != "n":
                continue
            for key in ("compositeID", "compositeEntityID"):
                v = d.get(x, key)
                if v is not None:
                    n += 1
                    expect(v.startswith("comp."), "%s %r does not start with comp." % (key, v))
            if d.name(x) == "RestDefinition":
                eid, comp = d.get(x, "entityID"), d.get(x, "compositeID")
                if eid and comp is not None and "." in eid:
                    rests += 1
                    expect(comp == "comp." + eid.split(".", 1)[1], "rest %s has compositeID %s" % (eid, comp))
    if not n:
        raise Skip("no composite ids")
    return "%d composite ids, %d rest definitions" % (n, rests)


@check("LAY-9")
def _(c):
    d = c.doc()
    n = 0
    for fc in d.find("frameChainDefinitions"):
        ids = [d.get(x, "frameChainDefinitionID") for x in d.walk(fc)
               if x[0] == "n" and d.get(x, "frameChainDefinitionID") is not None]
        n += 1
        expect(len(ids) == len(set(ids)), "repeated frameChainDefinitionID in one frameChainDefinitions")
    if not n:
        raise Skip("no frameChainDefinitions")
    return "%d frameChainDefinitions" % n


@check("PLAY-1")
def _(c):
    d = c.doc()
    n = 0
    for pr in d.find("pluginRackContents"):
        lst = d.child(pr, "entries")
        for i, e in enumerate(d.children(lst) if lst is not None else []):
            s = d.get(e, "slotID")
            if s is not None:
                n += 1
                expect(s == str(i), "slotID %s at position %d" % (s, i))
    if not n:
        raise Skip("no plugin rack entries")
    return "%d slots" % n


# ------------------------------------------------------------------------------------------- other notations (section 20)

def records_of(c, *kinds):
    """Records of these kinds, or SKIP."""
    out = [e for k in kinds for e in c.doc().find(k)]
    if not out:
        raise Skip("no %s in this file" % " / ".join(kinds))
    return out


def entries_of(c, name):
    """[(owner record, value)] of every propertyTable entry of this type, or SKIP."""
    d, out = c.doc(), []
    for x in d.walk():
        t = d.child(x, "propertyTable")
        es = d.child(t, "entries") if t is not None else None
        for e in d.children(es) if es is not None else []:
            if d.get(e, "propertyType") == name:
                out.append((x, d.get(e, "value") or ""))
    if not out:
        raise Skip("no %s in this file" % name)
    return out


def long_enough(d, e):
    expect(Fraction(d.get(e, "duration") or "0") > 0, "%s %s: duration not positive" % (d.name(e), d.get(e, "eventID")))


@check("LINE-1")
def _(c):
    d = c.doc()
    evs = records_of(c, "HorizontalLineEventDefinition", "VerticalLineEventDefinition")
    for e in evs:
        expect((d.get(e, "lineStyleEntityID") or "").startswith("linestyle."), "line %s: style %r" % (d.get(e, "eventID"), d.get(e, "lineStyleEntityID")))
        if d.name(e).startswith("Horizontal"):
            for k in ("startAttachmentType", "endAttachmentType"):
                expect(d.get(e, k) in ("kRhythmicPosition", "kNote", "kBarline"), "line %s: %s %r" % (d.get(e, "eventID"), k, d.get(e, k)))
    return "%d lines" % len(evs)


@check("HARP-1")
def _(c):
    d = c.doc()
    evs = records_of(c, "HarpPedalEventDefinition")
    for e in evs:
        s = d.child(e, "pedalSettings")
        for p in "cdefgab":
            v = d.get(s, p + "Pedal") if s is not None else None
            expect(v in ("kTop", "kMiddle", "kBottom"), "diagram %s: %sPedal %r" % (d.get(e, "eventID"), p, v))
    return "%d diagrams" % len(evs)


@check("GLISS-1")
def _(c):
    d = c.doc()
    evs = records_of(c, "GlissandoLineEventDefinition")
    for e in evs:
        long_enough(d, e)
        expect(d.get(e, "fromNoteEventAndBlockInstanceIDs") and d.get(e, "toNoteEventAndBlockInstanceIDs"), "glissando %s without its notes" % d.get(e, "eventID"))
    return "%d glissandi" % len(evs)


@check("ARP-1")
def _(c):
    d = c.doc()
    evs = records_of(c, "ArpeggioEventDefinition")
    for e in evs:
        expect(d.get(e, "arpeggioType") in ("kUpArpeggio", "kDownArpeggio", "kNoArpeggio", "kSlurArpeggio"), "arpeggioType %r" % d.get(e, "arpeggioType"))
    return "%d arpeggio signs" % len(evs)


@check("TRILL-1")
def _(c):
    vals = entries_of(c, "kTrillInterval")
    for _e, v in vals:
        expect(re.match(r'^list: \{string: "-?\d+(/\d+)?"\}, \{int: -?\d+\}$', v), "kTrillInterval %r" % v)
    return "%d intervals" % len(vals)


@check("GRACE-1")
def _(c):
    d = c.doc()
    evs = records_of(c, "GraceNoteEventDefinition")
    for e in evs:
        expect(d.get(e, "duration") == "0", "grace note %s: duration %r" % (d.get(e, "eventID"), d.get(e, "duration")))
        expect(all(d.get(e, k) is not None for k in ("pitch", "notatedDuration", "slashed")), "grace note %s: a field is missing" % d.get(e, "eventID"))
    return "%d grace notes" % len(evs)


@check("BREP-1")
def _(c):
    d = c.doc()
    evs = records_of(c, "GenerativeBarRepeatEventDefinition")
    for e in evs:
        long_enough(d, e)
        expect(all(d.get(e, k) for k in ("numberOfBarsToRepeat", "barGroupingMultiple", "numberBarsOnly")), "bar repeat %s: a field is missing" % d.get(e, "eventID"))
    return "%d regions" % len(evs)


@check("SLASH-1")
def _(c):
    evs = records_of(c, "GenerativeSlashEventDefinition")
    for e in evs:
        long_enough(c.doc(), e)
    return "%d regions" % len(evs)


@check("FEEL-1")
def _(c):
    d = c.doc()
    evs = records_of(c, "RhythmicFeelEventDefinition")
    for e in evs:
        v = d.get(e, "feelEntityID") or ""
        expect(not v or v.startswith("rhythmicfeel."), "feelEntityID %r" % v)
    return "%d feels" % len(evs)


@check("GTR-1")
def _(c):
    vals = entries_of(c, "kNoteGuitarTechnique")
    for _e, v in vals:
        expect(re.search(r'"(kHammerOn|kPullOff|kTap|kLeftHandTap)"', v), "kNoteGuitarTechnique %r" % v)
    return "%d notes" % len(vals)


@check("GTR-2")
def _(c):
    d, n = c.doc(), 0
    for f in d.find("frettedInstrumentData", d.child(d.root, "scorePlayers")):
        t, s = d.find("stringTuning", f), d.find("string", f)
        if not t and not s:
            continue
        expect(len(t) == len(s), "%d tunings, %d strings" % (len(t), len(s)))
        for x in t:
            Fraction(d.get(x, "openRationalMIDIPitch"))
        n += 1
    if not n:
        raise Skip("no fretted instrument in this file")
    return "%d instruments" % n


@check("HARM-1")
def _(c):
    vals = entries_of(c, "kNoteHarmonicType")
    for _e, v in vals:
        expect(re.search(r'"(kNatural|kArtificial)"', v), "kNoteHarmonicType %r" % v)
    return "%d harmonics" % len(vals)


@check("NOTE-7")
def _(c):
    d = c.doc()
    vals = entries_of(c, "kNoteTiedToEvent")
    ids = {d.get(x, "eventID") for x in d.walk() if d.child(x, "eventID") is not None}
    for _e, v in vals:
        m = re.match(r"^list: \{int: (\d+)\}, \{int: \d+\}$", v)
        expect(m and m.group(1) in ids, "kNoteTiedToEvent %r" % v)
    return "%d ties" % len(vals)


@check("NOTE-8")
def _(c):
    d = c.doc()
    evs = records_of(c, "NoteEventDefinition")
    n = sum(Fraction(d.get(e, "pitch")).denominator != 1 for e in evs)
    return "%d notes, %d with a fractional pitch" % (len(evs), n)


@check("DIV-1")
def _(c):
    d = c.doc()
    evs = records_of(c, "DivisiEventDefinition")
    for e in evs:
        s = d.child(e, "sections")
        expect(s is not None and all(d.child(s, k) is not None for k in ("soloists", "sections", "soloistGroups", "sectionsGroups")), "divisi %s: a list is missing" % d.get(e, "eventID"))
        expect(d.get(s, "groupNameVisibility") and d.get(s, "sectionNumberVisibility"), "divisi %s: visibility is missing" % d.get(e, "eventID"))
    return "%d changes" % len(evs)


@check("COND-1")
def _(c):
    d = c.doc()
    evs = records_of(c, "CondensingChangeEventDefinition")
    for e in evs:
        for g in d.find("groupData", e):
            expect(d.get(g, "groupID") and d.child(g, "forcedAllocation") is not None, "condensing change %s: incomplete group" % d.get(e, "eventID"))
    return "%d changes" % len(evs)


@check("SPC-1")
def _(c):
    evs = records_of(c, "NoteSpacingChangeEventDefinition")
    for e in evs:
        expect(c.doc().get(e, "layoutIDWithFrameChainID"), "spacing change without a layout")
    return "%d changes" % len(evs)


@check("MARK-2")
def _(c):
    d = c.doc()
    evs = records_of(c, "MarkerEventDefinition", "CommentEventDefinition")
    for e in evs:
        k = "timePosition" if d.name(e).startswith("Marker") else "author"
        expect(d.child(e, k) is not None, "%s %s without %s" % (d.name(e), d.get(e, "eventID"), k))
    return "%d markers and comments" % len(evs)


@check("TEMPO-2")
def _(c):
    d, n = c.doc(), 0
    for e in records_of(c, "ImmediateTempoChangeEventDefinition"):
        data = d.child(e, "data")
        v = d.get(data, "flags") if data is not None else None
        if v is not None:
            expect(v.isdigit() and int(v) < 16, "flags %r" % v)
            n += 1
    if not n:
        raise Skip("no tempo with flags in this file")
    return "%d tempo marks" % n


# ------------------------------------------------------------------------------------------- write experiments

def rewrite(src, out, replace):
    """Copy src to out; replace = {member: bytes}; optional compress overrides via (bytes, compress_type)."""
    zin = zipfile.ZipFile(src)
    with zipfile.ZipFile(out, "w") as zout:
        for info in zin.infolist():
            data = replace.get(info.filename)
            ctype = info.compress_type
            if isinstance(data, tuple):
                data, ctype = data
            zout.writestr(info, data if data is not None else zin.read(info.filename), compress_type=ctype)


def first_player(d):
    return d.children(d.child(d.child(d.root, "scorePlayers"), "array"))[0]


@write("CONT-4/ENC-12")
def _(c, out):
    d = c.doc()
    p = first_player(d)
    d.set(p, "displayName", "ENC12 renamed")
    d.save(out)
    return "First player is named 'ENC12 renamed' in Setup; no errors in application.log."


@write("ENC-6")
def _(c, out):
    raw = c.raw("score.dtn")
    h, K, V, recs, T = parse(raw)
    T2 = (T + 4) & 0xFF
    rewrite(c.path, out, {"score.dtn": serialize(h, K, V, recs, T2)})
    return "score.dtn rewritten with T=%02x instead of %02x. If ENC-6's hypothesis holds, the project opens unchanged." % (T2, T)


@write("CONT-6")
def _(c, out):
    rewrite(c.path, out, {"score.dtn": (c.raw("score.dtn"), zipfile.ZIP_STORED)})
    return "score.dtn stored without compression. Does the project open unchanged?"


@write("TREE-5")
def _(c, out):
    d = c.doc()
    gen = d.child(d.root, "idGenerators")
    d.set(gen, "event", "1")
    data = d.to_bytes()                  # not save(): save() would raise the counter again
    rewrite(c.path, out, {"score.dtn": data})
    return ("idGenerators/event lowered to 1. Open, input one note, save as a new file, then run "
            "`python3 experiments/run.py --only TIME-5,TREE-4 NEWFILE` and look for duplicate eventIDs.")


@write("LYR-3", fixtures=["F04"])
def _(c, out):
    d = c.doc()
    el = d.find("LyricElementDefinition")[0]
    frag = [x for x in d.walk(el) if x[0] == "a" and d.name(x) == "content"]
    expect(frag, "no richText content")
    frag[0][2] = d.value("RICH")
    d.save(out)
    return "First syllable: text unchanged, richText content = 'RICH'. Which one does Dorico show?"


@write("BRK-1/ENC-10", fixtures=["F02"])
def _(c, out):
    d = c.doc()
    f = flows(d)[0]
    tb = [sid for sid, t in streams(d, f).items() if t == "kGlobalTimebaseStream"][0]
    block = blocks_of(d, f)[tb][0][1]
    full = [l for l in d.children(d.child(d.child(d.root, "layouts"), "array")) if d.get(l, "layoutType") == "kFullScore"]
    expect(full, "no full score layout")
    lid = d.get(full[0], "layoutID")
    eid = str(int(d.get(d.child(d.root, "idGenerators"), "event")))
    ev = d.Node("BreakEventDefinition", [
        d.A("eventID", eid), d.A("position", "4"), d.A("secondaryPosition", "0"), d.A("duration", "0"),
        d.A("secondaryEndOffset", "0"), d.E("propertyTable"),
        d.A("layoutIDWithFrameChainID", "steamVariantList:list: {int: %s}, {int: 0}, {bool: false}" % lid),
        d.A("breakType", "kSystemBreak")])
    lst = d.list_of(block, "events")
    i = 0
    while i < len(lst) and Fraction(d.get(lst[i], "position")) <= 4:
        i += 1
    lst.insert(i, ev)
    d.save(out)
    return "Full score: system break before bar 2 (signpost visible); other layouts unchanged; no log errors."


@write("CUE-2", fixtures=["F06"])
def _(c, out):
    d = c.doc()
    cue = d.find("CueEventDefinition")[0]
    ent = d.list_of(d.child(cue, "propertyTable"), "entries")
    for ptype, val in (("kCueOctaveShift", "int: -1"), ("kCueVoiceDirection", 'string: "kForceStemsDown"')):
        ent.append(d.Node("entry", [d.A("propertyType", ptype), d.A("value", val)]))
    d.save(out)
    return "The cue in the oboe is shown one octave lower with stems down."


@write("NOTE-5", fixtures=["F02"])
def _(c, out):
    d = c.doc()
    ns = notes(d)
    expect(len(ns) >= 2, "need at least 2 notes")
    for note, vel in zip(ns[:2], (40, 120)):
        ent = d.list_of(d.child(note, "propertyTable"), "entries")
        ent.append(d.Node("entry", [d.A("propertyType", "kNoteVelocity"), d.A("value", "int: %d" % vel)]))
    d.save(out)
    return "First two notes show playback velocities 40 and 120 in the Key Editor velocity lane; no log errors."


@write("NOTE-6", fixtures=["F08"])
def _(c, out):
    d = c.doc()
    staves = {}
    for s in d.find("staveStreamInfo"):
        staves.setdefault(d.get(s, "instrumentID"), {})[int(d.get(s, "nthStaveInInstrument"))] = d.get(s, "staveID")
    own = {}
    for v in d.find("voiceStreamInfo"):
        own[d.get(v, "defaultLogicalStaveID")] = d.get(v, "instrumentID")
    for e in notes(d):
        if d.get(e, "pitch") == "64" and d.get(e, "logicalStaveIDOverride") == "-1":
            lower = staves.get(own.get("0"), {}).get(1)
            expect(lower is not None, "no second staff in the first instrument")
            d.set(e, "logicalStaveIDOverride", lower)
            d.save(out)
            return ("Piano, bar 1: the E4 of the C major chord is drawn on the lower staff (cross-staff chord); "
                    "C4 and G4 stay on the upper staff; no log errors.")
    raise AssertionError("no E4 without an override")


@write("LAY-7", fixtures=["F02"])
def _(c, out):
    d = c.doc()
    full = [l for l in d.find("layout") if d.get(l, "layoutType") in ("kFullScore", "kFullScoreLayout")]
    expect(full, "no full score layout")
    lay = full[0]
    sa_idx = next(i for i, ch in enumerate(lay[3]) if d.name(ch) == "spacingAdjustments")
    lay[3][sa_idx] = ["l", d.key("spacingAdjustments"), 0, [
        d.Node("flowSpacingAdjustments", [
            d.A("flowID", "0"),
            d.Node("flowAdjustments", [
                d.E("adjustments"),
                ["l", d.key("horizontalAdjustments"), 0, [
                    d.Node("adjustment", [
                        d.Node("location", [
                            d.Node("frameChainID", [
                                d.A("frameChainDefinitionID", "0"),
                                d.A("isLayoutSpecific", "false"),
                            ])
                        ]),
                        d.E("adjustments"),
                        ["l", d.key("systemIndentsList"), 0, [
                            d.Node("systemIndents", [
                                d.A("position", "0"),
                                d.A("leftIndent", "0"),
                                d.A("rightIndent", "20"),
                            ])
                        ]],
                    ])
                ]],
            ]),
        ])
    ]]
    d.save(out)
    return "Full score system 1 is narrowed on the right by 20 spaces; no log errors."


@write("PLY-5", fixtures=["F08"])
def _(c, out):
    d = c.doc()
    groups = d.children(d.child(d.child(d.root, "scorePlayerGroups"), "array"))
    root_g = next(g for g in groups if d.get(g, "groupID") == "-1")
    pids = [x.strip() for x in d.get(root_g, "playerIDs").split(",") if x.strip()]
    d.set(root_g, "playerIDs", ",".join(reversed(pids)))
    d.save(out)
    return "Full score staves appear in reversed order (Double Bass at top, Piano at bottom); no log errors."


@write("LAY-8", fixtures=["F08"])
def _(c, out):
    d = c.doc()
    arr = d.child(d.child(d.root, "layouts"), "array")[3]
    # Keep Full score first, reverse the part layouts, and assign explicit layoutNumbers
    arr[1:] = list(reversed(arr[1:]))
    for l, num in zip(arr, ("1", "10", "20", "30")):
        d.set(l, "layoutNumber", num)
    d.save(out)
    return "Part layouts are reversed in Setup and export with filename prefixes 01, 10, 20, 30; no log errors."


@write("CHORD-5", fixtures=["F08"])
def _(c, out):
    d = c.doc()
    f = flows(d)[0]
    tb = [sid for sid, t in streams(d, f).items() if t == "kGlobalTimebaseStream"][0]
    block = blocks_of(d, f)[tb][0][1]
    ev_list = d.list_of(block, "events")
    tpl = next(e for e in ev_list if d.name(e) == "ChordSymbolEventDefinition")
    next_id = d.max_id("eventID") + 1
    for pos_str, root_n, qual, iv, bass_n in (("2", "C", "kMajor", "kNone", "E"), ("6", "F", "kMajor", "kMaj7", None)):
        node = d.clone(tpl)
        d.set(node, "eventID", str(next_id)); next_id += 1
        d.set(node, "position", pos_str)
        for x in d.walk(node):
            if x[0] == "l" and d.name(x) in ("entries", "playedPrimaryPitches", "playedSecondaryPitches"):
                x[0], x[2] = "e", 0
                del x[3]
        pc = d.child(d.child(node, "chordSymbolData"), "primaryChord")
        de = d.child(pc, "definition")
        d.set(de, "quality", qual)
        d.set(de, "interval", iv)
        d.set(d.child(pc, "root"), "noteName", root_n)
        d.set(d.child(pc, "root"), "accidentalType", "kNatural")
        if bass_n:
            pc[3].append(d.Node("alteredBass", [d.A("noteName", bass_n), d.A("accidentalType", "kNatural")]))
        idx = 0
        while idx < len(ev_list) and Fraction(d.get(ev_list[idx], "position") or "0") <= Fraction(pos_str):
            idx += 1
        ev_list.insert(idx, node)
    d.save(out)
    return "Exported PDFs show C/E at beat 3 of bar 1 and Fmaj7 at beat 3 of bar 2; no log errors."


@write("CHORD-6", fixtures=["F08"])
def _(c, out):
    d = c.doc()
    opt = d.find("chordSymbolEngravingOptions")[0]
    d.set(opt, "openFifthAppearance", "k5")
    ev = d.find("ChordSymbolEventDefinition")[0]
    de = d.child(d.child(d.child(ev, "chordSymbolData"), "primaryChord"), "definition")
    d.set(de, "quality", "kNoThird")
    d.set(de, "interval", "kNone")
    d.save(out)
    return "Exported PDFs show C5 (not C(no3)) at bar 1; no log errors."


# ------------------------------------------------------------------------------------------- main

def applies(fixtures, name):
    return fixtures is None or any(name.startswith(f) for f in fixtures)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--fixtures", action="store_true", help="run on fixtures/*.dorico")
    ap.add_argument("--only", help="comma-separated property ids")
    ap.add_argument("--write", metavar="OUTDIR", help="also run write experiments into OUTDIR")
    a = ap.parse_args()
    files = list(a.files)
    if a.fixtures:
        files += sorted(glob.glob(os.path.join(HERE, "..", "fixtures", "*.dorico")))
    if not files:
        ap.error("no files")
    only = set(a.only.split(",")) if a.only else None
    fails = 0
    notes_out = []
    for path in files:
        c = Ctx(path)
        print("== %s  (Dorico %s)" % (c.name, c.scoreinfo("lastSavedVersion")))
        for pid, (f, fx) in CHECKS.items():
            if (only and pid not in only) or not applies(fx, c.name):
                continue
            try:
                info = f(c)
                print("  PASS %-8s %s" % (pid, info or ""))
            except Skip as e:
                print("  SKIP %-8s %s" % (pid, e))
            except Exception as e:  # noqa: BLE001
                fails += 1
                print("  FAIL %-8s %s: %s" % (pid, type(e).__name__, e))
        if a.write:
            os.makedirs(a.write, exist_ok=True)
            for pid, (f, fx) in WRITES.items():
                if (only and not set(pid.split("/")) & only) or not applies(fx, c.name):
                    continue
                out = os.path.join(a.write, "%s__%s.dorico" % (os.path.splitext(c.name)[0], pid.replace("/", "+")))
                try:
                    exp = f(Ctx(path), out)
                    print("  WROTE %-12s %s\n        expect: %s" % (pid, os.path.basename(out), exp))
                    notes_out.append("%s\n  property: %s\n  expect: %s\n" % (os.path.basename(out), pid, exp))
                except Exception as e:  # noqa: BLE001
                    print("  WRITE-FAIL %s: %s" % (pid, e))
    if a.write and notes_out:
        with open(os.path.join(a.write, "README.txt"), "w") as fh:
            fh.write("Open each file in Dorico, check application.log and the expected result.\n\n" + "\n".join(notes_out))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
