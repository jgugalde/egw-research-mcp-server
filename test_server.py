"""End-to-end tests for server.py over the MCP stdio protocol.

Starts server.py as a subprocess, speaks JSON-RPC to it exactly as Claude
does, and checks every tool against known passages in the EGW Research 2008
Complete Published Writings (so it needs an index built from that export).

Usage:
    python test_server.py                       # uses egw.sqlite next to server.py
    EGW_DB=path/to/egw.sqlite python test_server.py
Exit code 0 when every check passes.
"""
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
proc = subprocess.Popen([sys.executable, os.path.join(HERE, "server.py")], stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=os.environ.copy())
_id = [0]
fails, slow = [], []


def raw(line):
    proc.stdin.write(line.encode() + b"\n")
    proc.stdin.flush()


def rpc(method, params=None, expect_reply=True):
    _id[0] += 1
    msg = {"jsonrpc": "2.0", "id": _id[0], "method": method}
    if params is not None:
        msg["params"] = params
    raw(json.dumps(msg))
    return json.loads(proc.stdout.readline()) if expect_reply else None


def call(name, args):
    t = time.time()
    r = rpc("tools/call", {"name": name, "arguments": args})
    ms = (time.time() - t) * 1000
    if ms > 1500:
        slow.append((name, args, int(ms)))
    res = r.get("result") or {}
    text = (res.get("content") or [{}])[0].get("text", "") if res else json.dumps(r.get("error"))
    return text, bool(res.get("isError")) or "error" in r, ms


def check(label, cond, text=""):
    status = "PASS" if cond else "FAIL"
    if not cond:
        fails.append(label)
    print("%s  %s%s" % (status, label, "" if cond else "\n      -> " + text[:400].replace("\n", " | ")))


def count_paras(text):
    return len(re.findall(r"^(?:▶ )?\{[^}]+\} — ", text, re.M))


def total(text):
    m = re.match(r"(\d+) (?:paragraphs|matching)", text)
    return int(m.group(1)) if m else -1


# ---------------------------------------------------------------- protocol
r = rpc("initialize", {"protocolVersion": "1999-01-01", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}})
check("initialize falls back to a supported protocol", r["result"]["protocolVersion"] == "2025-06-18", json.dumps(r))
r = rpc("initialize", {"protocolVersion": "2024-11-05"})
check("initialize echoes a supported older protocol", r["result"]["protocolVersion"] == "2024-11-05", json.dumps(r))
raw(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}))  # no reply expected
r = rpc("tools/list")
names = [t["name"] for t in r["result"]["tools"]]
check("tools/list returns 9 tools", len(names) == 9, str(names))
check("every tool has an object inputSchema", all(t["inputSchema"]["type"] == "object" for t in r["result"]["tools"]))
check("ping", rpc("ping").get("result") == {})
check("unknown method -> -32601", rpc("foo/bar").get("error", {}).get("code") == -32601)
check("resources/list answered", rpc("resources/list").get("result") == {"resources": []})
r = rpc("tools/call", {"name": "nope", "arguments": {}})
check("unknown tool -> JSON-RPC error", "error" in r, json.dumps(r))
raw("{this is not json")
r = json.loads(proc.stdout.readline())
check("malformed JSON -> parse error, server keeps running", r.get("error", {}).get("code") == -32700)
raw(json.dumps([{"jsonrpc": "2.0", "id": 900, "method": "ping"}, {"jsonrpc": "2.0", "id": 901, "method": "ping"}]))
a, b = json.loads(proc.stdout.readline()), json.loads(proc.stdout.readline())
check("batch request answered", {a["id"], b["id"]} == {900, 901})
r = rpc("tools/call", {"name": "egw_about", "arguments": "oops"})
check("non-object arguments tolerated", "result" in r, json.dumps(r))

# ---------------------------------------------------------------- egw_about
t, err, _ = call("egw_about", {})
check("about reports schema 3 and all three libraries", "schema 3" in t and "library=APL" in t and "library=HIST" in t, t)

