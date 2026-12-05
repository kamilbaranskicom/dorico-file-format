#!/usr/bin/env python3
"""
Survey a folder of Dorico projects and report what SPEC.md does not cover yet.

    python3 experiments/survey.py scan  DIR [DIR ...]   # analyse new or changed .dorico files, then report
    python3 experiments/survey.py report                 # report only, from what was analysed so far
    python3 experiments/survey.py catalogue              # path-free tables for docs/ (SPEC.md, section CAT)

Built for large, growing collections (several GB, many Dorico versions, files still being copied):

- incremental: results are kept in a SQLite database (--db); a second run only analyses files that are new or
  changed. Interrupt it at any time; finished files are kept.
- files still being copied are skipped and picked up by the next run (a ZIP whose central directory is not
  there yet cannot be opened; a file written in the last --settle seconds is left alone);
- identical projects (same score.dtn and scorelibrary.dtn) are analysed once;
- read-only: project files are opened for reading and never modified.

What the report answers:

1. Which Dorico versions are in the collection, and which SPEC checks (experiments/run.py) pass, fail or
   cannot run on each version. A FAIL on a new version is the most important finding (SPEC.md, status levels).
2. Files that cannot be parsed at all (older or newer encodings), grouped by version and first bytes.
3. What is new compared with the baseline (the fixtures in this repository and any --baseline files):
   tree paths, event types, enum values, property overrides, option values, ZIP members, XML elements.
4. Paths that exist in some Dorico versions and not in others (format changes between versions).
5. Coverage: which parts of the tree SPEC.md does not mention, weighted by how many files use them.

ZIP downloads are read too: a `.zip` holding one or more projects is surveyed as `x.zip::member.dorico`.

Privacy: the analysis keeps only structure (key names, the kind of each value but not the value, enum names,
typed property values, option values that are numbers, booleans or enum names, which identifier attributes
resolve, ZIP member and XML element names). It never keeps titles, names, lyrics
or other free text. The Markdown report does contain file paths (as examples), so it is for local use; the JSON
summary (--json) has no paths. Do not publish projects or paths from other people's collections.

Pure Python 3.10+, no dependencies; uses reference/dorico_dtn.py and the checks in experiments/run.py.
"""
import argparse
import collections
import hashlib
import json
import multiprocessing as mp
import os
import re
import sqlite3
import shutil
import sys
import tempfile
import time
import zipfile
import zlib
from array import array
from xml.etree import ElementTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "reference"))
sys.path.insert(0, HERE)
import dorico_dtn  # noqa: E402
import run as spec_checks  # noqa: E402  (experiments/run.py)

MEMBERS = ("score.dtn", "scorelibrary.dtn")
ANALYSIS_VERSION = 5    # raise when analyze() changes: projects analysed by an older version are analysed again
ENUM = re.compile(r"k[A-Z][A-Za-z0-9_]*")
TYPED = re.compile(r"([a-z][A-Za-z]*(?::[a-z][A-Za-z]*)*): ")
TYPED_KNOWN = {"string", "int", "double", "bool", "null", "list"}


def typed_prefix(v):
    """Type prefix of a typed property value (TREE-2), or None. Unknown prefixes count only before a list
    ('x:list: {...}' or 'x: {...}'), so that free text such as 'Brass: 2 players' is never kept."""
    m = TYPED.match(v)
    if not m:
        return None
    p = m.group(1)
    if p in TYPED_KNOWN or p.endswith(":list") or v[m.end():m.end() + 1] == "{":
        return p
    return None
SHORT = re.compile(r"-?\d+(/\d+)?|-?\d*\.\d+(e-?\d+)?|true|false|k[A-Z][A-Za-z0-9_]*")
TYPED_SHORT = re.compile(r'(int|double|bool|null): ?[-\w./]*|string: "k[A-Z][A-Za-z0-9_]*"')
OPTIONS = re.compile(r"/(\w*Options|options)(/|$)")
VERSION = re.compile(r"\d+(\.\d+)*")
RECYCLE_INFO = re.compile(r"\$I[0-9A-Z]{6}\.", re.I)   # Windows Recycle Bin metadata, not a project

KIND_TITLE = {
    "path": "tree paths in score.dtn",
    "lib.path": "tree paths in scorelibrary.dtn",
    "event": "event types (children of `events`)",
    "enum": "enum values (`key=kValue`) in score.dtn",
    "lib.enum": "enum values in scorelibrary.dtn",
    "prop": "property overrides (`propertyType`)",
    "propval": "property override values (`propertyType = typed value`)",
    "optval": "option values (`path=value`)",
    "typed": "typed value prefixes (TREE-2)",
    "member": "ZIP members",
    "compress": "ZIP member compression methods (CONT-6)",
    "xml": "XML element paths in supplementary_data",
    "xmlattr": "XML attribute names",
    "header": "first 8 bytes of .dtn members (ENC-1)",
    "kind": "record kinds by low two bits of T (ENC-6)",
    "entns": "library entity id prefixes per collection (LIB-4)",
    "entref": "references by entity id (LIB-5)",
    "entparent": "parentEntityID per collection (LIB-6)",
    "entrefkey": "other keys whose values name stored entities (LIB-5)",
    "entrule": "entity and slot id rules (LIB-7, LAY-9, PLAY-1)",
}


# ------------------------------------------------------------------------------------------- analysis (workers)

_PARSE_CACHE = {}
_real_parse = dorico_dtn.parse


def _cached_parse(buf):
    """parse() memoised per file: the checks in run.py parse each member several times."""
    h = hashlib.blake2b(buf, digest_size=16).digest()
    if h not in _PARSE_CACHE:
        _PARSE_CACHE[h] = _real_parse(buf)
    return _PARSE_CACHE[h]


dorico_dtn.parse = _cached_parse
spec_checks.parse = _cached_parse


def general_member(name):
    """ZIP member name without user-chosen parts (graphics, resources, anything with digits or spaces)."""
    if name.startswith("__MACOSX/"):
        return "__MACOSX/*"
    d, b = os.path.split(name)
    if not b:
        return name
    if re.search(r"(graphics|scorelibraryresources|virtualinstrument|backup|audio)", d, re.I) \
            or re.search(r"[\d ]", b) or len(b) > 40:
        return "%s/*%s" % (d, os.path.splitext(b)[1])
    return name


def content_key(z):
    parts = []
    for m in MEMBERS:
        try:
            i = z.getinfo(m)
            parts.append("%08x:%d" % (i.CRC, i.file_size))
        except KeyError:
            parts.append("-")
    return "|".join(parts)


def xml_features(gen, data, feats):
    try:
        root = ElementTree.fromstring(data)
    except ElementTree.ParseError:
        feats.add(("xml", gen + ": (not XML)"))
        return None
    stack = [(root, "")]
    while stack:
        e, p = stack.pop()
        tag = e.tag.split("}")[-1]
        here = p + "/" + tag
        feats.add(("xml", gen + ":" + here))
        for a in e.attrib:
            feats.add(("xmlattr", gen + ":" + here + "@" + a.split("}")[-1]))
        stack.extend((c, here) for c in e)
    return root


INT = re.compile(r"-?\d+")
RATIONAL = re.compile(r"-?\d+/\d+")
DECIMAL = re.compile(r"-?\d*\.\d+(e-?\d+)?")
INT_LIST = re.compile(r"-?\d+(,-?\d+)+")
ID_ALIAS = {"defaultLogicalStaveID": "staveID", "logicalStaveIDOverride": "staveID", "voiceStreamID": "streamID",
            "staveStreamID": "streamID", "eventStreamID": "streamID", "blockInstanceIDs": "blockInstanceID",
            "barDivisionElementID": "elementID", "tonalityDivisionElementID": "elementID",
            # hypotheses the survey tests: these refer to voice streams
            "startVoiceID": "streamID", "endVoiceID": "streamID"}


