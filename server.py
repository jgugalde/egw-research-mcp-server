"""egw-research MCP server (stdio, Python standard library only).

Lets an MCP client such as Claude search, read and quote Ellen G. White's
Complete Published Writings from a local index (egw.sqlite) built by
build_index.py from your own EGW Research 2008 (Folio Views) export.

Run by the client, not by hand:  python server.py
Environment: EGW_DB  path to the index (default: egw.sqlite beside this file).
If egw.sqlite.new exists at start-up it replaces egw.sqlite first.
Tools are listed in TOOLS below and documented in docs/TOOLS.md.
"""
import json
import os
import re
import sqlite3
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("EGW_DB", os.path.join(HERE, "egw.sqlite"))
SERVER_INFO = {"name": "egw-research", "version": "1.2.0"}
PROTOCOLS = ["2025-06-18", "2025-03-26", "2024-11-05"]
MAX_OUT = 60000          # characters per tool result

_db = None


def db():
    global _db
    if _db is None:
        new = DB_PATH + ".new"
        if os.path.exists(new):          # a rebuilt index waiting to be swapped in
            try:
                os.replace(new, DB_PATH)
            except OSError as e:
                print("Could not install %s: %s" % (new, e), file=sys.stderr)
        if not os.path.exists(DB_PATH):
            raise RuntimeError("Index not found at %s. Run build_index.py first." % DB_PATH)
        uri = "file:" + DB_PATH.replace("\\", "/") + "?mode=ro"
        _db = sqlite3.connect(uri, uri=True, check_same_thread=False)
        _db.row_factory = sqlite3.Row
        cols = [r[1] for r in _db.execute("PRAGMA table_info(works)")]
        if "library" not in cols:
            raise RuntimeError("The index is from an older version. Rebuild it with build_index.py.")
    return _db


# ------------------------------------------------------------------ argument helpers
def arg_int(a, key, default, lo=None, hi=None):
    v = a.get(key, default)
    if v is None or v == "":
        v = default
    try:
        v = int(v)
    except (TypeError, ValueError):
        raise ValueError("%s must be a whole number, got %r" % (key, a.get(key)))
    if lo is not None:
        v = max(lo, v)
    if hi is not None:
        v = min(hi, v)
    return v


def arg_bool(a, key, default=False):
    v = a.get(key, default)
    if isinstance(v, str):
        return v.strip().lower() in ("1", "true", "yes", "y", "on")
    return bool(v)


def arg_list(a, key):
    v = a.get(key)
    if not v:
        return None
    if isinstance(v, str):
        v = [c for c in re.split(r"[,;\s]+", v) if c]
    return [str(c).strip() for c in v if str(c).strip()]


def clip(text):
    if len(text) <= MAX_OUT:
        return text
    return text[:MAX_OUT] + "\n\n[Output cut at %d characters. Ask for fewer results or use offset.]" % MAX_OUT


# ------------------------------------------------------------------ formatting
MONTHS = "January February March April May June July August September October November December".split()
MON_ABBR = {m[:3].lower(): i for i, m in enumerate(MONTHS, 1)}


LIB_NAMES = {"EGW": "Ellen G. White writings", "APL": "Words of the Adventist Pioneers",
             "HIST": "Historical Reference Works"}
LIB_ALIASES = {"egw": "EGW", "white": "EGW", "ellen white": "EGW", "apl": "APL", "pioneer": "APL",
               "pioneers": "APL", "adventist pioneers": "APL", "hist": "HIST", "historical": "HIST",
               "history": "HIST", "historical works": "HIST"}


def author_of(r):
    keys = r.keys()
    if "library" in keys and r["library"] == "EGW":
        return None
    a = r["author"] if "author" in keys else None
    if not a and "wauthor" in keys:
        a = r["wauthor"]
    return a


def place(r):
    parts = [r["title"]]
    a = author_of(r)
    if a:
        parts.insert(0, a)
    if r["heading"]:
        parts.append(r["heading"])
    if r["subheading"]:
        parts.append(r["subheading"])
    return " · ".join(parts)


def cite(r):
    ref = "{%s}" % r["ref"] if r["ref"] else "(no reference)"
    return "%s — %s" % (ref, place(r))


def fmt_para(r):
    if r["main"]:
        tag = ""
    elif r["library"] == "EGW":
        tag = " [editorial / not EGW text]"
    else:
        tag = " [no reference]"
    return "%s%s\n%s" % (cite(r), tag, r["text"])


