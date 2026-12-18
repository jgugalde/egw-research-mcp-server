"""Build the search index (egw.sqlite) from a Folio Views plain-text export of
the Ellen G. White Complete Published Writings.

Usage:
    python build_index.py                      # data/egw-comp.txt -> egw.sqlite
                                               # (or egw.sqlite.new if egw.sqlite exists)
    python build_index.py SOURCE.txt OUT.sqlite

The export is made in EGW Research 2008 (Folio Views): File > Export,
"Generic Text (*.TXT)", Export range "Entire Infobase". See docs/HOW-IT-WORKS.md
for how the text is parsed into works, headings and referenced paragraphs.
"""
import os
import re
import sqlite3
import sys
import time

SECTIONS = {"BOOKS", "PERIODICALS", "PAMPHLETS", "MANUSCRIPT RELEASES",
            "MISCELLANEOUS COLLECTIONS"}

WORK_RE = re.compile(r"^([A-Za-z0-9]{1,12}) - (.{2,200}?)\s*$")
YEAR_RE = re.compile(r"\((\d{4})(?:[,\-\u2013 ]+\d{4})*\)")
# A paragraph reference at the end of a line, e.g. {DA 123.2} or
# {RH, November 21, 1907 par. 18}
REF_END_RE = re.compile(r"\{([^{}]{1,90})\}\s*$")
REF_ONLY_RE = re.compile(r"^\s*\{([^{}]{1,90})\}\s*$")
# Page-number / page-break lines: lots of indent then a short token such as
# "vi", "12", "-", "- 2 -", "-ii-"
_ROMAN = r"(?=[mdclxvi])m{0,3}(?:c[md]|d?c{0,3})(?:x[cl]|l?x{0,3})(?:i[xv]|v?i{0,3})"
PAGE_RE = re.compile(r"^-?\s*(?:\(?\d{1,4}[a-z]?\)?|" + _ROMAN + r"|" + _ROMAN.upper() + r")?\s*-?$")
REF_ANY = re.compile(r"\{([^{}]{1,90})\}")
PAGE_PREFIX_RE = re.compile(r"^\s*\(\d{1,4}[a-z]?\)\s*$")
BYLINE_RE = re.compile(r"^(?:By\s+)?(?:Mrs\.?\s*)?E(?:llen)?\.?\s*G\.?\s*White\.?$", re.I)
DATE_HEAD_RE = re.compile(r"^(?:January|February|March|April|May|June|July|August|September|"
                          r"October|November|December)\s+\d{1,2},\s+\d{4}\b")
SKIP_RE = re.compile(r"^(?:(?:By\s+)?(?:Mrs\.?\s*)?E(?:llen)?\.?\s*G\.?\s*White\.?"
                     r"|[*\s.\-_=~]+|\((?:To be )?(?:Concluded|Continued)\.?\)\.?"
                     r"|.*\.{5,}\s*[0-9ivxlcIVXLC]+|(?:Table of )?Contents)$", re.I)       # incl. table-of-contents lines
BOOK_REF_RE = re.compile(r"^(.+?) ([0-9A-Za-z]{1,6})\.(\d+)$")
PER_REF_RE = re.compile(r"^(.+?), (?:([A-Z][a-z]+ \d{1,2}),? )?(\d{4}),? par\. (\d+)$")

MONTHS = {m: i for i, m in enumerate(
    "January February March April May June July August September October "
    "November December".split(), 1)}