# ---------------------------------------------------------------- egw_get
t, err, _ = call("egw_get", {"refs": "DA 123.2"})
check("get DA 123.2", t.startswith("{DA 123.2}") and "Jesus rested upon the wisdom" in t, t)
for variant in ["da 123.2", "{DA 123.2}", "DA 123:2", " DA  123.2 "]:
    t2, err, _ = call("egw_get", {"refs": variant})
    check("get variant %r" % variant, "Jesus rested upon the wisdom" in t2, t2)
t, err, _ = call("egw_get", {"refs": "DA 123.2-4"})
check("get range DA 123.2-4 -> 3 paragraphs", count_paras(t) == 3, t)
t, err, _ = call("egw_get", {"refs": "DA 123.2\u20134"})
check("get range with en dash", count_paras(t) == 3, t)
t, err, _ = call("egw_get", {"refs": "DA 123"})
check("get whole page DA 123", count_paras(t) >= 2 and "{DA 123.1}" in t, t)
t, err, _ = call("egw_get", {"refs": "DA 123-124"})
check("get page range DA 123-124", "{DA 124.1}" in t and "{DA 123.1}" in t, t)
t, err, _ = call("egw_get", {"refs": "DA 123.3-124.1"})
check("get cross-page range DA 123.3-124.1", t.startswith("{DA 123.3}") and "{DA 124.1}" in t and "{DA 124.2}" not in t, t)
t, err, _ = call("egw_get", {"refs": "GC88 a.1"})
check("get letter-page ref GC88 a.1", t.startswith("{GC88 a.1}"), t)
t, err, _ = call("egw_get", {"refs": "RH, November 21, 1907 par. 1"})
check("get periodical full form", "The world's greatest need" in t and count_paras(t) == 1, t)
t, err, _ = call("egw_get", {"refs": "RH Nov 21 1907"})
check("get whole article RH Nov 21 1907", count_paras(t) >= 10, t)
t, err, _ = call("egw_get", {"refs": "RH, Nov. 21, 1907, par 2-3"})
check("get periodical abbreviated range", count_paras(t) == 2, t)
t, err, _ = call("egw_get", {"refs": "RH 1907-11-21 par 2"})
check("get periodical ISO date", count_paras(t) == 1 and "par. 2}" in t, t)
t, err, _ = call("egw_get", {"refs": "AU Gleaner, February 1, 1905 par. 1"})
check("get periodical with multi-word code", "{AU Gleaner, February 1, 1905 par. 1}" in t, t)
t, err, _ = call("egw_get", {"refs": "DA 123.2; SC 70.1"})
check("get two refs separated by ;", "{DA 123.2}" in t and "{SC 70.1}" in t, t)
t, err, _ = call("egw_get", {"refs": ["DA 123.2", "SC 70.1"]})
check("get refs given as a list", "{DA 123.2}" in t and "{SC 70.1}" in t, t)
t, err, _ = call("egw_get", {"refs": "6T 414.3"})
check("get duplicated source ref shows both paragraphs", count_paras(t) == 2, t)
t, err, _ = call("egw_get", {"refs": "XYZ 1.1"})
check("get unknown code -> not found message", "not found" in t, t)
t, err, _ = call("egw_get", {"refs": "hello"})
check("get unreadable ref -> helpful error", "Could not read reference" in t, t)
t, err, _ = call("egw_get", {"refs": ""})
check("get empty -> error", err and "at least one reference" in t, t)
t, err, _ = call("egw_get", {"refs": "8T 120.3"})
check("get poem paragraph includes both stanzas", "Let the heavens be glad" in t and "Before Jehovah" in t, t)