# ------------------------------------------------------------------ works
def find_work_ids(codes):
    """Map user-supplied work codes to work ids (exact case first, then any case)."""
    if not codes:
        return None
    ids, bad = [], []
    for c in codes:
        rows = db().execute("SELECT id FROM works WHERE code=?", (c,)).fetchall()
        if not rows:
            rows = db().execute("SELECT id FROM works WHERE code=? COLLATE NOCASE", (c,)).fetchall()
        if not rows:
            bad.append(c)
        ids += [r[0] for r in rows]
    if bad:
        raise ValueError("No work with code %s. Use egw_list_works to find codes." % ", ".join(bad))
    return ids


# ------------------------------------------------------------------ search query
def fts_query(q, mode, distance=10):
    q = (q or "").strip()
    if not q:
        raise ValueError("The query is empty.")
    if mode == "fts":
        return q
    if mode == "phrase":
        words = re.findall(r"[\w]+", q)
        if not words:
            raise ValueError("The phrase has no words.")
        return '"%s"' % " ".join(words)
    terms = []
    for quoted, tok in re.findall(r'"([^"]+)"|(\S+)', q):
        if quoted:
            words = re.findall(r"\w+", quoted)
            if words:
                terms.append('"%s"' % " ".join(words))
            continue
        star = tok.endswith("*")
        words = re.findall(r"\w+", tok)
        if not words:
            continue
        if len(words) > 1:                    # self-denial, God's -> a phrase
            terms.append('"%s"' % " ".join(words) + ("*" if star else ""))
        else:
            terms.append('"%s"' % words[0] + ("*" if star else ""))
    if not terms:
        raise ValueError("The query has no searchable words.")
    if mode == "any":
        return " OR ".join(terms)
    if mode == "near":
        if len(terms) < 2:
            return terms[0]
        return "NEAR(%s, %d)" % (" ".join(terms), int(distance))
    return " AND ".join(terms)


YEAR = "COALESCE(CAST(substr(p.pdate,1,4) AS INTEGER), w.year)"
DATE_ORDER = ("COALESCE(p.pdate, CAST(w.year AS TEXT)) IS NULL, "   # undated items last
              "COALESCE(p.pdate, CAST(w.year AS TEXT)), p.id")
BASE = ("SELECT p.*, w.code AS wcode, w.title, w.year, w.section, w.library, w.author AS wauthor "
        "FROM paras p JOIN works w ON w.id=p.work_id ")


def libraries(a, works_given):
    """The libraries to search: EGW by default, unless the works chosen say otherwise."""
    v = a.get("library")
    if v in (None, "", []):
        return None if works_given else ["EGW"]
    vals = v if isinstance(v, list) else re.split(r"[,;]+", str(v))
    out = []
    for x in vals:
        x = str(x).strip()
        if not x:
            continue
        if x.lower() == "all":
            return None
        lib = LIB_ALIASES.get(x.lower()) or (x.upper() if x.upper() in LIB_NAMES else None)
        if not lib:
            raise ValueError("Unknown library %r. Use EGW, APL (Adventist Pioneers), HIST (historical works) or all." % x)
        out.append(lib)
    return out or ["EGW"]


def filters(a, where, params):
    ids = find_work_ids(arg_list(a, "works"))
    if ids:
        where.append("p.work_id IN (%s)" % ",".join("?" * len(ids)))
        params += ids
    libs = libraries(a, bool(ids))
    if libs:
        where.append("w.library IN (%s)" % ",".join("?" * len(libs)))
        params += libs
    if a.get("section"):
        where.append("w.section = ? COLLATE NOCASE")
        params.append(a["section"])
    if not arg_bool(a, "include_editorial"):
        where.append("p.main = 1")
    if a.get("year_from") not in (None, ""):
        where.append(YEAR + " >= ?")
        params.append(arg_int(a, "year_from", 0))
    if a.get("year_to") not in (None, ""):
        where.append(YEAR + " <= ?")
        params.append(arg_int(a, "year_to", 9999))


def run_fts(sql, params):
    try:
        return db().execute(sql, params)
    except sqlite3.OperationalError as e:
        raise ValueError("Search syntax problem (%s). Try mode 'all' or 'phrase'." % e)


# ------------------------------------------------------------------ references
REF_SPLIT = re.compile(r"[;\n]+")