ID_DEFINED_BY = {"playerID": "scorePlayer", "instrumentID": "instrument",      # item that defines the id
                 "staveID": "staveStreamInfo"}


def shape(v):
    """Kind of an attribute value, never the value itself: int, rational, decimal, bool, enum, int-list,
    typed:<prefix> (TREE-2), empty or text."""
    if v == "":
        return "empty"
    if INT.fullmatch(v):
        return "int"
    if RATIONAL.fullmatch(v):
        return "rational"
    if DECIMAL.fullmatch(v):
        return "decimal"
    if v in ("true", "false"):
        return "bool"
    if ENUM.fullmatch(v):
        return "enum"
    if INT_LIST.fullmatch(v):
        return "int-list"
    tp = typed_prefix(v)
    return "typed:" + tp if tp else "text"


def id_family(key):
    """Identifier family of an attribute key (`instrumentID` -> instrumentID), or None."""
    key = ID_ALIAS.get(key, key)
    return key if key.endswith("ID") and len(key) > 2 else None


def is_definition(path, fam):
    """True where an id is defined rather than referred to: the key belongs to a list item named after it
    (`instruments/instrument/instrumentID`, `eventStreams/array/eventStream/streamID`), or it is an event's
    own `eventID`."""
    segs = path.split("/")
    if len(segs) < 3 or segs[-1] != fam:
        return False
    if fam == "eventID":
        return segs[-3] == "events"
    if fam == "elementID":
        return segs[-2].endswith("ElementDefinition")
    if fam in ID_DEFINED_BY:
        return segs[-2] == ID_DEFINED_BY[fam]
    return segs[-2].lower().endswith(fam[:-2].lower())


def id_features(K, V, recs, paths_of, feats, info):
    """Which attributes refer to which identifiers, and whether every reference resolves (SPEC.md, TREE-8)."""
    defs, refs = collections.defaultdict(set), collections.defaultdict(list)
    for i, p in paths_of:
        r = recs[i]
        fam = id_family(K[r[1]])
        if not fam:
            continue
        v = V[r[2]]
        if not (INT.fullmatch(v) or INT_LIST.fullmatch(v)):
            continue                                   # entity ids ("instrument.wind.flute") are names
        vals = [x for x in v.split(",") if x != "-1"]
        if is_definition(p, fam):
            defs[fam].update(vals)
        else:
            refs[(p, fam)].extend(vals)
    broken = {}
    for (p, fam), vals in refs.items():
        if fam not in defs:
            feats.add(("idref", "%s -> %s: no definition" % (p, fam)))
            continue
        bad = sum(1 for x in vals if x not in defs[fam])
        feats.add(("idref", "%s -> %s: %s" % (p, fam, "broken" if bad else "ok")))
        if bad:
            broken["%s -> %s" % (p, fam)] = bad
    if broken:
        info["broken_refs"] = broken


def tree_features(member, parsed, feats, info):
    header, K, V, recs, T = parsed
    lib = member != "score.dtn"
    pk, ek = ("lib.path", "lib.enum") if lib else ("path", "enum")
    if T is not None:
        feats.add(("kind", "%s: T %% 4 = %d" % (member, T % 4)))
    counts = collections.Counter()
    attr_paths = []
    stack = [(0, "")]
    while stack:
        i, pp = stack.pop()
        r = recs[i]
        k = K[r[1]]
        p = pp + "/" + k if pp else k
        feats.add((pk, p))
        if not lib:
            feats.add(("shape", p + " : " + (shape(V[r[2]]) if r[0] == "a" else
                                               {"n": "node", "l": "list", "e": "empty-record"}[r[0]])))
        if r[0] == "a":
            v = V[r[2]]
            if not lib:
                attr_paths.append((i, p))
            if ENUM.fullmatch(v):
                feats.add((ek, k + "=" + v))
            else:
                tp = typed_prefix(v)
                if tp:
                    feats.add(("typed", tp))
            if not lib and OPTIONS.search(p) and len(v) <= 40 and SHORT.fullmatch(v):
                feats.add(("optval", p + "=" + v))
        elif r[0] in "nl":
            kids = r[3]
            if not lib:
                if k == "events":
                    for c in kids:
                        feats.add(("event", K[recs[c][1]]))
                elif k == "entry":
                    a = {K[recs[c][1]]: V[recs[c][2]] for c in kids if recs[c][0] == "a"}
                    if "propertyType" in a:
                        feats.add(("prop", a["propertyType"]))
                        v = a.get("value", "")
                        feats.add(("proptype", a["propertyType"] + " : " + shape(v)))
                        if len(v) <= 60 and TYPED_SHORT.fullmatch(v):
                            feats.add(("propval", a["propertyType"] + " = " + v))
                if p in ("kScore/flows/array/flow", "kScore/scorePlayers/array/scorePlayer",
                         "kScore/layouts/array/layout"):
                    counts[p.rsplit("/", 1)[1]] += 1
            stack.extend((c, p) for c in reversed(kids))
    if not lib:
        id_features(K, V, recs, attr_paths, feats, info)
    info[member] = {"records": len(recs), "keys": len(K), "values": len(V),
                    "T": "%02x" % T if T is not None else "xml"}
    if not lib:
        info["counts"] = dict(counts)
        root = recs[0]
        for c in root[3] if root[0] in "nl" else []:
            if K[recs[c][1]] == "fileVersion" and recs[c][0] == "a":
                info["fileVersion"] = V[recs[c][2]]


BUILTIN_ID = re.compile(r"[a-z][a-z0-9_-]*(\.[A-Za-z0-9_-]+)*")
ENTITY_REF = re.compile(r"\w+EntityIDs?$|techniqueID$")


def _id_kind(v):
    """An entity id as the survey may keep it: user-made ids (`.user.`) and anything unusual are not kept."""
    if ".user." in v or v.startswith("user."):
        return "user"
    return v if len(v) <= 60 and BUILTIN_ID.fullmatch(v) else "other"


def entity_scan(parsed, ent):
    """Collect the library entities of one member (score.dtn or scorelibrary.dtn) and the attributes that refer
    to entities by id; entity_features() judges them once both members are read (LIB-4..LIB-8, LAY-9)."""
    header, K, V, recs, T = parsed
    stack = [(0, "")]
    while stack:
        i, pp = stack.pop()
        r = recs[i]
        k = K[r[1]]
        p = pp + "/" + k if pp else k
        if r[0] not in "nl":
            continue
        kids = r[3]
        attrs = {K[recs[c][1]]: V[recs[c][2]] for c in kids if recs[c][0] == "a"}
        eid = attrs.get("entityID")
        if eid is not None and r[0] == "n":
            segs = p.split("/")
            coll = segs[-3] if len(segs) >= 3 and segs[-2] == "entities" else segs[-2] if len(segs) >= 2 else "?"
            ent["defs"].add(eid)
            ent["entities"].append((coll, k, eid, attrs.get("parentEntityID"), attrs.get("compositeID")))
        for a, v in attrs.items():
            if a in ("entityID", "parentEntityID") or not v:
                continue
            if ENTITY_REF.search(a):
                for one in (x.strip() for x in v.split(",") if x.strip()) if a.endswith("IDs") else [v]:
                    ent["refs"].append((a, one))
            elif "." in v and len(v) < 4000 and " " not in v.replace(", ", ","):
                ent["maybe"].append((a, v))      # value may name entities under another key (nameID, instrumentIDs)
            if a in ("compositeEntityID",):
                ent["rules"].append(("compositeEntityID starts with comp.", v.startswith("comp.")))
        if k == "pluginRackContents":
            for c in kids:
                if K[recs[c][1]] == "entries" and recs[c][0] in "nl":
                    for idx, e in enumerate(recs[c][3]):
                        if recs[e][0] in "nl":
                            sl = [V[recs[x][2]] for x in recs[e][3] if recs[x][0] == "a" and K[recs[x][1]] == "slotID"]
                            if sl:
                                ent["rules"].append(("pluginRackContents slotID = position", sl[0] == str(idx)))
        if k == "frameChainDefinitions":
            ids, st2 = [], [i]
            while st2:
                j = st2.pop()
                rj = recs[j]
                if rj[0] == "a" and K[rj[1]] == "frameChainDefinitionID":
                    ids.append(V[rj[2]])
                elif rj[0] in "nl":
                    st2.extend(rj[3])
            ent["rules"].append(("frameChainDefinitionID unique within frameChainDefinitions", len(ids) == len(set(ids))))
        stack.extend((c, p) for c in reversed(kids))