# ---------------------------------------------------------------- egw_search
t, err, _ = call("egw_search", {"query": "righteousness by faith", "mode": "phrase", "limit": 3})
check("search phrase", total(t) >= 30 and "«" in t, t)
t, err, _ = call("egw_search", {"query": "self-denial", "limit": 2})
check("search hyphenated word as phrase", total(t) > 100 and '"self denial"' in t, t)
t, err, _ = call("egw_search", {"query": "God's love", "limit": 2})
check("search with apostrophe", total(t) > 100, t)
t, err, _ = call("egw_search", {"query": 'judgment "investigative judgment"', "limit": 2})
check("search with quoted phrase inside all-words", total(t) > 0 and '"investigative judgment"' in t, t)
t, err, _ = call("egw_search", {"query": "sanctif*", "limit": 1})
check("search prefix", total(t) > 1000, t)
t, err, _ = call("egw_search", {"query": "sanctuary cleansing", "mode": "near", "distance": 5, "limit": 1})
check("search near", total(t) > 5, t)
t, err, _ = call("egw_search", {"query": "Laodicean Laodicea", "mode": "any", "limit": 1})
check("search any", total(t) > 50, t)
t, err, _ = call("egw_search", {"query": "AND OR ((", "mode": "fts"})
check("search bad FTS syntax -> friendly error", err and "syntax" in t.lower(), t)
t, err, _ = call("egw_search", {"query": "   "})
check("search empty -> error", err and "empty" in t, t)
t, err, _ = call("egw_search", {"query": "!!! ???"})
check("search punctuation only -> error", err, t)
t, err, _ = call("egw_search", {"query": "Sabbath", "works": ["DA", "GC"], "limit": 50})
check("search works filter", total(t) > 0 and all(re.match(r"\{(DA|GC) ", x) for x in re.findall(r"\{[^}]+\}", t)), t)
t, err, _ = call("egw_search", {"query": "Sabbath", "works": "DA, GC", "limit": 5})
check("search works given as a string", total(t) > 0, t)
t, err, _ = call("egw_search", {"query": "Sabbath", "works": ["NOPE"]})
check("search bad work code -> error", err and "NOPE" in t, t)
t, err, _ = call("egw_search", {"query": "Sabbath", "section": "PERIODICALS", "limit": 5})
check("search section filter", total(t) > 0 and all(", " in x for x in re.findall(r"^\d+\. \{([^}]+)\}", t, re.M)), t)
t, err, _ = call("egw_search", {"query": "shut door", "year_from": 1844, "year_to": 1851, "sort": "chronological", "limit": 5})
yrs = [int(y) for y in re.findall(r"(18\d\d)", t[:2000])]
check("search year filter + chronological", total(t) > 0 and all(1844 <= y <= 1851 for y in yrs[:5]), t)
t1, _, _ = call("egw_search", {"query": "Dear Brethren", "mode": "phrase", "limit": 1})
t2, _, _ = call("egw_search", {"query": "Dear Brethren", "mode": "phrase", "limit": 1, "include_editorial": True})
check("include_editorial widens results", total(t2) >= total(t1), t1 + " / " + t2)
t, err, _ = call("egw_search", {"query": "Sabbath", "offset": 10000000})
check("search offset past end", not err and "showing 0-" in t, t)
t, err, _ = call("egw_search", {"query": "Sabbath", "limit": 0})
check("search limit 0 clamps to 1", "showing 1-1" in t, t)
t, err, _ = call("egw_search", {"query": "Sabbath", "limit": "3"})
check("search limit as string", "showing 1-3" in t, t)
t, err, _ = call("egw_search", {"query": "Sabbath", "limit": "lots"})
check("search non-numeric limit -> error", err, t)
t, err, _ = call("egw_search", {"query": "consecrate yourself to God in the morning", "mode": "phrase", "full_text": "true"})
check("search full_text as string 'true'", "Surrender all your plans to Him" in t, t)
t, err, _ = call("egw_search", {"query": "xyzzyplugh"})
check("search no hits message", "No paragraphs match" in t, t)

# ---------------------------------------------------------------- egw_count
t, err, _ = call("egw_count", {"query": "health reform", "mode": "phrase", "by_decade": True, "limit": 3})
check("count by work and decade", total(t) > 1000 and "By decade" in t and "1860s" in t, t)
t, err, _ = call("egw_count", {"query": "xyzzyplugh"})
check("count no hits", "No paragraphs match" in t, t)
t, err, _ = call("egw_count", {"query": "Sabbath", "works": ["DA"]})
check("count with works filter", "DA - " in t and "GC - " not in t, t)