def ref_where(ref):
    """Turn one user reference into (where, params, kind)."""
    s = ref.strip().strip("{}").strip()
    s = s.replace("\u2013", "-").replace("\u2014", "-")
    s = re.sub(r"\s+", " ", s)
    # Periodical: "RH, November 21, 1907 par. 3" / "RH Nov 21 1907" / "RH, Nov. 21, 1907, par 3-5"
    m = re.match(r"^(.+?),? ([A-Za-z]{3,9})\.? (\d{1,2}),? (\d{4})(?:,? ?(?:par\.?|p\.?|¶) ?(\d+)(?: ?- ?(\d+))?)?$", s)
    if m and m.group(2)[:3].lower() in MON_ABBR:
        code, mon, day, year, p1, p2 = m.groups()
        mon_n = MON_ABBR[mon[:3].lower()]
        iso = "%s-%02d-%02d" % (year, mon_n, int(day))
        where, params = "p.ref_code=? COLLATE NOCASE AND p.pdate=?", [code.strip(), iso]
        if p1:
            where += " AND p.para BETWEEN ? AND ?"
            params += [int(p1), int(p2 or p1)]
        return where, params, "periodical"
    # Periodical with ISO date: "ST 1893-01-02 par 3"
    m = re.match(r"^(.+?),? (\d{4})-(\d{2})-(\d{2})(?:,? ?(?:par\.?|p\.?) ?(\d+)(?: ?- ?(\d+))?)?$", s)
    if m:
        code, y, mo, d, p1, p2 = m.groups()
        where, params = "p.ref_code=? COLLATE NOCASE AND p.pdate=?", [code.strip(), "%s-%s-%s" % (y, mo, d)]
        if p1:
            where += " AND p.para BETWEEN ? AND ?"
            params += [int(p1), int(p2 or p1)]
        return where, params, "periodical"
    # Book range across pages: "DA 123.2-124.3"
    m = re.match(r"^(.+?) (\d+)[.:](\d+) ?- ?(\d+)[.:](\d+)$", s)
    if m:
        code, pg1, pa1, pg2, pa2 = m.groups()
        return ("p.ref_code=? AND (p.page*10000+p.para) BETWEEN ? AND ?",
                [code, int(pg1) * 10000 + int(pa1), int(pg2) * 10000 + int(pa2)], "book")
    # Book: "DA 123.2", "DA 123.2-5", "DA 123", "DA 123-125", "1MR 45.3", "GC88 a.1", "DA 123:2"
    m = re.match(r"^(.+?) (?:p\.? ?)?([0-9A-Za-z]{1,6})(?:[.:](\d+)(?: ?- ?(\d+))?)?(?: ?- ?(\d+))?$", s)
    if m:
        code, page, p1, p2, page2 = m.groups()
        code = code.strip().rstrip(",")
        if page.isdigit():
            if p1:
                return ("p.ref_code=? AND p.page=? AND p.para BETWEEN ? AND ?",
                        [code, int(page), int(p1), int(p2 or p1)], "book")
            return ("p.ref_code=? AND p.page BETWEEN ? AND ?",
                    [code, int(page), int(page2 or page)], "book")
        where, params = "p.ref_code=? AND p.page_label=?", [code, page]
        if p1:
            where += " AND p.para BETWEEN ? AND ?"
            params += [int(p1), int(p2 or p1)]
        return where, params, "book"
    raise ValueError("Could not read reference %r. Examples: 'DA 123.2', 'DA 123', 'GC 588.1-3', "
                     "'DA 123.2-124.1', 'RH, November 21, 1907 par. 3', 'ST Jan 2 1893'." % ref)


def lookup(ref, limit=300):
    exact = re.sub(r"\s+", " ", ref.strip().strip("{}").strip())
    rows = db().execute(BASE + "WHERE p.ref=? ORDER BY p.id LIMIT ?", (exact, limit)).fetchall()
    if rows:
        return rows
    where, params, kind = ref_where(ref.replace("\u00b6", " "))
    sql = BASE + "WHERE " + where + " ORDER BY p.id LIMIT ?"
    rows = db().execute(sql, params + [limit]).fetchall()
    if not rows and kind == "book":
        sql2 = sql.replace("p.ref_code=?", "p.ref_code=? COLLATE NOCASE", 1)
        rows = db().execute(sql2, params + [limit]).fetchall()
    return rows


def unique(rows):
    seen, out = set(), []
    for r in rows:
        key = (r["ref"], r["text"])
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out


# ------------------------------------------------------------------ tools
def t_search(a):
    mode = a.get("mode") or "all"
    limit = arg_int(a, "limit", 20, 1, 100)
    offset = arg_int(a, "offset", 0, 0)
    fq = fts_query(a.get("query"), mode, arg_int(a, "distance", 10, 1, 100))
    where, params = ["paras_fts MATCH ?"], [fq]
    filters(a, where, params)
    frm = ("FROM paras_fts f JOIN paras p ON p.id=f.rowid JOIN works w ON w.id=p.work_id WHERE "
           + " AND ".join(where))
    total = run_fts("SELECT count(*) " + frm, params).fetchone()[0]
    sort = a.get("sort") or "relevance"
    order = {"relevance": "f.rank", "chronological": DATE_ORDER, "canonical": "p.id"}.get(sort, "f.rank")
    full = arg_bool(a, "full_text")
    sql = ("SELECT p.*, w.title, w.year, w.library, w.author AS wauthor, "
           "snippet(paras_fts, 0, '«', '»', ' … ', 40) AS snip "
           + frm + " ORDER BY " + order + " LIMIT ? OFFSET ?")
    rows = run_fts(sql, params + [limit, offset]).fetchall()
    if not total:
        return "No paragraphs match %s.%s" % (fq, "" if arg_bool(a, "include_editorial") else
                                              " (Editorial text was excluded; set include_editorial to search it too.)")
    out = ["%d paragraphs match %s (showing %d-%d, sorted by %s)."
           % (total, fq, offset + 1 if rows else 0, offset + len(rows), sort)]
    for i, r in enumerate(rows, offset + 1):
        out.append("%d. %s%s\n   %s" % (i, cite(r), "" if r["main"] else " [editorial]",
                                       r["text"] if full else r["snip"]))
    if total > offset + len(rows):
        out.append("More results: call again with offset=%d." % (offset + len(rows)))
    return "\n".join(out)