def entity_features(ent, feats):
    defs = ent["defs"]
    seen_ns, parents = set(), set()
    for coll, k, eid, parent, comp in ent["entities"]:
        pre = eid.split(".", 1)[0] + "." if "." in eid else "(no dot)"
        seen_ns.add((coll, pre if re.fullmatch(r"[a-z][a-z0-9 _-]*\.", pre) else "other"))
        if parent is not None:
            kind = "empty" if parent == "" else _id_kind(parent)
            res = "" if parent == "" else (" (stored)" if parent in defs else " (not stored)")
            parents.add((coll, kind + res))
        if comp is not None:
            ent["rules"].append(("compositeID starts with comp.", comp.startswith("comp.")))
            if k == "RestDefinition" and "." in eid:
                ent["rules"].append(("RestDefinition compositeID = comp. + entityID after its first dot",
                                     comp == "comp." + eid.split(".", 1)[1]))
    for coll, pre in seen_ns:
        feats.add(("entns", "%s : %s" % (coll, pre)))
    for coll, kind in parents:
        feats.add(("entparent", "%s : %s" % (coll, kind)))
    status = collections.defaultdict(set)
    for a, v in ent["refs"]:
        status[a].add("resolves" if v in defs else "missing (user id)" if _id_kind(v) == "user" else "missing")
    for a, sts in status.items():
        for st in sts:
            feats.add(("entref", "%s : %s" % (a, st)))
    for a, v in ent["maybe"]:
        if any(x.strip() in defs for x in v.split(",")):
            feats.add(("entrefkey", a))
    rules = collections.defaultdict(bool)
    for name, ok in ent["rules"]:
        rules[name] = rules.get(name, True) and ok
    for name, ok in rules.items():
        feats.add(("entrule", "%s : %s" % (name, "holds" if ok else "broken")))


def analyze(task):
    """Runs in a worker. Returns a dict; never raises. `x.zip::inner.dorico` is a project inside a ZIP."""
    path, run_checks = task
    if "::" in path:
        outer, inner = path.split("::", 1)
        tmpdir = tempfile.mkdtemp(prefix="survey-")
        try:
            tmp = os.path.join(tmpdir, "p.dorico")
            with zipfile.ZipFile(outer) as zf, zf.open(inner) as a, open(tmp, "wb") as b:
                shutil.copyfileobj(a, b)
            out = analyze((tmp, run_checks))
        except (zipfile.BadZipFile, OSError, EOFError, KeyError) as e:
            out = {"unreadable": "%s: %s" % (type(e).__name__, e)}
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
        out["path"] = path
        return out
    _PARSE_CACHE.clear()
    out = {"path": path, "feats": [], "info": {}, "checks": {}, "error": None}
    feats, info = set(), out["info"]
    try:
        z = zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError, EOFError) as e:
        out["unreadable"] = "%s: %s" % (type(e).__name__, e)
        return out
    try:
        out["ckey"] = content_key(z)
        for zi in z.infolist():
            g = general_member(zi.filename)
            feats.add(("member", g))
            if not zi.is_dir():
                feats.add(("compress", "%s: method %d" % (g, zi.compress_type)))
        for zi in z.infolist():
            if zi.filename.endswith(".xml") and zi.file_size < 5_000_000:
                root = xml_features(general_member(zi.filename), z.read(zi), feats)
                if root is not None and zi.filename.endswith("scoreinfo.xml"):
                    for tag in ("createdVersion", "lastSavedVersion"):
                        e = root.find(tag)
                        if e is not None and e.text and VERSION.fullmatch(e.text.strip()):
                            info[tag] = e.text.strip()
        names = z.namelist()
        ent = {"defs": set(), "entities": [], "refs": [], "rules": [], "maybe": []}
        for m in MEMBERS:
            xml = m not in names and dorico_dtn.XML_MEMBERS[m] in names       # CONT-7
            if m not in names and not xml:
                continue
            buf = z.read(dorico_dtn.XML_MEMBERS[m] if xml else m)
            info.setdefault("first16", {})[m] = buf[:16].hex()
            feats.add(("header", "%s: %s" % (m, "XML variant" if xml else buf[:8].hex())))
            try:
                parsed = dorico_dtn.parse_xml(buf) if xml else _cached_parse(buf)
                tree_features(m, parsed, feats, info)
                entity_scan(parsed, ent)
            except Exception as e:  # noqa: BLE001
                out["error"] = "%s: %s: %s" % (m, type(e).__name__, str(e)[:200])
        entity_features(ent, feats)
        if run_checks:
            c = spec_checks.Ctx(path)
            for pid, (f, fx) in spec_checks.CHECKS.items():
                if fx is not None:          # fixture-specific checks
                    continue
                try:
                    f(c)                      # PASS messages can hold project data (titles): not kept
                    out["checks"][pid] = ["PASS", ""]
                except spec_checks.Skip as e:
                    out["checks"][pid] = ["SKIP", str(e)[:300]]
                except KeyError as e:
                    if "There is no item named" in str(e):
                        out["checks"][pid] = ["SKIP", "member missing: %s" % e]
                    else:
                        out["checks"][pid] = ["FAIL", ("KeyError: %s" % e)[:300]]
                except Exception as e:  # noqa: BLE001
                    out["checks"][pid] = ["FAIL", ("%s: %s" % (type(e).__name__, e))[:300]]
    except Exception as e:  # noqa: BLE001
        out["error"] = out["error"] or "%s: %s" % (type(e).__name__, str(e)[:200])
    finally:
        _PARSE_CACHE.clear()
    out["feats"] = sorted(feats)
    return out


# ------------------------------------------------------------------------------------------- database

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, started REAL, finished REAL, args TEXT);
CREATE TABLE IF NOT EXISTS files (path TEXT PRIMARY KEY, root TEXT, role TEXT, size INTEGER, mtime REAL,
    ctime REAL, status TEXT, ckey TEXT, first_run INTEGER, note TEXT);
CREATE TABLE IF NOT EXISTS contents (ckey TEXT PRIMARY KEY, version TEXT, created TEXT, info TEXT,
    checks TEXT, feats BLOB, error TEXT, first_run INTEGER, example TEXT);