# ---------------------------------------------------------------- egw_context
t, err, _ = call("egw_context", {"ref": "SC 70.1", "before": 1, "after": 1})
check("context 1 before / 1 after", count_paras(t) == 3 and "▶ {SC 70.1}" in t, t)
t, err, _ = call("egw_context", {"ref": "6T 414.3", "before": 0, "after": 0})
check("context on duplicated ref notes it", "occurs 2 times" in t, t)
t, err, _ = call("egw_context", {"ref": "XYZ 1.1"})
check("context unknown ref", "not found" in t, t)
t, err, _ = call("egw_context", {})
check("context missing ref -> error", err, t)

# ---------------------------------------------------------------- egw_read
t, err, _ = call("egw_read", {"work": "SC", "heading": "Growing Up", "count": 3})
check("read from heading", "## Chap. 8 - Growing Up Into Christ" in t and "{SC 67.1}" in t, t)
t, err, _ = call("egw_read", {"work": "RH", "heading": "A Call to Consecration", "count": 3})
check("read periodical article", "The world's greatest need" in t, t)
t, err, _ = call("egw_read", {"work": "DA", "from_ref": "DA 123.2", "count": 2})
check("read from reference", t.split("\n\n")[2].startswith("{DA 123.2}") and "continue:" in t, t)
t, err, _ = call("egw_read", {"work": "SC", "start": 999999})
check("read past end", "Nothing to read" in t, t)
t, err, _ = call("egw_read", {"work": "SC", "start": 1, "count": 1000})
check("read count clamps to 80", t.count("\n\n{SC ") + t.count("\n\n[no reference]") <= 80, t[:200])
t, err, _ = call("egw_read", {"work": "NOPE"})
check("read bad work -> error", err, t)

# ---------------------------------------------------------------- egw_outline / list
t, err, _ = call("egw_outline", {"work": "SC"})
check("outline SC lists chapters with refs", "Chap. 8 - Growing Up Into Christ" in t and "{SC 67.1}" in t, t)
t, err, ms = call("egw_outline", {"work": "RH"})
check("outline RH is paged (not thousands of lines)", "more: offset=" in t and t.count("\n") < 200, t[:300])
t, err, _ = call("egw_outline", {"work": "RH", "year": 1907, "contains": "Consecration"})
check("outline RH filtered by year and text", "November 21, 1907 A Call to Consecration" in t, t)
t, err, _ = call("egw_list_works", {"section": "PERIODICALS", "library": "EGW"})
check("list works by section", t.startswith("64 works") and "RH - " in t, t[:200])
t, err, _ = call("egw_list_works", {"query": "Testimonies"})
check("list works by title text", "1T - " in t and "9T - " in t, t[:200])
t, err, _ = call("egw_list_works", {"query": "zzzz"})
check("list works no match", "No works" in t, t)

# ---------------------------------------------------------------- egw_scripture
for ref, label in [("John 3:16", "John 3:16"), ("Jn 3:16", "John 3:16"), ("1 John 4:8", "1 John 4:8"),
                   ("I John 4:8", "1 John 4:8"), ("1John 4:8", "1 John 4:8"), ("Ps 23", "Psalms 23"),
                   ("Song of Solomon 2:4", "Song of Solomon 2:4"), ("Rev 14:6-12", "Revelation 14:6-12"),
                   ("Revelation 14:12-6", "Revelation 14:6-12"), ("Phil 4:13", "Philippians 4:13"),
                   ("Dan. 8:14", "Daniel 8:14"), ("revelation 14:6\u201312", "Revelation 14:6-12")]:
    t, err, _ = call("egw_scripture", {"reference": ref, "limit": 1, "full_text": False})
    check("scripture %r" % ref, (" cite %s " % label) in t and total(t) > 0, t)
t, err, _ = call("egw_scripture", {"reference": "Phi 4:13"})
check("scripture ambiguous book -> error naming options", err and "Philippians" in t and "Philemon" in t, t)
t, err, _ = call("egw_scripture", {"reference": "Xyz 1:1"})
check("scripture unknown book -> error", err, t)
t, err, _ = call("egw_scripture", {"reference": "Daniel 8:14", "works": ["GC"], "limit": 3})
check("scripture works filter", total(t) > 0 and "{GC " in t, t)
t, err, _ = call("egw_scripture", {"reference": "Obadiah 1:99"})
check("scripture with no citations", "No paragraphs cite" in t, t)