def t_count(a):
    fq = fts_query(a.get("query"), a.get("mode") or "all", arg_int(a, "distance", 10, 1, 100))
    where, params = ["paras_fts MATCH ?"], [fq]
    filters(a, where, params)
    frm = ("FROM paras_fts f JOIN paras p ON p.id=f.rowid JOIN works w ON w.id=p.work_id WHERE "
           + " AND ".join(where))
    rows = run_fts("SELECT w.code, w.title, w.section, w.library, count(*) n " + frm +
                   " GROUP BY w.id ORDER BY n DESC", params).fetchall()
    total = sum(r["n"] for r in rows)
    if not total:
        return "No paragraphs match %s." % fq
    by_sec = {}
    multi = len({r["library"] for r in rows}) > 1
    for r in rows:
        key = ("%s %s" % (r["library"], r["section"])) if multi else r["section"]
        by_sec[key] = by_sec.get(key, 0) + r["n"]
    lim = arg_int(a, "limit", 40, 1, 500)
    out = ["%d matching paragraphs in %d works for %s." % (total, len(rows), fq),
           "By collection: " + ", ".join("%s %d" % kv for kv in sorted(by_sec.items(), key=lambda x: -x[1]))]
    out += ["%5d  %s%s - %s" % (r["n"], (r["library"] + ":") if multi else "", r["code"], r["title"])
            for r in rows[:lim]]
    if len(rows) > lim:
        out.append("(%d more works; raise limit to see them)" % (len(rows) - lim))
    if arg_bool(a, "by_decade"):
        dec = run_fts("SELECT (" + YEAR + "/10)*10 d, count(*) n " + frm +
                      " GROUP BY d ORDER BY d", params).fetchall()
        out.append("By decade (periodical date, else the work's publication year): " +
                   ", ".join("%ss %d" % (r["d"], r["n"]) for r in dec if r["d"]))
        out.append("Note: compilations carry their compilation year, not the year she wrote the passage.")
    return "\n".join(out)


def t_get(a):
    refs = a.get("refs") or a.get("ref") or ""
    if isinstance(refs, list):
        refs = ";".join(str(x) for x in refs)
    refs = [x for x in REF_SPLIT.split(refs) if x.strip()]
    if not refs:
        raise ValueError("Give at least one reference, e.g. 'DA 123.2'.")
    out = []
    for ref in refs[:50]:
        try:
            rows = unique(lookup(ref))
        except ValueError as e:
            out.append(str(e))
            continue
        if not rows:
            out.append("%s: not found. Check the work code with egw_list_works, or search for the words."
                       % ref.strip())
            continue
        out += [fmt_para(r) for r in rows]
        if len(rows) >= 300:
            out.append("(Stopped at 300 paragraphs.)")
    return clip("\n\n".join(out))


def t_context(a):
    if not a.get("ref"):
        raise ValueError("ref is required, e.g. 'DA 123.2'.")
    rows = lookup(a["ref"], limit=5)
    if not rows:
        return "%s: not found." % a["ref"]
    before = arg_int(a, "before", 3, 0, 40)
    after = arg_int(a, "after", 3, 0, 40)
    out = []
    if len(unique(rows)) > 1:
        out.append("Note: %s occurs %d times; showing context for the first." % (a["ref"], len(unique(rows))))
    r = rows[0]
    ctx = db().execute(BASE + "WHERE p.work_id=? AND p.seq BETWEEN ? AND ? ORDER BY p.seq",
                       (r["work_id"], r["seq"] - before, r["seq"] + after)).fetchall()
    out += [("▶ " if c["id"] == r["id"] else "") + fmt_para(c) for c in ctx]
    return clip("\n\n".join(out))