# ---------------------------------------------------------------- Bible refs
BOOKS = [
    ("Genesis", ["Genesis", "Gen"]), ("Exodus", ["Exodus", "Ex", "Exod"]),
    ("Leviticus", ["Leviticus", "Lev"]), ("Numbers", ["Numbers", "Num"]),
    ("Deuteronomy", ["Deuteronomy", "Deut"]), ("Joshua", ["Joshua", "Josh"]),
    ("Judges", ["Judges", "Judg"]), ("Ruth", ["Ruth"]),
    ("1 Samuel", ["1 Samuel", "1 Sam"]), ("2 Samuel", ["2 Samuel", "2 Sam"]),
    ("1 Kings", ["1 Kings", "1 Ki"]), ("2 Kings", ["2 Kings", "2 Ki"]),
    ("1 Chronicles", ["1 Chronicles", "1 Chron", "1 Chr"]),
    ("2 Chronicles", ["2 Chronicles", "2 Chron", "2 Chr"]),
    ("Ezra", ["Ezra"]), ("Nehemiah", ["Nehemiah", "Neh"]),
    ("Esther", ["Esther", "Esth"]), ("Job", ["Job"]),
    ("Psalms", ["Psalms", "Psalm", "Ps", "Psa"]),
    ("Proverbs", ["Proverbs", "Prov"]),
    ("Ecclesiastes", ["Ecclesiastes", "Eccl", "Eccles"]),
    ("Song of Solomon", ["Song of Solomon", "Song of Songs", "Cant", "Canticles"]),
    ("Isaiah", ["Isaiah", "Isa"]), ("Jeremiah", ["Jeremiah", "Jer"]),
    ("Lamentations", ["Lamentations", "Lam"]),
    ("Ezekiel", ["Ezekiel", "Eze", "Ezek"]), ("Daniel", ["Daniel", "Dan"]),
    ("Hosea", ["Hosea", "Hos"]), ("Joel", ["Joel"]), ("Amos", ["Amos"]),
    ("Obadiah", ["Obadiah", "Obad"]), ("Jonah", ["Jonah"]),
    ("Micah", ["Micah", "Mic"]), ("Nahum", ["Nahum", "Nah"]),
    ("Habakkuk", ["Habakkuk", "Hab"]), ("Zephaniah", ["Zephaniah", "Zeph"]),
    ("Haggai", ["Haggai", "Hag"]), ("Zechariah", ["Zechariah", "Zech"]),
    ("Malachi", ["Malachi", "Mal"]),
    ("Matthew", ["Matthew", "Matt", "Mat"]), ("Mark", ["Mark"]),
    ("Luke", ["Luke"]), ("John", ["John"]), ("Acts", ["Acts"]),
    ("Romans", ["Romans", "Rom"]),
    ("1 Corinthians", ["1 Corinthians", "1 Cor"]),
    ("2 Corinthians", ["2 Corinthians", "2 Cor"]),
    ("Galatians", ["Galatians", "Gal"]), ("Ephesians", ["Ephesians", "Eph"]),
    ("Philippians", ["Philippians", "Phil"]),
    ("Colossians", ["Colossians", "Col"]),
    ("1 Thessalonians", ["1 Thessalonians", "1 Thess", "1 Thes"]),
    ("2 Thessalonians", ["2 Thessalonians", "2 Thess", "2 Thes"]),
    ("1 Timothy", ["1 Timothy", "1 Tim"]), ("2 Timothy", ["2 Timothy", "2 Tim"]),
    ("Titus", ["Titus"]), ("Philemon", ["Philemon", "Philem"]),
    ("Hebrews", ["Hebrews", "Heb"]), ("James", ["James", "Jas"]),
    ("1 Peter", ["1 Peter", "1 Pet"]), ("2 Peter", ["2 Peter", "2 Pet"]),
    ("1 John", ["1 John"]), ("2 John", ["2 John"]), ("3 John", ["3 John"]),
    ("Jude", ["Jude"]), ("Revelation", ["Revelation", "Rev"]),
]
ALIAS = {}
for canon, names in BOOKS:
    for n in names:
        ALIAS[n.lower()] = canon
        for roman, num in (("I ", "1 "), ("II ", "2 "), ("III ", "3 ")):
            if n.startswith(num):
                ALIAS[(roman + n[2:]).lower()] = canon
SCRIP_RE = re.compile(
    r"(?<![A-Za-z])((?:[123]|I{1,3})\s*)?([A-Z][a-z]+(?: of (?:Solomon|Songs))?)\.?\s+"
    r"(\d{1,3}):(\d{1,3})(?:\s*[-\u2013]\s*(\d{1,3}))?")
CONT_RE = re.compile(r"^\s*[;,]\s*(\d{1,3}):(\d{1,3})(?:\s*[-\u2013]\s*(\d{1,3}))?")
VLIST_RE = re.compile(r"^\s*,\s*(\d{1,3})(?![\d:])")
HAS_CV = re.compile(r"\d:\d")