# ---------------------------------------------------------------- pioneers and historical works
t, err, _ = call("egw_get", {"refs": "1865 JNA, CRBJ 5.1"})
check("get pioneer ref as printed, with author", t.startswith("{1865 JNA, CRBJ 5.1}") and "Andrews, John Nevins" in t, t)
t, err, _ = call("egw_get", {"refs": "{1865 JNA, CRBJ 6.5}"})
check("pioneer paragraph joined across a page break", "483 prophetic days from the decree of Cyrus" in t, t)
t, err, _ = call("egw_get", {"refs": "CRBJ 7.1-2"})
check("pioneer ref in short book form with range", count_paras(t) == 2, t)
t, err, _ = call("egw_get", {"refs": "HRSC \u00b6808"})
check("historical work by paragraph number", t.startswith("{HRSC \u00b6808}") and "D'Aubigne" in t and "Book 3" in t, t)
t2, err, _ = call("egw_get", {"refs": "HRSC 808"})
check("historical work without the pilcrow", t2 == t, t2)
t, err, _ = call("egw_search", {"query": "Thurman's Chronology", "mode": "phrase"})
check("default search covers only Ellen White", "No paragraphs match" in t, t)
t, err, _ = call("egw_search", {"query": "Thurman's Chronology", "mode": "phrase", "library": "APL"})
check("library APL finds the pioneers", total(t) > 0 and "Andrews, John Nevins" in t, t)
t, err, _ = call("egw_search", {"query": "Thurman's Chronology", "mode": "phrase", "library": "all"})
check("library all", total(t) > 0, t)
t, err, _ = call("egw_search", {"query": "rapidity of lightning", "mode": "phrase", "library": "historical"})
check("library alias 'historical'", total(t) > 0 and "{HRSC" in t, t)
t, err, _ = call("egw_search", {"query": "sanctuary", "works": ["ARSH"], "limit": 2})
check("works filter alone selects the works' own library", total(t) > 1000 and "ARSH" in t, t)
t, err, _ = call("egw_search", {"query": "sanctuary", "library": "Babylon"})
check("unknown library -> error", err and "Unknown library" in t, t)
t, err, _ = call("egw_count", {"query": "investigative judgment", "mode": "phrase", "library": "EGW,APL"})
check("count across two libraries labels them", "EGW:" in t and "APL:" in t, t)
t, err, _ = call("egw_scripture", {"reference": "Daniel 8:14", "library": "APL", "limit": 3, "full_text": False})
check("scripture citations by the pioneers", total(t) > 100 and t.count("\n") >= 3 and "{" in t, t)
t, err, _ = call("egw_list_works", {"query": "Loughborough"})
check("list works by author name", "Loughborough" in t and "Words of the Adventist Pioneers" in t, t[:400])
t, err, _ = call("egw_list_works", {"library": "HIST"})
check("list historical works", t.startswith("5 works") and "HRSC - " in t, t)
t, err, _ = call("egw_outline", {"work": "CRBJ"})
check("outline of a pioneer book", "Chapter 1" in t and "CRBJ" in t, t)
t, err, _ = call("egw_read", {"work": "HRSC", "heading": "Book 3", "count": 2})
check("read a historical work from a heading", "{HRSC \u00b6" in t and "Book 3" in t, t)
t, err, _ = call("egw_context", {"ref": "1865 JNA, CRBJ 7.1", "before": 1, "after": 1})
check("context for a pioneer paragraph", count_paras(t) == 3, t)

proc.stdin.close()
proc.wait(timeout=10)
err_out = proc.stderr.read().decode(errors="replace").strip()
print("\n%d checks failed" % len(fails))
for f in fails:
    print("  FAIL:", f)
print("slow calls (>1.5s):", slow or "none")
print("server stderr:", err_out[:800] or "(empty)")
sys.exit(1 if fails else 0)