def t_read(a):
    if not a.get("work"):
        raise ValueError("work is required, e.g. 'SC'.")
    ids = find_work_ids([a["work"]])
    limit = arg_int(a, "count", 25, 1, 80)
    if a.get("heading"):
        h = db().execute("SELECT work_id, seq FROM paras WHERE work_id IN (%s) AND "
                         "(heading LIKE ? OR subheading LIKE ?) ORDER BY id LIMIT 1"
                         % ",".join("?" * len(ids)),
                         ids + ["%" + a["heading"] + "%"] * 2).fetchone()
        if not h:
            return "No heading containing %r in %s. Use egw_outline to list headings." % (a["heading"], a["work"])
        wid, start = h["work_id"], h["seq"]
    elif a.get("from_ref"):
        rows = lookup(a["from_ref"], limit=1)
        if not rows:
            return "%s: not found." % a["from_ref"]
        wid, start = rows[0]["work_id"], rows[0]["seq"]
    else:
        wid, start = ids[0], arg_int(a, "start", 1, 1)
    rows = db().execute(BASE + "WHERE p.work_id=? AND p.seq>=? ORDER BY p.seq LIMIT ?",
                        (wid, start, limit)).fetchall()
    if not rows:
        return "Nothing to read there (the work has fewer paragraphs)."
    out, last_h, last_s = ["%s - %s" % (rows[0]["wcode"], rows[0]["title"])], object(), object()
    for r in rows:
        if r["heading"] != last_h:
            out.append("## %s" % (r["heading"] or "(untitled)"))
            last_h, last_s = r["heading"], object()
        if r["subheading"] != last_s:
            if r["subheading"]:
                out.append("### %s" % r["subheading"])
            last_s = r["subheading"]
        out.append(("{%s} " % r["ref"] if r["ref"] else "[no reference] ") + r["text"])
    nxt = db().execute("SELECT 1 FROM paras WHERE work_id=? AND seq>?", (wid, rows[-1]["seq"])).fetchone()
    if nxt:
        out.append("(continue: egw_read work=%s start=%d)" % (rows[0]["wcode"], rows[-1]["seq"] + 1))
    else:
        out.append("(end of work)")
    return clip("\n\n".join(out))


def t_list_works(a):
    where, params = [], []
    libs = libraries(a, False) if a.get("library") else None
    if libs:
        where.append("library IN (%s)" % ",".join("?" * len(libs)))
        params += libs
    if a.get("section"):
        where.append("section=? COLLATE NOCASE")
        params.append(a["section"])
    if a.get("query"):
        where.append("(title LIKE ? OR code LIKE ? OR author LIKE ?)")
        params += ["%" + a["query"] + "%"] * 3
    rows = db().execute("SELECT * FROM works" + (" WHERE " + " AND ".join(where) if where else "")
                        + " ORDER BY library='HIST', library='APL', "
                        "(SELECT min(id) FROM works w2 WHERE w2.library=works.library AND w2.section=works.section), id",
                        params).fetchall()
    if not rows:
        return "No works match."
    out, sec = ["%d works" % len(rows)], None
    for r in rows:
        if (r["library"], r["section"]) != sec:
            sec = (r["library"], r["section"])
            out.append("\n# %s — %s" % (LIB_NAMES.get(r["library"], r["library"]), r["section"]))
        by = (" — %s" % r["author"]) if r["author"] and r["library"] != "EGW" else ""
        yr = (" (%s)" % r["year"]) if r["year"] and r["library"] != "EGW" else ""
        out.append("%s - %s%s%s  [%d paragraphs]" % (r["code"], r["title"], yr, by, r["n_paras"]))
    return clip("\n".join(out))


def t_outline(a):
    if not a.get("work"):
        raise ValueError("work is required, e.g. 'DA' or 'RH'.")
    ids = find_work_ids([a["work"]])
    limit = arg_int(a, "limit", 150, 1, 1000)
    offset = arg_int(a, "offset", 0, 0)
    out = []
    for wid in ids:
        w = db().execute("SELECT * FROM works WHERE id=?", (wid,)).fetchone()
        where, params = ["work_id=?"], [wid]
        if a.get("year"):
            where.append("substr(pdate,1,4)=?")
            params.append(str(arg_int(a, "year", 0)))
        if a.get("contains"):
            where.append("heading LIKE ?")
            params.append("%" + a["contains"] + "%")
        groups = db().execute(
            "SELECT heading, min(seq) s, count(*) n, min(CASE WHEN ref IS NOT NULL THEN id END) fid "
            "FROM paras WHERE " + " AND ".join(where) + " GROUP BY heading ORDER BY s", params).fetchall()
        out.append("%s - %s (%s, %s): %d sections%s" % (w["code"], w["title"], w["library"], w["section"], len(groups),
                                                   " (showing %d-%d)" % (offset + 1, min(len(groups), offset + limit))
                                                   if len(groups) > limit else ""))
        for g in groups[offset:offset + limit]:
            first = db().execute("SELECT ref FROM paras WHERE id=?", (g["fid"],)).fetchone() if g["fid"] else None
            out.append("  %s  — %d paras, starts %s (seq %d)" % (
                g["heading"] or "(untitled)", g["n"], "{%s}" % first[0] if first else "-", g["s"]))
        if len(groups) > offset + limit:
            out.append("  ... more: offset=%d (or filter with year / contains)" % (offset + limit))
    return clip("\n".join(out))