CREATE TABLE IF NOT EXISTS features (id INTEGER PRIMARY KEY, kind TEXT, name TEXT, UNIQUE(kind, name));
"""


class DB:
    def __init__(self, path):
        self.c = sqlite3.connect(path)
        self.c.executescript(SCHEMA)
        if "av" not in [r[1] for r in self.c.execute("PRAGMA table_info(contents)")]:
            self.c.execute("ALTER TABLE contents ADD COLUMN av INTEGER DEFAULT 1")
        self.fid = {(k, n): i for i, k, n in self.c.execute("SELECT id, kind, name FROM features")}

    def feature_ids(self, feats):
        out = []
        for f in feats:
            i = self.fid.get(tuple(f))
            if i is None:
                i = self.c.execute("INSERT INTO features (kind, name) VALUES (?, ?)", tuple(f)).lastrowid
                self.fid[tuple(f)] = i
            out.append(i)
        return out


def pack(ids):
    return zlib.compress(array("I", sorted(ids)).tobytes())


def unpack(blob):
    a = array("I")
    a.frombytes(zlib.decompress(blob))
    return a


# ------------------------------------------------------------------------------------------- scan

def zip_members(path):
    """Projects inside a ZIP download (`x.dorico.zip`, a ZIP of several projects): `path::member` each,
    or the path itself when the ZIP is a project, or when it cannot be read yet (still copying)."""
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
    except (zipfile.BadZipFile, OSError, EOFError):
        return [path]
    if "score.dtn" in names or "score.xml" in names:
        return [path]
    return [path + "::" + n for n in names if n.lower().endswith(".dorico") and not n.startswith("__MACOSX/")
            and not os.path.basename(n).startswith("._")]


def real_path(p):
    return p.split("::", 1)[0]


def discover(root):
    if os.path.isfile(root):
        yield from zip_members(root) if root.lower().endswith(".zip") else [root]
        return
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if not x.startswith(".")]
        for f in files:
            if f.startswith("._") or RECYCLE_INFO.match(f):
                continue
            if f.lower().endswith(".dorico"):
                yield os.path.join(d, f)
            elif f.lower().endswith(".zip"):
                yield from zip_members(os.path.join(d, f))


def scan(db, roots, role, settle, jobs, run_checks, run_id, limit=None):
    now = time.time()
    known = {p: (s, m, ct, st) for p, s, m, ct, st in
             db.c.execute("SELECT path, size, mtime, ctime, status FROM files")}
    have = {k for (k,) in db.c.execute("SELECT ckey FROM contents WHERE av >= ?", (ANALYSIS_VERSION,))}
    stale = {p for (p,) in db.c.execute("SELECT f.path FROM files f JOIN contents c ON c.ckey = f.ckey"
                                        " WHERE c.av < ? OR c.info NOT LIKE '%\"score.dtn\": {%'",
                                        (ANALYSIS_VERSION,))}
    have -= {k for (k,) in db.c.execute("SELECT ckey FROM contents WHERE info NOT LIKE '%\"score.dtn\": {%'")}
    todo, stats = [], collections.Counter()
    for root in roots:
        root = os.path.abspath(root)
        seen = set()
        for p in discover(root):
            seen.add(p)
            try:
                st = os.stat(real_path(p))
            except OSError:
                continue
            ident = (st.st_size, st.st_mtime, st.st_ctime)
            old = known.get(p)
            if old and old[:3] == ident and old[3] in ("done", "broken") and p not in stale:
                stats["unchanged"] += 1
                continue
            if now - max(st.st_mtime, st.st_ctime) < settle:
                stats["copying"] += 1
                db.c.execute("INSERT OR REPLACE INTO files (path, root, role, size, mtime, ctime, status, first_run)"
                             " VALUES (?,?,?,?,?,?, 'copying', ?)", (p, root, role, *ident, run_id))
                continue
            todo.append((p, root, ident))
        for (p,) in db.c.execute("SELECT path FROM files WHERE root = ? AND status != 'gone'", (root,)).fetchall():
            if p not in seen:
                db.c.execute("UPDATE files SET status = 'gone' WHERE path = ?", (p,))
                stats["gone"] += 1
    db.c.commit()
    if limit:
        todo = todo[:limit]
    if not todo:
        return stats
    meta = {p: (root, ident) for p, root, ident in todo}
    t0, done = time.time(), 0
    print("analysing %d files with %d processes ..." % (len(todo), jobs), file=sys.stderr)
    with mp.Pool(jobs) as pool:
        for res in pool.imap_unordered(analyze, [(p, run_checks) for p, _, _ in todo]):
            p = res["path"]
            root, ident = meta[p]
            done += 1
            try:
                st = os.stat(real_path(p))
                changed = (st.st_size, st.st_mtime, st.st_ctime) != ident
            except OSError:
                changed = True
            if "unreadable" in res:
                status = "copying" if changed else "broken"
                db.c.execute("INSERT OR REPLACE INTO files (path, root, role, size, mtime, ctime, status, first_run,"
                             " note) VALUES (?,?,?,?,?,?,?,?,?)", (p, root, role, *ident, status, run_id, res["unreadable"]))
                stats[status] += 1
            else:
                ck = res["ckey"]
                if ck not in have:
                    info = res["info"]
                    db.c.execute("INSERT OR REPLACE INTO contents (ckey, version, created, info, checks, feats,"
                                 " error, first_run, example, av) VALUES (?,?,?,?,?,?,?,?,?,?)",
                                 (ck, info.get("lastSavedVersion"), info.get("createdVersion"), json.dumps(info),
                                  json.dumps(res["checks"]), pack(db.feature_ids(res["feats"])), res["error"],
                                  run_id, p, ANALYSIS_VERSION))
                    have.add(ck)
                    stats["analysed"] += 1
                else:
                    stats["duplicate"] += 1
                db.c.execute("INSERT OR REPLACE INTO files (path, root, role, size, mtime, ctime, status, ckey,"
                             " first_run, note) VALUES (?,?,?,?,?,?, 'done', ?, ?, ?)",
                             (p, root, role, *ident, ck, run_id, res["error"]))
            db.c.commit()
            if done % 10 == 0 or done == len(todo):
                el = time.time() - t0
                print("  %d/%d  %.0f s elapsed, about %.0f s left" % (done, len(todo), el,
                      el / done * (len(todo) - done)), file=sys.stderr)
    return stats


# ------------------------------------------------------------------------------------------- report

def vkey(v):
    """Sort key: projects labelled by fileVersion (no lastSavedVersion) first, then Dorico versions."""
    nums = tuple(int(x) for x in re.findall(r"\d+", v or ""))
    return ((0,) if (v or "").startswith("fv") else (1,)) + nums


def version_label(ver, info):
    if ver:
        return ver
    return "fv " + info["fileVersion"] if info.get("fileVersion") else "unknown"


def spec_tokens():
    try:
        with open(os.path.join(ROOT, "SPEC.md"), encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return set()
    toks = set()
    fenced = re.findall(r"```.*?```", text, re.S)
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    for chunk in fenced + re.findall(r"`([^`\n]+)`", text):
        toks.update(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", chunk))
    return toks


def documented(kind, name, toks):
    if kind in ("path", "lib.path"):
        return name.rsplit("/", 1)[-1] in toks
    if kind in ("enum", "lib.enum", "optval"):
        return name.rsplit("=", 1)[-1] in toks and name.split("=")[0].rsplit("/", 1)[-1] in toks
    if kind in ("event", "prop"):
        return name in toks
    return False


def area_of(path):
    segs = [s for s in path.split("/")[1:] if s != "array"]
    return "/".join(segs[:3]) if segs else "kScore"


def collapse(paths):
    """Keep only the top-most new paths; return {path: number of new descendants}."""
    paths = sorted(paths)
    out, top = {}, None
    for p in paths:
        if top is not None and p.startswith(top + "/"):
            out[top] += 1
        else:
            top = p
            out[p] = 0
    return out


def format_changes(fid, fv_feats, fv_count, fv_names, min_per_version, kinds=("path", "lib.path")):
    """Paths absent up to some fileVersion and in >= 90% of the projects of every later one (added), or the
    reverse (removed). Returns (fileVersions used, {fv: Dorico versions}, {fv: {"added"|"removed": [path]}})."""
    fvs = sorted((f for f in fv_count if fv_count[f] >= min_per_version and f != "None"), key=vkey)
    named = {f: ", ".join(sorted(fv_names[f], key=vkey)) for f in fvs}
    changes = collections.defaultdict(lambda: collections.defaultdict(list))
    if len(fvs) >= 2:
        for i, (k, n) in fid.items():
            if k not in kinds:
                continue
            fr = [fv_feats[f][i] / fv_count[f] for f in fvs]
            for j in range(1, len(fvs)):
                if all(x == 0 for x in fr[:j]) and all(x >= 0.9 for x in fr[j:]):
                    changes[fvs[j]]["added"].append(n)
                elif all(x >= 0.9 for x in fr[:j]) and all(x == 0 for x in fr[j:]):
                    changes[fvs[j]]["removed"].append(n)
    return fvs, named, changes


def report(db, out_md, out_json, top, run_id, min_per_version=3):
    fid = {i: (k, n) for (k, n), i in db.fid.items()}
    rows = db.c.execute("""SELECT c.ckey, c.version, c.created, c.info, c.checks, c.feats, c.error, c.first_run,
                                  c.example, MIN(f.role), c.av FROM contents c JOIN files f ON f.ckey = c.ckey
                           WHERE f.status = 'done' GROUP BY c.ckey""").fetchall()
    n_files = collections.Counter(st for (st,) in db.c.execute("SELECT status FROM files"))
    n_role = dict(db.c.execute("SELECT role, COUNT(DISTINCT ckey) FROM files WHERE status='done' GROUP BY role"))
    toks = spec_tokens()

    survey_cnt, base_cnt, first_run = collections.Counter(), collections.Counter(), {}
    by_version = collections.defaultdict(collections.Counter)      # survey only
    all_by_version = collections.defaultdict(collections.Counter)  # survey and baseline (section 6)
    files_per_version, all_per_version = collections.Counter(), collections.Counter()
    fv_feats, fv_count = collections.defaultdict(collections.Counter), collections.Counter()
    fv_names = collections.defaultdict(set)
    example = {}
    versions_meta = collections.defaultdict(lambda: collections.Counter())
    checks = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))
    fails = collections.defaultdict(collections.Counter)
    fail_example = {}
    errors = collections.Counter()
    error_example = {}
    n_survey = 0
    junk = {i for i, (k, n) in fid.items() if k == "typed" and n not in TYPED_KNOWN and not n.endswith(":list")}
    for ck, ver, created, info, chk, blob, err, frun, ex, role, av in rows:
        ids = unpack(blob)
        ids = [i for i in ids if i not in junk]   # analyses 1-2 could keep user text as "typed prefixes"
        info = json.loads(info)
        v = version_label(ver, info)
        fv = "%s" % info.get("fileVersion")
        fv_feats[fv].update(ids)
        fv_count[fv] += 1
        if ver:
            fv_names[fv].add(ver)
        all_by_version[v].update(ids)
        all_per_version[v] += 1
        if role == "baseline":
            base_cnt.update(ids)
        else:
            n_survey += 1
            survey_cnt.update(ids)
            files_per_version[v] += 1
            by_version[v].update(ids)
            for i in ids:
                example.setdefault(i, ex)
                if first_run.get(i, 1 << 30) > frun:
                    first_run[i] = frun
            versions_meta[v]["fileVersion " + str(info.get("fileVersion"))] += 1
            versions_meta[v]["created " + str(created)] += 1
        if err:
            key = (v, re.sub(r"\d+", "N", err)[:120], json.dumps(info.get("first16", {}), sort_keys=True))
            errors[key] += 1
            error_example.setdefault(key, ex)
            continue          # unparseable: listed in section 3, not counted in the checks
        for pid, (st, msg) in json.loads(chk).items():
            if st == "FAIL" and "There is no item named" in msg and pid != "CONT-1":
                st = "SKIP"          # analysis 1 reported a missing member as a failure
            checks[pid][v][st] += 1
            if st == "FAIL":
                k2 = (pid, v, re.sub(r"\d+", "N", msg)[:160])
                fails[pid][k2] += 1
                fail_example.setdefault(k2, ex)
    if not rows:
        print("nothing analysed yet", file=sys.stderr)
    base_ids = set(base_cnt)
    versions = sorted(files_per_version, key=vkey)

    L = []
    w = L.append
    w("# Dorico survey report\n")
    w("Local report: contains file paths. Do not publish it as is; see the JSON summary for a path-free version.\n")
    w("Generated %s, run %d. Files: %s. Distinct projects analysed: %d (survey) + %d (baseline)."
      % (time.strftime("%Y-%m-%d %H:%M"), run_id, ", ".join("%s %d" % kv for kv in sorted(n_files.items())),
         n_survey, n_role.get("baseline", 0)))
    if n_files.get("copying"):
        w("\n**%d files were still being copied** and were skipped; run `scan` again later." % n_files["copying"])

    w("\n## 1. Versions\n")
    w("| lastSavedVersion | projects | baseline | fileVersion | createdVersion |\n|---|---|---|---|---|")
    for v in sorted(all_per_version, key=vkey):
        fv = ", ".join("%s (%d)" % (k[12:], n) for k, n in sorted(versions_meta[v].items()) if k.startswith("fileV"))
        cv = ", ".join("%s (%d)" % (k[8:], n) for k, n in sorted(versions_meta[v].items(), key=lambda x: vkey(x[0][8:]))
                       if k.startswith("created"))
        w("| %s | %d | %d | %s | %s |" % (v, files_per_version[v], all_per_version[v] - files_per_version[v], fv, cv))
    w("\nCompare fileVersion with the table in TREE-7; every new row is a new observation. "
      "`fv …`: scoreinfo.xml has no lastSavedVersion (Dorico 5 and older), so projects are labelled by fileVersion.")

    w("\n## 2. SPEC checks by version\n")
    w("PASS / FAIL / SKIP per version, survey and baseline projects together (experiments/run.py; "
      "fixture-specific checks and unparseable projects left out). "
      "A FAIL on a version not listed in SPEC.md means the property must be re-examined.\n")
    cversions = sorted({v for d in checks.values() for v in d}, key=vkey)
    w("| check | " + " | ".join(cversions) + " |\n|---|" + "---|" * len(cversions))
    for pid in sorted(checks, key=lambda p: (p.split("-")[0], int(re.sub(r"\D", "", p) or 0))):
        cells = []
        for v in cversions:
            c = checks[pid].get(v)
            if not c:
                cells.append("")
            else:
                cells.append("%d/%s%d/%d" % (c["PASS"], "**" if c["FAIL"] else "", c["FAIL"], c["SKIP"])
                             + ("**" if c["FAIL"] else ""))
        w("| %s | %s |" % (pid, " | ".join(cells)))
    if fails:
        w("\n### Failures (grouped; numbers replaced by N)\n")
        for pid in sorted(fails):
            for (p, v, msg), n in fails[pid].most_common(top):
                w("- **%s** on %s, %d projects: `%s`  \n  e.g. %s" % (p, v, n, msg, fail_example[(p, v, msg)]))

    w("\n## 3. Files that could not be read or parsed\n")
    broken = db.c.execute("SELECT path, note FROM files WHERE status = 'broken' LIMIT ?", (top,)).fetchall()
    if not errors and not broken:
        w("None.")
    for (v, err, first16), n in errors.most_common(top):
        w("- %s, %d projects: `%s`; first bytes %s  \n  e.g. %s" % (v, n, err, first16, error_example[(v, err, first16)]))
    for p, note in broken:
        w("- not a readable ZIP (and not changing): %s (%s)" % (p, note))

    def section(title, kinds, filt=lambda k, n: True):
        w("\n## %s\n" % title)
        any_ = False
        for kind in kinds:
            new = [i for i, (k, n) in fid.items() if k == kind and i in survey_cnt and i not in base_ids and filt(k, n)]
            if not new:
                continue
            any_ = True
            w("\n### %s: %d new\n" % (KIND_TITLE.get(kind, kind), len(new)))
            if kind in ("path", "lib.path"):
                coll = collapse(fid[i][1] for i in new)
                byname = {fid[i][1]: i for i in new}
                items = sorted(coll, key=lambda p: -survey_cnt[byname[p]])
                for p in items[:top]:
                    i = byname[p]
                    vs = [v for v in versions if by_version[v][i]]
                    w("- `%s`%s — %d projects; %s  \n  e.g. %s" % (
                        p, " (+%d below)" % coll[p] if coll[p] else "", survey_cnt[i], ", ".join(vs), example[i]))
                if len(items) > top:
                    w("- … %d more (see --json)" % (len(items) - top))
            else:
                new.sort(key=lambda i: (-survey_cnt[i], fid[i][1]))
                for i in new[:top]:
                    vs = [v for v in versions if by_version[v][i]]
                    w("- `%s` — %d projects; %s  \n  e.g. %s" % (fid[i][1], survey_cnt[i], ", ".join(vs), example[i]))
                if len(new) > top:
                    w("- … %d more (see --json)" % (len(new) - top))
        if not any_:
            w("Nothing new compared with the baseline.")

    section("4. New compared with the baseline: structure",
            ["header", "kind", "typed", "member", "compress", "xml", "xmlattr", "path", "event", "lib.path"])
    section("5. New compared with the baseline: settings and values",
            ["prop", "propval", "enum", "optval", "lib.enum"])

    w("\n## 6. Format changes between versions\n")
    w("Paths absent from every project up to some fileVersion and present in at least 90%% of the projects of every "
      "later fileVersion (added), or the reverse (removed). Survey and baseline projects; fileVersions with %d or more "
      "projects. Paths that depend on the music (slurs, lyrics, …) do not follow this pattern and are left out.\n"
      % min_per_version)
    fvs, named, changes = format_changes(fid, fv_feats, fv_count, fv_names, min_per_version)
    if not changes:
        w("None found (or fewer than two fileVersions with enough projects).")
    for f in fvs:
        for what in ("added", "removed"):
            paths = changes[f][what]
            if not paths:
                continue
            prev = fvs[fvs.index(f) - 1]
            coll = collapse(paths)
            w("\n**%s in fileVersion %s** (%s; previous: %s, %s), %d paths:\n" % (
                what.capitalize(), f, named[f] or "Dorico version not recorded", prev,
                named[prev] or "not recorded", len(paths)))
            for p in sorted(coll)[:top]:
                w("- `%s`%s" % (p, " (+%d below)" % coll[p] if coll[p] else ""))
            if len(coll) > top:
                w("- … %d more" % (len(coll) - top))

    w("\n## 7. Coverage of SPEC.md by area of score.dtn\n")
    w("Distinct paths per area, how many of their key names appear in SPEC.md, and how many projects use the area. "
      "Large, common, little-documented areas are the next things to study.\n")
    areas = collections.defaultdict(lambda: [0, 0, 0])
    for i, (k, n) in fid.items():
        if k == "path" and i in survey_cnt:
            a = areas[area_of(n)]
            a[0] += 1
            a[1] += documented(k, n, toks)
            a[2] = max(a[2], survey_cnt[i])
    w("| area | paths | documented | projects |\n|---|---|---|---|")
    for a, (n, d, f) in sorted(areas.items(), key=lambda x: -(x[1][0] - x[1][1]) * x[1][2])[:top]:
        w("| `%s` | %d | %d%% | %d |" % (a, n, 100 * d // max(n, 1), f))
    for kind in ("event", "prop"):
        und = [(survey_cnt[i], n) for i, (k, n) in fid.items() if k == kind and i in survey_cnt and n not in toks]
        if und:
            w("\nNot mentioned in SPEC.md, %s: %s" % (KIND_TITLE[kind], ", ".join(
                "`%s` (%d)" % (n, c) for c, n in sorted(und, reverse=True)[:top])))

    last = max(first_run.values(), default=0)
    if last > min(first_run.values(), default=0):
        w("\n## 8. First seen in the latest run that found new projects (run %d)\n" % last)
        fresh = [i for i, r in first_run.items() if r == last and i not in base_ids]
        per = collections.Counter(fid[i][0] for i in fresh)
        w(", ".join("%s: %d" % kv for kv in per.most_common()) or "Nothing new.")

    with open(out_md, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    if out_json:
        summary = {
            "generated": time.strftime("%Y-%m-%d %H:%M"), "projects": n_survey,
            "versions": {v: {"projects": files_per_version[v],
                             "meta": dict(versions_meta[v])} for v in versions},
            "checks": {pid: {v: dict(c) for v, c in d.items()} for pid, d in checks.items()},
            "features": [{"kind": k, "name": n, "projects": survey_cnt[i], "in_baseline": i in base_ids,
                          "documented": documented(k, n, toks),
                          "versions": {v: by_version[v][i] for v in versions if by_version[v][i]}}
                         for i, (k, n) in sorted(fid.items(), key=lambda x: x[1]) if i in survey_cnt],
        }
        with open(out_json, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=1, ensure_ascii=False)
    print("report: %s%s" % (out_md, (" and " + out_json) if out_json else ""), file=sys.stderr)


# ------------------------------------------------------------------------------------------- catalogue

CATALOGUE = [
    ("Children of `kScore`", "path", re.compile(r"kScore/(\w+)$")),
    ("`idGenerators` counters (TREE-4)", "path", re.compile(r"kScore/idGenerators/(\w+)$")),
    ("Stream types (`eventStreamType`, TIME-2)", "enum", re.compile(r"eventStreamType=(\w+)$")),
    ("Event types (children of `events`)", "event", re.compile(r"(\w+)$")),
    ("Element tables (`flow/elementTables`)", "path",
     re.compile(r"kScore/flows/array/flow/elementTables/array/(\w+)$")),
    ("Layout types (`layoutType`)", "enum", re.compile(r"layoutType=(\w+)$")),
    ("Property overrides (`propertyType`, TREE-3)", "prop", re.compile(r"(\w+)$")),
]


def catalogue(db, outdir, min_per_version=3):
    """Path-free Markdown files describing what a collection uses (SPEC.md, CAT-1..CAT-3):
    catalogue.md (names), catalogue-events.md (event fields), catalogue-properties.md (property overrides and
    their values), catalogue-enums.md, catalogue-options.md (most common option values per fileVersion),
    catalogue-ids.md (identifier references), catalogue-entities.md (library entity ids), catalogue-history.md (format changes per fileVersion),
    catalogue-container.md (ZIP members and XML files)."""
    os.makedirs(outdir, exist_ok=True)
    fid = {i: (k, n) for (k, n), i in db.fid.items()}
    rows = db.c.execute("""SELECT c.version, c.info, c.feats FROM contents c JOIN files f ON f.ckey = c.ckey
                           WHERE f.status = 'done' GROUP BY c.ckey""").fetchall()
    cnt, fvs = collections.Counter(), collections.defaultdict(set)
    fv_feats, fv_count, fv_names = collections.defaultdict(collections.Counter), collections.Counter(), \
        collections.defaultdict(set)
    for ver, info, blob in rows:
        fv = "%s" % json.loads(info).get("fileVersion")
        ids = unpack(blob)
        cnt.update(ids)
        fv_feats[fv].update(ids)
        fv_count[fv] += 1
        if ver:
            fv_names[fv].add(ver)
        for i in ids:
            fvs[i].add(fv)
    toks = spec_tokens()
    by_kind = collections.defaultdict(list)
    for i, (k, n) in fid.items():
        if i in cnt:
            by_kind[k].append(i)

    def rng(i):
        v = sorted((f for f in fvs[i] if f != "None"), key=vkey)
        return "" if not v else v[0] if v[0] == v[-1] else "%s–%s" % (v[0], v[-1])

    head = ("Generated by `experiments/survey.py catalogue` from %d projects (%s). *projects*: how many use it; "
            "*fileVersion*: lowest and highest `fileVersion` (TREE-7) among them. A short range or a low count "
            "can mean that a feature is rare, not that it is new. Names only: no project content. "
            "See SPEC.md, section CAT." % (len(rows), time.strftime("%Y-%m-%d")))

    def write(name, title, lines):
        with open(os.path.join(outdir, name), "w", encoding="utf-8") as fh:
            fh.write("\n".join(["# " + title, "", head, ""] + lines) + "\n")
        print("catalogue: %s" % os.path.join(outdir, name), file=sys.stderr)

    # names --------------------------------------------------------------------------------------------
    L = []
    for title, kind, rx in CATALOGUE:
        items = []
        for i in by_kind[kind]:
            m = rx.search(fid[i][1])
            if m:
                items.append((m.group(1), cnt[i], rng(i)))
        L += ["## %s (%d)" % (title, len(items)), "", "| name | projects | fileVersion | in SPEC |", "|---|---|---|---|"]
        L += ["| `%s` | %d | %s | %s |" % (n, c, r, "yes" if n in toks else "")
              for n, c, r in sorted(items, key=lambda x: (-x[1], x[0]))] + [""]
    L += ["More: [event fields](catalogue-events.md), [property overrides](catalogue-properties.md), "
          "[enum values](catalogue-enums.md), [option values](catalogue-options.md), "
          "[identifier references](catalogue-ids.md), [library entities](catalogue-entities.md), "
          "[format history](catalogue-history.md), "
          "[container](catalogue-container.md)."]
    write("catalogue.md", "Catalogue of names in Dorico project files", L)

    # event fields --------------------------------------------------------------------------------------
    ev = re.compile(r"/events/(\w+EventDefinition)/(.+) : (\S+)$")
    fields = collections.defaultdict(list)
    for i in by_kind["shape"]:
        m = ev.search(fid[i][1])
        if m and "propertyTable" not in m.group(2):
            fields[m.group(1)].append((m.group(2), m.group(3), cnt[i], rng(i)))
    evcount = {fid[i][1]: cnt[i] for i in by_kind["event"]}
    L = ["Fields below each event type, without `propertyTable` (see catalogue-properties.md). *kind*: `node`, "
         "`list`, `empty-record` (ENC-4) or the kind of an attribute value (`int`, `rational`, `decimal`, `bool`, "
         "`enum`, `int-list`, `typed:<prefix>` (TREE-2), `empty`, `text`). A field with several kinds has a row "
         "for each.", ""]
    for t in sorted(fields, key=lambda t: -evcount.get(t, 0)):
        L += ["## `%s` (%d projects)" % (t, evcount.get(t, 0)), "", "| field | kind | projects | fileVersion |",
              "|---|---|---|---|"]
        L += ["| `%s` | %s | %d | %s |" % x for x in sorted(fields[t])] + [""]
    write("catalogue-events.md", "Event fields", L)

    # property overrides --------------------------------------------------------------------------------
    kinds = collections.defaultdict(list)
    for i in by_kind["proptype"]:
        n, k = fid[i][1].rsplit(" : ", 1)
        kinds[n].append("%s (%d)" % (k, cnt[i]))
    enumvals = collections.defaultdict(list)
    for i in by_kind["propval"]:
        n, v = fid[i][1].split(" = ", 1)
        m = re.fullmatch(r'string: "(k\w+)"', v)
        if m:
            enumvals[n].append("`%s` (%d)" % (m.group(1), cnt[i]))
    L = ["Entries of `propertyTable/entries` (TREE-3): `propertyType`, the kinds of its `value` (number of "
         "projects), and enum values stored as `string: \"k…\"`.", "",
         "| propertyType | projects | fileVersion | value kinds | enum values | in SPEC |", "|---|---|---|---|---|---|"]
    for i in sorted(by_kind["prop"], key=lambda i: (-cnt[i], fid[i][1])):
        n = fid[i][1]
        L.append("| `%s` | %d | %s | %s | %s | %s |" % (n, cnt[i], rng(i), ", ".join(sorted(kinds[n])),
                                                       ", ".join(sorted(enumvals[n])[:12]), "yes" if n in toks else ""))
    write("catalogue-properties.md", "Property overrides", L)

    # enums -----------------------------------------------------------------------------------------------
    dom = collections.defaultdict(list)
    for i in by_kind["enum"]:
        k, v = fid[i][1].split("=", 1)
        dom[k].append((v, cnt[i]))
    L = ["Attributes of `score.dtn` whose value is an enum name (`k…`), with every value seen and the number of "
         "projects using it.", "", "| attribute | values |", "|---|---|"]
    for k in sorted(dom):
        L.append("| `%s` | %s |" % (k, ", ".join("`%s` (%d)" % x for x in sorted(dom[k], key=lambda x: -x[1]))))
    write("catalogue-enums.md", "Enum values", L)

    # options ---------------------------------------------------------------------------------------------
    opt = collections.defaultdict(lambda: collections.defaultdict(collections.Counter))   # path -> fv -> value
    total = collections.defaultdict(collections.Counter)
    for i in by_kind["optval"]:
        pth, v = fid[i][1].rsplit("=", 1)
        total[pth][v] += cnt[i]
        for f, c in fv_feats.items():
            if c[i]:
                opt[pth][f][v] += c[i]
    opt_min = max(10, min_per_version)          # small groups make the most common value noisy
    big = sorted((f for f in fv_count if fv_count[f] >= opt_min and f != "None"), key=vkey)
    changed = []
    for pth, per in opt.items():
        tops = [(f, per[f].most_common(1)[0][0]) for f in big if per[f]]
        strong = all(per[f].most_common(1)[0][1] >= 0.8 * fv_count[f] for f, _ in tops)
        seq_vals = [v for k, v in enumerate(v for _, v in tops) if k == 0 or v != tops[k - 1][1]]
        if strong and len(seq_vals) > 1 and len(seq_vals) == len(set(seq_vals)):
            seq, last = [], None
            for f, v in tops:
                if v != last:
                    seq.append("%s: `%s`" % (f, v))
                    last = v
            changed.append((pth, " → ".join(seq)))
    L = ["Option values that are numbers, booleans or enum names. *Most common* is the value most projects have, "
         "usually the default of the Dorico version that wrote them; it is not proof of the default.", "",
         "## Most common value changed between fileVersions (%d options)" % len(changed), "",
         "Only fileVersions with %d or more projects; only options where at least 80%% of the projects of each "
         "of them share the value and the value never returns to an earlier one." % opt_min, "", "| option | most common value |",
         "|---|---|"]
    L += ["| `%s` | %s |" % x for x in sorted(changed)]
    L += ["", "## All options (%d)" % len(total), "", "| option | most common value (share of projects) | values seen |",
          "|---|---|---|"]
    for pth in sorted(total):
        c = total[pth]
        v, n = c.most_common(1)[0]
        L.append("| `%s` | `%s` (%d%%) | %d |" % (pth, v, 100 * n // max(sum(c.values()), 1), len(c)))
    write("catalogue-options.md", "Option values", L)

    # identifiers ------------------------------------------------------------------------------------------
    refs = collections.defaultdict(dict)
    for i in by_kind["idref"]:
        left, res = fid[i][1].rsplit(": ", 1)
        refs[left][res] = cnt[i]
    L = ["Attributes holding integer identifiers (key ending in `ID`, and the aliases in `survey.py`) and the "
         "item that defines them. *resolves*: projects in which every value of the attribute is defined (−1 "
         "ignored); *broken*: projects with at least one undefined value; *no definition*: the identifier is "
         "not defined anywhere in `score.dtn`.", "", "| attribute | refers to | resolves | broken | no definition |",
         "|---|---|---|---|---|"]
    for left in sorted(refs):
        pth, fam = left.split(" -> ")
        r = refs[left]
        L.append("| `%s` | `%s` | %s | %s | %s |" % (pth, fam, r.get("ok", ""), r.get("broken", ""),
                                                   r.get("no definition", "")))
    write("catalogue-ids.md", "Identifier references", L)

    # library entities (string ids) -----------------------------------------------------------------------
    ns = collections.defaultdict(list)
    for i in by_kind["entns"]:
        coll, pre = fid[i][1].rsplit(" : ", 1)
        ns[coll].append((pre, cnt[i]))
    L = ["Library entities are identified by strings (`entityID`), not by integers (CAT-2 covers integers). The "
         "survey keeps only the part of each id before its first dot, and user-made ids only as `user`.", "",
         "## Id prefix per collection (LIB-4)", "",
         "The collection is the node above `entities`. *prefixes*: each prefix with the number of projects using "
         "it in that collection.", "", "| collection | prefixes |", "|---|---|"]
    for coll in sorted(ns, key=lambda c: -max(n for _, n in ns[c])):
        L.append("| `%s` | %s |" % (coll, ", ".join("`%s` (%d)" % x for x in sorted(ns[coll], key=lambda x: -x[1]))))
    rf = collections.defaultdict(dict)
    for i in by_kind["entref"]:
        a, st = fid[i][1].rsplit(" : ", 1)
        rf[a][st] = cnt[i]
    L += ["", "## References by entity id (LIB-5)", "",
          "Attributes whose key ends in `EntityID` or `EntityIDs` (comma-separated), and `techniqueID`. *resolves*: "
          "projects in which at least one value names an entity stored in the project (the library in "
          "`score.dtn` or `scorelibrary.dtn`); *missing*: projects with a value naming an entity that is not "
          "stored (usually a built-in Dorico entity); *missing (user id)*: a value naming a user-made entity that "
          "is not stored (a dangling reference). A project can count in several columns.", "",
          "| attribute | resolves | missing | missing (user id) |", "|---|---|---|---|"]
    for a in sorted(rf, key=lambda a: -sum(rf[a].values())):
        r = rf[a]
        L.append("| `%s` | %s | %s | %s |" % (a, r.get("resolves", ""), r.get("missing", ""), r.get("missing (user id)", "")))
    other = sorted(((fid[i][1], cnt[i]) for i in by_kind["entrefkey"]), key=lambda x: -x[1])
    L += ["", "Other attributes whose values name entities stored in the project (single ids or comma-separated "
          "lists; the key does not say so). Projects in which this happens:", "",
          ", ".join("`%s` (%d)" % x for x in other) or "none"]
    par = collections.defaultdict(list)
    for i in by_kind["entparent"]:
        coll, kind = fid[i][1].rsplit(" : ", 1)
        par[coll].append((kind, cnt[i]))
    L += ["", "## `parentEntityID` per collection (LIB-6)", "",
          "*empty*: no parent. Otherwise the parent id (built-in ids only; `user` for user-made ones) and whether "
          "the parent is stored in the project. Projects per value.", "", "| collection | parents |", "|---|---|"]
    for coll in sorted(par, key=lambda c: -max(n for _, n in par[c])):
        L.append("| `%s` | %s |" % (coll, ", ".join("`%s` (%d)" % x for x in sorted(par[coll], key=lambda x: -x[1])[:10])))
    ru = collections.defaultdict(dict)
    for i in by_kind["entrule"]:
        name, st = fid[i][1].rsplit(" : ", 1)
        ru[name][st] = cnt[i]
    L += ["", "## Rules (LIB-7, LAY-9, PLAY-1)", "", "Projects in which the rule holds for every instance, and "
          "projects with at least one exception.", "", "| rule | holds | broken |", "|---|---|---|"]
    L += ["| %s | %s | %s |" % (n, ru[n].get("holds", 0), ru[n].get("broken", 0)) for n in sorted(ru)]
    write("catalogue-entities.md", "Library entities and their ids", L)

    # history ------------------------------------------------------------------------------------------------
    fvl, named, changes = format_changes(fid, fv_feats, fv_count, fv_names, min_per_version)
    L = ["Paths absent from every project up to a `fileVersion` and present in at least 90%% of the projects of "
         "every later one (added), or the reverse (removed); fileVersions with %d or more projects: %s. Paths "
         "that depend on the music do not follow this pattern and are not listed." % (
             min_per_version, ", ".join("%s (%d)" % (f, fv_count[f]) for f in fvl)), ""]
    for f in fvl:
        for what in ("added", "removed"):
            paths = changes[f][what]
            if paths:
                coll = collapse(paths)
                L += ["## %s in %s (%s), %d paths" % (what.capitalize(), f, named[f] or "Dorico version not recorded",
                                                      len(paths)), ""]
                L += ["- `%s`%s" % (p, " (+%d below)" % coll[p] if coll[p] else "") for p in sorted(coll)] + [""]
    write("catalogue-history.md", "Format history by fileVersion", L)

    # container -------------------------------------------------------------------------------------------------
    L = ["## ZIP members", "", "| member | projects | fileVersion |", "|---|---|---|"]
    L += ["| `%s` | %d | %s |" % (fid[i][1], cnt[i], rng(i)) for i in sorted(by_kind["member"], key=lambda i: -cnt[i])]
    L += ["", "## XML elements in members", "", "| member: element path | projects | fileVersion |", "|---|---|---|"]
    L += ["| `%s` | %d | %s |" % (fid[i][1], cnt[i], rng(i)) for i in sorted(by_kind["xml"], key=lambda i: fid[i][1])]
    write("catalogue-container.md", "Container: ZIP members and XML files", L)


# ------------------------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("scan", "report", "catalogue"))
    ap.add_argument("dirs", nargs="*", help="folders (or files) to survey")
    ap.add_argument("--db", default="dorico-survey.sqlite", help="results database (default: %(default)s)")
    ap.add_argument("--out", default="dorico-survey-report.md", help="Markdown report (default: %(default)s)")
    ap.add_argument("--json", default="dorico-survey-summary.json", help="path-free JSON summary; '' to skip")
    ap.add_argument("--baseline", action="append", default=[], metavar="DIR",
                    help="files already studied (e.g. the corpus behind SPEC.md); repeatable")
    ap.add_argument("--no-fixtures", action="store_true", help="do not use fixtures/*.dorico as baseline")
    ap.add_argument("--settle", type=float, default=60, help="skip files written in the last N seconds (60)")
    ap.add_argument("--jobs", type=int, default=max(1, min(6, (os.cpu_count() or 2) - 1)))
    ap.add_argument("--no-checks", action="store_true", help="skip the SPEC checks (faster)")
    ap.add_argument("--limit", type=int, help="analyse at most N files in this run (for a trial)")
    ap.add_argument("--min-per-version", type=int, default=3,
                    help="projects a version needs to count in section 6 (default 3)")
    ap.add_argument("--catalogue-out", default="dorico-catalogue", help="folder for `catalogue` (default: %(default)s)")
    ap.add_argument("--top", type=int, default=40, help="items per report section (default 40)")
    a = ap.parse_args()
    if a.command == "scan" and not a.dirs:
        ap.error("scan needs at least one folder")
    db = DB(a.db)
    run_id = db.c.execute("INSERT INTO runs (started, args) VALUES (?, ?)",
                          (time.time(), json.dumps(sys.argv[1:]))).lastrowid
    db.c.commit()
    if a.command == "scan":
        base = list(a.baseline)
        if not a.no_fixtures:
            base.append(os.path.join(ROOT, "fixtures"))
        st = scan(db, base, "baseline", 0, a.jobs, not a.no_checks, run_id)
        print("baseline: %s" % dict(st), file=sys.stderr)
        st = scan(db, a.dirs, "survey", a.settle, a.jobs, not a.no_checks, run_id, a.limit)
        print("survey: %s" % dict(st), file=sys.stderr)
    if a.command == "catalogue":
        catalogue(db, a.catalogue_out, a.min_per_version)
    else:
        report(db, a.out, a.json, a.top, run_id, a.min_per_version)
    db.c.execute("UPDATE runs SET finished = ? WHERE id = ?", (time.time(), run_id))
    db.c.commit()


if __name__ == "__main__":
    main()