def scripture_refs(text):
    out = []
    if not HAS_CV.search(text):
        return out
    for m in SCRIP_RE.finditer(text):
        num = m.group(1)
        if num:
            num = num.strip()
            num = {"I": "1", "II": "2", "III": "3"}.get(num, num) + " "
        canon = ALIAS.get(((num or "") + m.group(2)).lower())
        if not canon:
            continue
        ch, v1 = int(m.group(3)), int(m.group(4))
        v2 = int(m.group(5)) if m.group(5) else v1
        rest = text[m.end():m.end() + 200]
        vl = VLIST_RE.match(rest)
        while vl:  # "Isaiah 58:13, 14" -> verses 13-14
            v2 = max(v2, int(vl.group(1)))
            rest = rest[vl.end():]
            vl = VLIST_RE.match(rest)
        out.append((canon, ch, v1, max(v1, v2)))
        while True:
            c = CONT_RE.match(rest)
            if not c:
                break
            x, y = int(c.group(2)), int(c.group(3) or c.group(2))
            out.append((canon, int(c.group(1)), x, max(x, y)))
            rest = rest[c.end():]
    return out


def parse_ref(ref):
    """Return (code, page, para, date_iso, page_label)."""
    m = PER_REF_RE.match(ref)
    if m:
        code, md, year, par = m.groups()
        iso = year
        if md:
            mon, day = md.split()
            if mon in MONTHS:
                iso = "%s-%02d-%02d" % (year, MONTHS[mon], int(day))
        return code.strip(), None, int(par), iso, None
    m = BOOK_REF_RE.match(ref)
    if m:
        code, page, par = m.groups()
        p = int(page) if page.isdigit() else None
        return code.strip(), p, int(par), None, page
    return ref.split(" ")[0].rstrip(","), None, None, None, None


def clean(s):
    return re.sub(r"[ \t]+", " ", s).strip()


def is_ref(r):
    r = r.strip()
    return bool(BOOK_REF_RE.match(r) or PER_REF_RE.match(r))