EXTRA_BIBLE = {"jn": "John", "jno": "John", "mt": "Matthew", "mk": "Mark", "lk": "Luke",
               "ac": "Acts", "ro": "Romans", "re": "Revelation", "gn": "Genesis",
               "pss": "Psalms", "song": "Song of Solomon", "sos": "Song of Solomon",
               "qoh": "Ecclesiastes", "apoc": "Revelation"}
_BIBLE = None


def bible():
    global _BIBLE
    if _BIBLE is None:
        sys.path.insert(0, HERE)
        from build_index import ALIAS, BOOKS
        _BIBLE = (dict(ALIAS, **EXTRA_BIBLE), [b for b, _ in BOOKS])
    return _BIBLE


def parse_bible(ref):
    alias, canon = bible()
    s = (ref or "").strip().replace("\u2013", "-")
    m = re.match(r"^((?:[123]|I{1,3})\s*[A-Za-z][A-Za-z ]*?|[A-Za-z][A-Za-z ]*?)\.?\s*(\d+)"
                 r"(?:\s*:\s*(\d+)(?:\s*-\s*(\d+))?)?\s*$", s)
    if not m:
        raise ValueError("Could not read Bible reference %r (try 'John 3:16', 'Rev 14:6-12', 'Daniel 8')." % ref)
    raw = re.sub(r"\s+", " ", m.group(1)).strip().lower()
    raw = re.sub(r"^(iii|ii|i) ", lambda x: {"i": "1 ", "ii": "2 ", "iii": "3 "}[x.group(1)], raw)
    raw = re.sub(r"^([123])(?=[a-z])", r"\1 ", raw)
    book = alias.get(raw)
    if not book:
        cands = [b for b in canon if b.lower().startswith(raw)]
        if len(cands) != 1:
            raise ValueError("Unknown or ambiguous Bible book %r%s." % (
                m.group(1), (" (could be %s)" % ", ".join(cands)) if cands else ""))
        book = cands[0]
    ch = int(m.group(2))
    v1 = int(m.group(3)) if m.group(3) else None
    v2 = int(m.group(4)) if m.group(4) else v1
    if v1 is not None and v2 < v1:
        v1, v2 = v2, v1
    return book, ch, v1, v2


def t_scripture(a):
    book, ch, v1, v2 = parse_bible(a.get("reference"))
    limit = arg_int(a, "limit", 25, 1, 100)
    offset = arg_int(a, "offset", 0, 0)
    where, params = ["s.book=?", "s.chapter=?"], [book, ch]
    if v1 is not None:
        where.append("s.v1<=? AND s.v2>=?")
        params += [v2, v1]
    filters(a, where, params)
    frm = ("FROM scripture s JOIN paras p ON p.id=s.para_id JOIN works w ON w.id=p.work_id WHERE "
           + " AND ".join(where))
    total = db().execute("SELECT count(DISTINCT p.id) " + frm, params).fetchone()[0]
    order = DATE_ORDER if a.get("sort") == "chronological" else "w.section!='BOOKS', p.id"
    rows = db().execute("SELECT DISTINCT p.*, w.title, w.year, w.section, w.library, w.author AS wauthor " + frm +
                        " ORDER BY " + order + " LIMIT ? OFFSET ?", params + [limit, offset]).fetchall()
    label = "%s %d%s" % (book, ch, (":%d" % v1 + ("-%d" % v2 if v2 != v1 else "")) if v1 else "")
    if not total:
        return "No paragraphs cite %s with a chapter:verse reference." % label
    out = ["%d paragraphs cite %s (showing %d-%d)." % (total, label, offset + 1, offset + len(rows))]
    if arg_bool(a, "full_text", True):
        out += [fmt_para(r) for r in rows]
        sep = "\n\n"
    else:
        out += ["%d. %s" % (i, cite(r)) for i, r in enumerate(rows, offset + 1)]
        sep = "\n"
    if total > offset + len(rows):
        out.append("More: offset=%d" % (offset + len(rows)))
    return clip(sep.join(out))


def t_about(a):
    m = dict(db().execute("SELECT key, value FROM meta").fetchall())
    ns = db().execute("SELECT count(*) FROM scripture").fetchone()[0]
    out = ["EGW Research index (schema %s) built %s from %s. %d Bible citations."
           % (m.get("schema", "1"), m.get("built"), m.get("source"), ns)]
    for lib in db().execute("SELECT DISTINCT library FROM works ORDER BY library='HIST', library='APL'"):
        lib = lib[0]
        n = db().execute("SELECT count(*), sum(p.main), sum(p.ref IS NOT NULL) FROM paras p JOIN works w "
                         "ON w.id=p.work_id WHERE w.library=?", (lib,)).fetchone()
        out.append("\n%s (library=%s): %d paragraphs, %d with references" % (LIB_NAMES.get(lib, lib), lib, n[0], n[2]))
        for r in db().execute("SELECT section, count(*), sum(n_paras) FROM works WHERE library=? "
                              "GROUP BY section ORDER BY 3 DESC", (lib,)):
            out.append("  %s: %d works, %d paragraphs" % tuple(r))
    return ("\n".join(out) + "\n\nSearches cover the Ellen White writings unless library is set." +
            "\nSource: EGW Research 2008 CD-ROM (Ellen G. White Estate). Cite quotations by the "
            "{reference} shown with each paragraph; Historical Reference Works have no printed "
            "references, so they are cited by work code and paragraph number (e.g. {HRSC \u00b6808}).")


STR, INT, BOOL = {"type": "string"}, {"type": "integer"}, {"type": "boolean"}
WORKS = {"type": "array", "items": {"type": "string"},
         "description": "Limit to these work codes, e.g. [\"DA\",\"GC\",\"RH\"]."}
SECTION = dict(STR, description="Collection within a library: BOOKS, PERIODICALS, PAMPHLETS, MANUSCRIPT RELEASES, "
                                 "MISCELLANEOUS COLLECTIONS (Ellen White); BOOKS, PERIODICALS, PAMPHLETS, LETTERS, "
                                 "STUDY GUIDES, SERMONS (Pioneers); HISTORICAL WORKS.")
LIBRARY = dict(STR, description="Which writings: EGW = Ellen G. White (default), APL = Words of the Adventist "
                                "Pioneers, HIST = Historical Reference Works (D'Aubigne, Edersheim, Foxe, Luther, "
                                "Wylie), or all. Several may be comma-separated, e.g. \"EGW,APL\". When works are "
                                "given, the default is every library those works belong to.")
COMMON = {"library": LIBRARY, "works": WORKS, "section": SECTION,
          "year_from": dict(INT, description="Periodical date year, else the work's publication year."),
          "year_to": INT,
          "include_editorial": dict(BOOL, description="Also search prefaces, forewords and compilers' notes (default false).")}