def build(src, dst):
    t0 = time.time()
    if os.path.exists(dst):
        os.remove(dst)
    db = sqlite3.connect(dst)
    db.executescript("""
    PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;
    CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
    CREATE TABLE works(id INTEGER PRIMARY KEY, code TEXT, title TEXT,
        year INTEGER, section TEXT, subgroup TEXT, n_paras INTEGER DEFAULT 0);
    CREATE TABLE paras(id INTEGER PRIMARY KEY, work_id INTEGER, seq INTEGER,
        ref TEXT, ref_code TEXT, page INTEGER, page_label TEXT, para INTEGER,
        pdate TEXT, heading TEXT, subheading TEXT, egw INTEGER, text TEXT);
    CREATE TABLE scripture(para_id INTEGER, book TEXT, chapter INTEGER,
        v1 INTEGER, v2 INTEGER);
    """)
    st = dict(section=None, work_id=None, seq=0, heading=None, sub=None,
              buf=[], cand=False, para_since=False, pid=0, orphans=0, pending=[], subs=[], sub_before=None)
    rows, srows, work_rows = [], [], []

    def emit(text, ref):
        st["pid"] += 1
        st["seq"] += 1
        code = page = para = pdate = plabel = None
        if ref:
            code, page, para, pdate, plabel = parse_ref(ref)
        letters = [c for c in text if c.isalpha()]
        upper = letters and sum(c.isupper() for c in letters) / len(letters) > 0.85
        note = text.startswith("[") and text.endswith("]")
        egw = 1 if ref and not upper and not note else 0
        rows.append((st["pid"], st["work_id"], st["seq"], ref, code, page, plabel,
                     para, pdate, st["heading"], st["sub"], egw, text))
        st["subs"] = []
        for b in scripture_refs(text):
            srows.append((st["pid"],) + b)
        st["para_since"] = True

    def emit_pending():
        for p, _kind in st["pending"]:
            emit(p, None)
        st["pending"] = []

    def take_pending():
        texts = [p for p, _kind in st["pending"]]
        st["pending"] = []
        return texts

    def set_heading(text):
        emit_pending()
        h = st["heading"]
        if not st["para_since"] and h and len(h) <= 60 and len(text) <= 100:
            st["heading"] = h + " \u2014 " + text      # e.g. "Letter 12, 1890 — Dear Brother:"
        else:
            st["heading"] = text
        st["sub"] = None
        st["subs"] = []
        st["para_since"] = False

    def flush(ref=None):
        buf, cand = st["buf"], st["cand"]
        st["buf"], st["cand"] = [], False
        text = clean(" ".join(buf))
        if not text or st["work_id"] is None:
            return
        if ref is None and not cand:
            kind = "verse" if max(map(len, buf)) < 90 else "para"
            st["pending"].append((text, kind))    # its reference may follow a quotation
            return
        if ref is None and cand:
            if len(buf) == 1 and len(text) <= 150:
                set_heading(text)           # a heading, not a paragraph
            else:
                st["pending"].append((text, "cand"))  # may belong to the next block
            return
        if ref is not None and st["pending"] and cand:
            text = " ".join(take_pending() + [text])  # one record split by blank lines
        else:
            emit_pending()
        emit(text, ref)

    def start(text, cand):
        flush()
        st["buf"], st["cand"] = [text], cand

    blank_run, prev_page = 0, False
    with open(src, "r", encoding="cp1252", errors="replace") as fh:
        for raw in fh:
            line = raw.rstrip("\r\n").replace("\t", "    ")
            s = line.strip()
            if not s:
                blank_run += 1
                continue
            lead = len(line) - len(line.lstrip(" "))
            if lead == 0 and s in SECTIONS:
                flush()
                emit_pending()
                st.update(section=s, heading=None, sub=None, para_since=False)
                blank_run, prev_page = 1, False
                continue
            if len(s) <= 14 and PAGE_RE.match(s):
                prev_page = True               # page number / page break
                continue
            if SKIP_RE.match(s):
                if BYLINE_RE.match(s) and not st["buf"]:
                    st["subs"].append(s)       # may be a referenced signature line
                continue                       # bylines, separators, (Concluded.)
            after_blank, blank_run = blank_run, 0
            was_page, prev_page = prev_page, False
            refs = [m for m in REF_ANY.finditer(line) if is_ref(m.group(1))]
            first = line[:refs[0].start()] if refs else line
            if refs and (PAGE_PREFIX_RE.match(first) or PAGE_RE.match(first.strip())):
                first = ""                     # "(224) {CH 223.2}" or "-338- {18MR 337.6}"
            t = first.strip()
            if lead == 0 and not refs and len(s) < 200:
                wm = WORK_RE.match(s)
                if wm and (re.search("[A-Za-z]", wm.group(1)) or YEAR_RE.search(wm.group(2))):
                    flush()
                    emit_pending()
                    code, title = wm.group(1), wm.group(2)
                    ym = YEAR_RE.search(title)
                    st["work_id"] = len(work_rows) + 1
                    work_rows.append([st["work_id"], code, title,
                                      int(ym.group(1)) if ym else None,
                                      st["section"], None, 0])
                    st.update(heading=None, sub=None, seq=0, para_since=False)
                    continue
            buf = st["buf"]
            if t:
                if lead >= 8 and refs and not buf and len(t) < 60 and (st["pending"] or st["subs"]):
                    # e.g. "R. V.  {DA 62.1}" closing a paragraph + indented quotation
                    st["buf"] = [clean(" ".join(take_pending() + st["subs"] + [t]))]
                    st["cand"] = False
                    if st["subs"]:
                        st["sub"] = st["sub_before"]
                    st["subs"] = []
                elif 3 <= lead <= 7 or (lead >= 8 and (refs or len(t) >= 100)):
                    if buf and after_blank == 0 and len(buf[-1]) < 90 and len(t) < 90:
                        buf.append(t)          # poetry / quoted verse lines
                    else:
                        start(t, False)        # new paragraph
                        if st["pending"]:      # held blocks were not part of it
                            hold = st["buf"]
                            st["buf"] = []
                            emit_pending()
                            st["buf"] = hold
                elif lead <= 2 and st["section"] == "PERIODICALS" and not refs \
                        and DATE_HEAD_RE.match(t):
                    flush()                    # periodical article title
                    set_heading(t)
                    continue
                elif lead <= 2:
                    if buf and ((not st["cand"] and (was_page or after_blank == 0)) or
                                                (st["cand"] and ((after_blank == 0 and not was_page) or
                                                 (was_page and len(" ".join(buf)) >= 120) or
                                                 (was_page and after_blank == 0 and
                                                  (t[:1].islower() or len(" ".join(buf)) >= 60))))):
                        buf.append(t)          # continuation
                    else:
                        start(t, True)         # heading or unindented paragraph
                else:                          # short, centred, no reference
                    if buf and after_blank == 0 and not st["cand"]:
                        buf.append(t)
                    else:
                        flush()
                        if not st["subs"]:
                            st["sub_before"] = st["sub"]
                        st["subs"].append(t)
                        st["sub"] = t[:200]    # centred sub-heading (or indented verse)
                    continue
            for k, m in enumerate(refs):
                ref = m.group(1).strip()
                if st["buf"]:
                    flush(ref)
                elif st["pending"] or st["subs"]:
                    # a bare reference closes the held prose/verse; any "sub-headings"
                    # since the last paragraph were really indented verse or a signature
                    text = clean(" ".join(take_pending() + st["subs"]))
                    if st["subs"]:
                        st["sub"] = st["sub_before"]
                    emit(text, ref)
                else:
                    st["orphans"] += 1
                end = refs[k + 1].start() if k + 1 < len(refs) else len(line)
                seg = line[m.end():end].strip()
                if len(seg) >= 12:
                    st["buf"], st["cand"] = [seg], False
            if len(rows) >= 20000:
                db.executemany("INSERT INTO paras VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
                db.executemany("INSERT INTO scripture VALUES (?,?,?,?,?)", srows)
                rows, srows = [], []
    flush()
    emit_pending()
    db.executemany("INSERT INTO paras VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
    db.executemany("INSERT INTO scripture VALUES (?,?,?,?,?)", srows)
    db.executemany("INSERT INTO works VALUES (?,?,?,?,?,?,?)", work_rows)
    db.executescript("""
    UPDATE works SET n_paras=(SELECT count(*) FROM paras p WHERE p.work_id=works.id);
    CREATE INDEX paras_ref ON paras(ref_code, page, para);
    CREATE INDEX paras_refstr ON paras(ref);
    CREATE INDEX paras_date ON paras(ref_code, pdate, para);
    CREATE INDEX paras_work ON paras(work_id, seq);
    CREATE INDEX paras_head ON paras(work_id, heading);
    CREATE INDEX scrip_idx ON scripture(book, chapter, v1, v2);
    CREATE INDEX scrip_para ON scripture(para_id);
    CREATE INDEX works_code ON works(code);
    CREATE VIRTUAL TABLE paras_fts USING fts5(text, content='paras',
        content_rowid='id', tokenize='unicode61 remove_diacritics 2');
    INSERT INTO paras_fts(rowid, text) SELECT id, text FROM paras;
    INSERT INTO paras_fts(paras_fts) VALUES('optimize');
    """)
    db.execute("INSERT INTO meta VALUES('source', ?)", (os.path.basename(src),))
    db.execute("INSERT INTO meta VALUES('built', ?)", (time.strftime("%Y-%m-%d %H:%M"),))
    db.execute("INSERT INTO meta VALUES('schema', '2')")
    db.commit()
    n = db.execute("SELECT count(*) FROM paras").fetchone()[0]
    nr = db.execute("SELECT count(*) FROM paras WHERE ref IS NOT NULL").fetchone()[0]
    ns = db.execute("SELECT count(*) FROM scripture").fetchone()[0]
    db.execute("VACUUM")
    db.close()
    print("works=%d paragraphs=%d with_ref=%d scripture_citations=%d orphan_refs=%d  %.0fs"
          % (len(work_rows), n, nr, ns, st["orphans"], time.time() - t0))


def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    if len(argv) == 3:
        src, dst = argv[1], argv[2]
    elif len(argv) == 1:
        src = os.path.join(here, "data", "egw-comp.txt")
        dst = os.path.join(here, "egw.sqlite")
        if os.path.exists(dst):
            dst += ".new"   # the running server swaps it in at its next start
    else:
        print(__doc__)
        return 2
    if not os.path.exists(src):
        print("Export not found: %s\nSee data/README.md for how to make it." % src)
        return 1
    print("Building %s from %s ..." % (dst, src))
    build(src, dst)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