TOOLS = [
    ("egw_search", t_search,
     "Full-text search of Ellen G. White's Complete Published Writings (default) and, with library, the "
     "Words of the Adventist Pioneers (J. White, Bates, Andrews, U. Smith, A. T. Jones, Waggoner, Miller, "
     "Himes and others, with their periodicals) and Historical Reference Works. Returns paragraphs with "
     "their exact {references}.",
     dict({"query": dict(STR, description="Words to find. Quote a phrase inside the query; add * for a prefix (sanctif*)."),
           "mode": dict(STR, enum=["all", "phrase", "any", "near", "fts"],
                        description="all words (default), exact phrase, any word, words near each other, or raw SQLite FTS5 syntax."),
           "distance": dict(INT, description="For mode=near: max words apart (default 10)."),
           "sort": dict(STR, enum=["relevance", "chronological", "canonical"]),
           "full_text": dict(BOOL, description="Return whole paragraphs instead of snippets."),
           "limit": dict(INT, description="1-100, default 20."), "offset": INT}, **COMMON),
     ["query"]),
    ("egw_count", t_count,
     "Count how often a word or phrase occurs, broken down by work, collection and optionally decade. "
     "Set library to compare Ellen White with the pioneers.",
     dict({"query": STR, "mode": dict(STR, enum=["all", "phrase", "any", "near", "fts"]), "distance": INT,
           "by_decade": BOOL, "limit": dict(INT, description="Works to list (default 40).")}, **COMMON),
     ["query"]),
    ("egw_get", t_get,
     "Get the exact text of paragraphs by reference: 'DA 123.2', 'DA 123.2-4', 'DA 123' (whole page), "
     "'DA 123-125', 'DA 123.2-124.1', '1MR 45.3', 'RH, November 21, 1907 par. 3', 'ST Jan 2 1893' "
     "(whole article). Pioneer references as printed, e.g. '1865 JNA, CRBJ 5.1' or 'CRBJ 5.1'; historical "
     "works as 'HRSC ¶808'. Separate several refs with ';'. Use this to verify a quotation.",
     {"refs": dict(STR, description="One or more references separated by ';'.")}, ["refs"]),
    ("egw_context", t_context,
     "Show the paragraphs before and after a reference, to read a quotation in context.",
     {"ref": STR, "before": dict(INT, description="Default 3, max 40."),
      "after": dict(INT, description="Default 3, max 40.")}, ["ref"]),
    ("egw_read", t_read,
     "Read a work in order: from a chapter/article heading, from a reference, or from a paragraph number.",
     {"work": dict(STR, description="Work code, e.g. DA, GC, 1T, RH."),
      "heading": dict(STR, description="Text contained in the chapter or article heading."),
      "from_ref": STR, "start": dict(INT, description="Paragraph sequence number in the work."),
      "count": dict(INT, description="Paragraphs to return, max 80, default 25.")}, ["work"]),
    ("egw_list_works", t_list_works,
     "List works with their codes, by library: Ellen White's writings, the Adventist Pioneers (with "
     "authors and years) and the Historical Reference Works. Search by title, code or author.",
     {"library": dict(STR, description="EGW, APL, HIST or all (default all)."), "section": SECTION,
      "query": dict(STR, description="Text in the title, code or author name.")}, []),
    ("egw_outline", t_outline,
     "List the chapters of a book, or the articles of a periodical, with the reference each starts at.",
     {"work": STR, "year": dict(INT, description="Periodicals: only articles from this year."),
      "contains": dict(STR, description="Only headings containing this text."),
      "limit": dict(INT, description="Default 150."), "offset": INT}, ["work"]),
    ("egw_scripture", t_scripture,
     "Find paragraphs that cite a Bible passage by chapter and verse, e.g. 'John 3:16', 'Rev 14:6-12', "
     "'Daniel 8'. Ellen White by default; set library for the pioneers or historical works.",
     dict({"reference": STR, "sort": dict(STR, enum=["books_first", "chronological"]),
           "full_text": dict(BOOL, description="Whole paragraphs (default true) or just references."),
           "limit": INT, "offset": INT}, **COMMON), ["reference"]),
    ("egw_about", t_about, "Describe the local index: libraries, build date and contents.", {}, []),
]
TOOL_MAP = {t[0]: t[1] for t in TOOLS}


def tool_list():
    return [{"name": n, "description": d,
             "inputSchema": {"type": "object", "properties": props, "required": req},
             "annotations": {"readOnlyHint": True, "openWorldHint": False}}
            for n, _, d, props, req in TOOLS]


# ------------------------------------------------------------------ JSON-RPC over stdio
def send(msg):
    sys.stdout.buffer.write(json.dumps(msg, ensure_ascii=False).encode("utf-8") + b"\n")
    sys.stdout.buffer.flush()


def handle(req):
    if not isinstance(req, dict):
        send({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid request"}})
        return
    method, rid = req.get("method"), req.get("id")
    if rid is None:
        return  # notification
    try:
        if method == "initialize":
            want = (req.get("params") or {}).get("protocolVersion")
            result = {"protocolVersion": want if want in PROTOCOLS else PROTOCOLS[0],
                      "capabilities": {"tools": {"listChanged": False}},
                      "serverInfo": SERVER_INFO,
                      "instructions": "Local search of Ellen G. White's published writings. Quote only text "
                                      "returned by these tools and give its {reference}."}
        elif method == "tools/list":
            result = {"tools": tool_list()}
        elif method == "tools/call":
            p = req.get("params") or {}
            fn = TOOL_MAP.get(p.get("name"))
            if not fn:
                send({"jsonrpc": "2.0", "id": rid,
                      "error": {"code": -32602, "message": "Unknown tool %s" % p.get("name")}})
                return
            args = p.get("arguments") or {}
            if not isinstance(args, dict):
                args = {}
            try:
                result = {"content": [{"type": "text", "text": fn(args)}]}
            except Exception as e:  # reported to the model as a tool error
                if not isinstance(e, ValueError):
                    traceback.print_exc(file=sys.stderr)
                result = {"content": [{"type": "text", "text": "Error: %s" % e}], "isError": True}
        elif method == "ping":
            result = {}
        elif method in ("resources/list", "prompts/list"):
            result = {"resources": []} if method == "resources/list" else {"prompts": []}
        else:
            send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found"}})
            return
        send({"jsonrpc": "2.0", "id": rid, "result": result})
    except Exception as e:
        traceback.print_exc(file=sys.stderr)
        send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32603, "message": str(e)}})


def main():
    for line in sys.stdin.buffer:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line.decode("utf-8"))
        except Exception:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
            continue
        if isinstance(req, list):
            for r in req:
                handle(r)
        else:
            handle(req)


if __name__ == "__main__":
    main()
