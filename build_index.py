"""Build the search index (egw.sqlite) from Folio Views plain-text exports of
EGW Research 2008 (Comprehensive Research Edition):

    data/egw-comp.txt   The Published Ellen G. White Writings     (required)
    data/egw-bio.txt    EGW Biography                             (optional)
    data/egw-ref.txt    Ellen G. White Reference Works            (optional)
    data/egw-doc.txt    White Estate Research Documents           (optional)
    data/egw-stor.txt   Stories about Ellen G. White              (optional)
    data/apl-wap.txt    Words of the Adventist Pioneers           (optional)
    data/apl-hist.txt   Historical Reference Works                (optional)
    data/egw-index.txt  EGW Topical Index                         (optional)
    data/egw-scrip.txt  EGW Scripture Index                       (optional)
    data/egw-bib.txt    EGW Bibliography                          (optional)
    data/nwad.txt       Webster's 1828 Dictionary                 (optional)

Usage:
    python build_index.py                      # every export found in data/ -> egw.sqlite
                                               # (or egw.sqlite.new if egw.sqlite exists)
    python build_index.py EXPORT.txt [EXPORT.txt ...] OUT.sqlite

The export is made in EGW Research 2008 (Folio Views): File > Export,
"Generic Text (*.TXT)", Export range "Entire Infobase". See docs/HOW-IT-WORKS.md
for how the text is parsed into works, headings and referenced paragraphs.
"""
import os
import re
import unicodedata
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
MON3 = {m[:3]: i for m, i in MONTHS.items()}
# Books the CD-ROM splits into one "work" per month, coded January ... December.
MONTH_PARTS = {"YRP"}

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


def parse_egw(src, w, library="EGW", accept=None, skip=(), authors=None, section=None,
              default_author="Ellen G. White"):
    """Ellen G. White Complete Published Writings (egw-comp.txt). With library="BIO" the same
    format is read from the Biography infobase: `accept` maps a "CODE - Title" line to the code
    its references use (or None if it is not a work), and works in `skip` are already indexed."""
    st = dict(section=None, work_id=None, seq=0, heading=None, sub=None,
              buf=[], cand=False, para_since=False, pid=0, orphans=0, pending=[], subs=[], sub_before=None,
              month=None)

    def emit(text, ref):
        if st["work_id"] is None:
            return                              # a work that is skipped
        st["seq"] += 1
        code = page = para = pdate = plabel = None
        if ref:
            code, page, para, pdate, plabel = parse_ref(ref)
        letters = [c for c in text if c.isalpha()]
        upper = letters and sum(c.isupper() for c in letters) / len(letters) > 0.85
        note = text.startswith("[") and text.endswith("]")
        egw = 1 if ref and not upper and not note else 0
        w.add(st["work_id"], st["seq"], ref, code, page, plabel, para, pdate,
              st["heading"], st["sub"], egw, None, text)
        st["subs"] = []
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
        if st["month"] and not st["heading"].startswith(st["month"]):
            st["heading"] = "%s \u2014 %s" % (st["month"], st["heading"])   # "January — A Burning Fire"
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
                code = wm.group(1) if wm else None
                if wm and accept is not None:
                    code = accept(code)
                if code and (re.search("[A-Za-z]", code) or YEAR_RE.search(wm.group(2))):
                    flush()
                    emit_pending()
                    title = wm.group(2)
                    cur = st["work_id"]
                    if code in MONTHS and cur and w.works[cur - 1][1] in MONTH_PARTS:
                        # Ye Shall Receive Power: the CD-ROM lists each month as a work of its own
                        # ("January - The Coming of the Spirit"), though its references are all YRP.
                        st.update(heading=None, sub=None, para_since=False, month=code)
                        set_heading("%s\u2014%s" % (code, title.strip()))
                        continue
                    ym = YEAR_RE.search(title)
                    if code in skip:
                        st["work_id"] = None
                    else:
                        author = (authors or {}).get(code, default_author)
                        title = re.sub(r",\s*By\s+[A-Z][^,()]+?\s*(?=\(|$)", " ", title).strip()
                        st["work_id"] = w.new_work(code, title, int(ym.group(1)) if ym else None,
                                                   st["section"] or section, library, author)
                    st.update(heading=None, sub=None, seq=0, para_since=False, month=None)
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
    flush()
    emit_pending()
    return {"orphan_refs": st["orphans"]}


class Writer:
    """Collects works and paragraphs from every library into one SQLite index."""

    def __init__(self, dst):
        if os.path.exists(dst):
            os.remove(dst)
        self.db = sqlite3.connect(dst)
        self.db.executescript("""
        PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF;
        CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
        CREATE TABLE works(id INTEGER PRIMARY KEY, code TEXT, title TEXT, year INTEGER,
            section TEXT, subgroup TEXT, library TEXT, author TEXT, n_paras INTEGER DEFAULT 0);
        CREATE TABLE paras(id INTEGER PRIMARY KEY, work_id INTEGER, seq INTEGER,
            ref TEXT, ref_code TEXT, page INTEGER, page_label TEXT, para INTEGER, pdate TEXT,
            heading TEXT, subheading TEXT, main INTEGER, author TEXT, text TEXT);
        CREATE TABLE scripture(para_id INTEGER, book TEXT, chapter INTEGER, v1 INTEGER, v2 INTEGER);
        CREATE TABLE topics(id INTEGER PRIMARY KEY, name TEXT, n_lines INTEGER);
        CREATE TABLE topic_lines(id INTEGER PRIMARY KEY, topic_id INTEGER, seq INTEGER,
            entry TEXT, refs TEXT, supplement INTEGER);
        CREATE TABLE sindex(id INTEGER PRIMARY KEY, book TEXT, chapter INTEGER, v1 INTEGER, v2 INTEGER,
            label TEXT, note TEXT, refs TEXT);
        CREATE TABLE biblio(id INTEGER PRIMARY KEY, section TEXT, title TEXT, details TEXT, code TEXT);
        CREATE TABLE webster(id INTEGER PRIMARY KEY, headword TEXT, pos TEXT, text TEXT);
        """)
        self.works, self.rows, self.srows = [], [], []
        self.pid = 0
        self.codes = set()

    def new_work(self, code, title, year, section, library, author, subgroup=None):
        wid = len(self.works) + 1
        self.works.append([wid, code, title, year, section, subgroup, library, author, 0])
        self.codes.add(code)
        return wid

    def set_work(self, wid, **kw):
        cols = {"code": 1, "title": 2, "year": 3, "section": 4, "subgroup": 5, "library": 6, "author": 7}
        for k, v in kw.items():
            self.works[wid - 1][cols[k]] = v

    def add(self, work_id, seq, ref, code, page, plabel, para, pdate, heading, sub, main, author, text):
        self.pid += 1
        self.rows.append((self.pid, work_id, seq, ref, code, page, plabel, para, pdate,
                          heading, sub, main, author, text))
        for b in scripture_refs(text):
            self.srows.append((self.pid,) + b)
        if len(self.rows) >= 20000:
            self._flush_rows()
        return self.pid

    def _flush_rows(self):
        self.db.executemany("INSERT INTO paras VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", self.rows)
        self.db.executemany("INSERT INTO scripture VALUES (?,?,?,?,?)", self.srows)
        self.rows, self.srows = [], []

    def finish(self, meta):
        self._flush_rows()
        db = self.db
        db.executemany("INSERT INTO works VALUES (?,?,?,?,?,?,?,?,?)", self.works)
        db.executescript("""
        CREATE INDEX paras_work ON paras(work_id, seq);
        UPDATE works SET n_paras=(SELECT count(*) FROM paras p WHERE p.work_id=works.id);
        DELETE FROM works WHERE n_paras=0;
        CREATE INDEX paras_ref ON paras(ref_code, page, para);
        CREATE INDEX paras_refstr ON paras(ref);
        CREATE INDEX paras_date ON paras(ref_code, pdate, para);
        CREATE INDEX paras_head ON paras(work_id, heading);
        CREATE INDEX scrip_idx ON scripture(book, chapter, v1, v2);
        CREATE INDEX scrip_para ON scripture(para_id);
        CREATE INDEX works_code ON works(code);
        CREATE INDEX topics_name ON topics(name COLLATE NOCASE);
        CREATE INDEX topic_lines_t ON topic_lines(topic_id, seq);
        CREATE INDEX sindex_bcv ON sindex(book, chapter, v1, v2);
        CREATE INDEX webster_hw ON webster(headword COLLATE NOCASE);
        CREATE VIRTUAL TABLE topic_fts USING fts5(entry, content='topic_lines',
            content_rowid='id', tokenize='unicode61 remove_diacritics 2');
        INSERT INTO topic_fts(rowid, entry) SELECT id, entry FROM topic_lines;
        CREATE VIRTUAL TABLE webster_fts USING fts5(headword, text, content='webster',
            content_rowid='id', tokenize='unicode61 remove_diacritics 2');
        INSERT INTO webster_fts(rowid, headword, text) SELECT id, headword, text FROM webster;
        CREATE VIRTUAL TABLE paras_fts USING fts5(text, content='paras',
            content_rowid='id', tokenize='unicode61 remove_diacritics 2');
        INSERT INTO paras_fts(rowid, text) SELECT id, text FROM paras;
        INSERT INTO paras_fts(paras_fts) VALUES('optimize');
        """)
        for k, v in meta.items():
            db.execute("INSERT INTO meta VALUES(?, ?)", (k, str(v)))
        db.commit()
        stats = db.execute("SELECT w.library, count(DISTINCT w.id), count(p.id), sum(p.ref IS NOT NULL) "
                           "FROM works w LEFT JOIN paras p ON p.work_id=w.id GROUP BY w.library").fetchall()
        ns = db.execute("SELECT count(*) FROM scripture").fetchone()[0]
        for t in ("topics", "topic_lines", "sindex", "biblio", "webster"):
            n = db.execute("SELECT count(*) FROM %s" % t).fetchone()[0]
            if n:
                stats.append(("[%s]" % t, n, 0, 0))
        db.execute("VACUUM")
        db.close()
        return stats, ns


# ---------------------------------------------------------------- Adventist Pioneer Library
# {1865 JNA, CRBJ 5.1}  {July 12, 1894 ATJ, AMS 218.2}  {April 1902 HEOe, ADRE 1.1}
# {May, 1893 ATJ, RTPS 11.4}  {1919, SBBS 1.1}  {ND RFC, TRU 14.2}
APL_REF_RE = re.compile(
    r"^(?:(?P<date>(?:[A-Z][a-z]+\.?,? )?(?:\d{1,2}, )?(?:\d{4}|ND))\s?)?"
    r"(?P<author>[^,{}]*?),\s*(?P<work>[A-Za-z][A-Za-z0-9]*) (?P<page>[0-9A-Za-z]{1,6})\.(?P<para>\d+)$")
APL_META_RE = re.compile(r"^(Name|Name Continued|Book Code|Author|Author Code|Date of Publication|"
                         r"Publisher|Publication Type|Number of Pages):\s*\t(.*)$")
APL_SECTION = {"Book": "BOOKS", "Pamphlet": "PAMPHLETS", "Letter": "LETTERS",
               "Study Guide": "STUDY GUIDES", "Periodical": "PERIODICALS", "Sermon": "SERMONS"}
# collection headings that name a periodical, e.g.
# "The Advent Review and Sabbath Herald, Vol. 54 (1879)", "The American Sentinel 1 (1886)"
APL_TITLE_RE = re.compile(r"^(.{4,90}?)(?:,? Vol(?:ume)?s?\.? ?[\dIVXL]|,? Articles \(| Articles$|"
                          r" \d{1,3} \(\d{4}|\s+\(\d{4}-\d{4}\)$)")
# front-matter lines that are not headings of the text that follows
APL_TOC_RE = re.compile(r"^(?:Table of )?Contents\.?$", re.I)
APL_BOILER_RE = re.compile(r"^(?:(?i:Table of Contents|Contents|Information about this [A-Za-z ]{3,20})|"
                           r"By (?:the late |(?:Eld(?:er)?|Prof|Dr|Mrs?|Rev)\.? )[A-Za-z. ,']{2,60}|"   # By Eld. ...
                           r"By (?=.*\b[A-Z]\.)[A-Z][A-Za-z. ,']{2,60}|"                            # By J. N. Andrews
                           r"By [A-Z][A-Z. ,']{3,60})$")                                           # By URIAH SMITH
# an article's citation line: "The Death of Saul" The Advent Review And Sabbath Herald 54, 25, p. 195.
APL_CITE_RE = re.compile(r"^[\"\u201c].+?[\"\u201d]\s+([A-Z][^\"\u201c\u201d]{3,80}?)\s+\d+\s*,\s*\d+\s*,\s*p\.\s*\d+")
APL_TITLE_WEAK_RE = re.compile(r"^(.{4,90}?)\s+\(\d{4}\)$")      # used only when nothing better


def apl_date(d):
    if not d or d == "ND":
        return None
    m = re.match(r"^([A-Z][a-z]+)\.?,? (?:(\d{1,2}), )?(\d{4})$", d)
    if m and m.group(1)[:3] in MON3:
        mon = MON3[m.group(1)[:3]]
        return "%s-%02d-%02d" % (m.group(3), mon, int(m.group(2))) if m.group(2) else "%s-%02d" % (m.group(3), mon)
    m = re.match(r"^(\d{4})$", d)
    return m.group(1) if m else None


def parse_apl(src, w):
    """Words of the Adventist Pioneers (apl-wap.txt)."""
    meta_by_code, cur_meta = {}, {}
    author_names = {}             # author code -> name, from the metadata blocks
    work_ids = {}                 # work code -> work id
    title_votes = {}              # periodical code -> votes for collection-heading titles
    cite_votes = {}               # periodical code -> votes from article citation lines
    seq = {}
    heading_lines, heading = [], None
    buf, pending = [], []         # pending: unreferenced text waiting for its work
    stats = {"refs": 0, "bad_refs": 0}

    def author_name(code):
        code = (code or "").strip()
        if not code or code == "N/A" or code.isdigit():
            return None if code in ("", "N/A") or code.isdigit() else code
        if code in author_names:
            return author_names[code]
        if code.endswith("e") and code[:-1] in author_names:
            return author_names[code[:-1]] + " (editor)"
        return code

    def work_for(code):
        if code not in work_ids:
            m = meta_by_code.get(code)
            if m:
                y = re.search(r"\d{4}", m.get("Date of Publication", ""))
                title = (m.get("Name", "") + " " + m.get("Name Continued", "")).strip() or code
                work_ids[code] = w.new_work(code, title, int(y.group(0)) if y else None,
                                            APL_SECTION.get(m.get("Publication Type"), "OTHER"),
                                            "APL", m.get("Author") or None)
            else:
                work_ids[code] = w.new_work(code, code, None, "PERIODICALS", "APL", None)
            seq[code] = 0
        return work_ids[code]

    def emit(code, text, ref, parsed):
        nonlocal heading, heading_lines
        wid = work_for(code)
        if heading_lines:
            toc = [i for i, h in enumerate(heading_lines) if APL_TOC_RE.match(h)]
            useful = heading_lines[toc[-1] + 1:] if toc else heading_lines   # drop the title page
            useful = [h for h in useful if not APL_BOILER_RE.match(h)]
            if useful:
                heading = " \u2014 ".join(useful[-3:])[:300]
            for hl in heading_lines:            # remember periodical titles
                if code in meta_by_code:
                    break
                cm = APL_CITE_RE.match(hl)
                if cm:
                    t = cm.group(1).strip(" ,")
                    cite_votes.setdefault(code, {})[t] = cite_votes.get(code, {}).get(t, 0) + 1
                    continue
                tm, weight = APL_TITLE_RE.match(hl), 1000
                if not tm:
                    tm, weight = APL_TITLE_WEAK_RE.match(hl), 1
                if tm:
                    t = tm.group(1).strip(" ,")
                    title_votes.setdefault(code, {})[t] = title_votes.get(code, {}).get(t, 0) + weight
            heading_lines = []
        for p in pending:                        # unreferenced text before this paragraph
            seq[code] += 1
            w.add(wid, seq[code], None, None, None, None, None, None, heading, None, 0, None, p)
        pending.clear()
        seq[code] += 1
        if parsed:
            pg = parsed.group("page")
            w.add(wid, seq[code], ref, code, int(pg) if pg.isdigit() else None,
                  None if pg.isdigit() else pg, int(parsed.group("para")),
                  apl_date(parsed.group("date")), heading, None, 1,
                  parsed.group("author").strip() or None, text)

    def close_block():
        """A blank line ends a block that had no reference: headings or loose text."""
        if not buf:
            return
        text = clean(" ".join(buf))
        if all(len(x) < 200 for x in buf) and len(buf) <= 3:
            heading_lines.extend(clean(x) for x in buf)
        else:
            pending.append(text)
        buf.clear()

    with open(src, "r", encoding="cp1252", errors="replace") as fh:
        for raw in fh:
            line = raw.rstrip("\r\n")
            s = line.strip()
            if not s:
                close_block()
                continue
            mm = APL_META_RE.match(line)
            if mm:
                close_block()
                cur_meta[mm.group(1)] = mm.group(2).strip()
                if mm.group(1) == "Number of Pages":      # last field of the block
                    code = cur_meta.get("Book Code")
                    if code:
                        meta_by_code[code] = dict(cur_meta)
                        if cur_meta.get("Author Code") and cur_meta.get("Author"):
                            author_names.setdefault(cur_meta["Author Code"], cur_meta["Author"])
                        if pending:                         # an introduction to this work
                            wid = work_for(code)
                            for p in pending:
                                seq[code] += 1
                                w.add(wid, seq[code], None, None, None, None, None, None,
                                      cur_meta.get("Name"), None, 0, None, p)
                            pending.clear()
                    heading_lines.clear()
                    cur_meta = {}
                continue
            if "\t" in line:
                if "{" not in line and re.search(r"\t\s*[0-9ivxlcIVXLC]{1,5}\s*$", line):
                    continue                               # table-of-contents lines
                line = line.replace("\t", " ")             # tables and verse inside the text
            if len(s) <= 6 and PAGE_RE.match(s):
                continue                                   # page numbers
            refs = [m for m in REF_ANY.finditer(line) if APL_REF_RE.match(m.group(1).strip())]
            if not refs:
                buf.append(s)
                continue
            pos = 0
            for m in refs:
                seg = line[pos:m.start()].strip()
                if seg:
                    buf.append(seg)
                ref = m.group(1).strip()
                parsed = APL_REF_RE.match(ref)
                stats["refs"] += 1
                text = clean(" ".join(buf))
                buf.clear()
                if text:
                    emit(parsed.group("work"), text, ref, parsed)
                else:
                    stats["bad_refs"] += 1
                pos = m.end()
            rest = line[pos:].strip()
            if len(rest) >= 12:
                buf.append(rest)
    close_block()
    # author codes -> names, now that every metadata block has been read
    w._flush_rows()
    ids = list(work_ids.values())
    if ids:
        marks = ",".join("?" * len(ids))
        codes = [r[0] for r in w.db.execute("SELECT DISTINCT author FROM paras WHERE author IS NOT NULL "
                                            "AND work_id IN (%s)" % marks, ids)]
        for c in codes:
            name = author_name(c)
            if name != c:
                w.db.execute("UPDATE paras SET author=? WHERE author=? AND work_id IN (%s)" % marks,
                             [name, c] + ids)
            elif c.endswith("e") and len(c) > 2:
                w.db.execute("UPDATE paras SET author=? WHERE author=? AND work_id IN (%s)" % marks,
                             [c[:-1] + " (editor)", c] + ids)
    # name periodicals after the collection headings they appeared under
    for code in set(title_votes) | set(cite_votes):
        if code not in work_ids:
            continue
        votes = title_votes.get(code, {})
        title = max(votes.items(), key=lambda kv: kv[1])[0] if votes else None
        if cite_votes.get(code):
            cited = max(cite_votes[code].items(), key=lambda kv: kv[1])[0]
            same = [t for t in votes if t.lower() == cited.lower()]
            title = same[0] if same else cited        # the article lines name the paper reliably
        if title:
            w.set_work(work_ids[code], title=title)
    return stats


# ---------------------------------------------------------------- Historical Reference Works
HIST_AUTHOR_RE = re.compile(r"^[A-Z][^,\t]{1,40}, .{2,40}\(\d{4}-\d{4}\)\s*$")
HIST_LEVEL1_RE = re.compile(r"^(?:Volume|Book|Part|VOLUME|BOOK|PART)\b|\u2014\s*Volume\s+\d")
STOP = {"the", "a", "an", "of", "on", "and", "in"}


def title_code(title, taken):
    words = [x for x in re.findall(r"[A-Za-z]+", title.replace("\u2019s", "").replace("'s", ""))
             if x.lower() not in STOP]
    code = "".join(x[0].upper() for x in words)[:6] or "HIST"
    if len(code) < 3:
        code = "".join(x[:2].upper() for x in words)[:6]
    base, n = code, 2
    while code in taken:
        code = "%s%d" % (base, n)
        n += 1
    return code


def parse_hist(src, w):
    """Historical Reference Works (apl-hist.txt): no references in the source, so each
    paragraph is cited by its work code and paragraph number, e.g. {HRSC \u00b61234}."""
    term = re.compile(r"[.?!;:][\"'\u2019\u201d)\]]*$")
    # 1. lines -> items, dropping page numbers and rejoining text split by them
    items, join_next = [], False
    with open(src, "r", encoding="cp1252", errors="replace") as fh:
        for raw in fh:
            line = raw.rstrip("\r\n")
            s = clean(line)
            if not s or "\t" in line:
                continue
            if len(s) <= 6 and PAGE_RE.match(s):
                join_next = True                       # page number: text may continue
                continue
            if join_next and items and not HIST_AUTHOR_RE.match(s) and \
                    (s[:1].islower() or (not term.search(items[-1]) and len(items[-1]) >= 60)):
                items[-1] = items[-1] + " " + s       # paragraph continued across the page
            else:
                items.append(s)
            join_next = False
    # 2. items -> works, headings and paragraphs
    wid = code = author = None
    n = 0
    level1, subs, after_para, expect_title = None, [], True, False
    for s in items:
        if HIST_AUTHOR_RE.match(s):
            author = re.sub(r"\s*\(\d{4}-\d{4}\)$", "", s)
            expect_title = True
            continue
        if expect_title:
            code = title_code(s, w.codes)
            wid = w.new_work(code, s, None, "HISTORICAL WORKS", "HIST", author)
            n, level1, subs, after_para, expect_title = 0, None, [], True, False
            continue
        if wid is None or s in ("Table of Contents", "Contents"):
            continue
        has_term = term.search(s)
        if (len(s) < 120 and not has_term) or (not has_term and s.count("\u2014") >= 2):
            if HIST_LEVEL1_RE.search(s) or s.startswith("History of"):
                level1, subs = s[:300], []
            else:
                if after_para:
                    subs = []
                subs.append(s)
            after_para = False
            continue
        n += 1
        sub = " \u2014 ".join(subs[-3:])[:300] if subs else None
        w.add(wid, n, "%s \u00b6%d" % (code, n), code, n, None, None, None,
              level1, sub, 1, author, s)
        after_para = True
    return {}


# ---------------------------------------------------------------- Biography
BIO_AUTHORS = {"EGWE": "Delafield, D. A.", "WV": "White, Arthur L."}
BIO_AUTHORS.update({"%dBIO" % i: "White, Arthur L." for i in range(1, 7)})
BIO_YEARS = {"WV": 2000}


def parse_bio(src, w):
    """EGW Biography infobase (egw-bio.txt): same format as the writings. Works that are already
    in Ellen White's writings (1T, CET, LS, LS80, LS88, 2SG) are skipped."""
    codes = {}
    with open(src, "r", encoding="cp1252", errors="replace") as fh:
        for m in REF_ANY.finditer(fh.read()):
            bm = BOOK_REF_RE.match(m.group(1).strip())
            if bm:
                codes.setdefault(bm.group(1).lower(), bm.group(1))
    egw = {wk[1] for wk in w.works if wk[6] == "EGW"}
    skip = {c for c in codes.values() if c in egw}
    first = len(w.works)
    out = parse_egw(src, w, library="BIO", accept=lambda c: codes.get(c.lower()), skip=skip,
                    authors=BIO_AUTHORS, section="BIOGRAPHY")
    for wk in w.works[first:]:
        if wk[3] is None and wk[1] in BIO_YEARS:
            wk[3] = BIO_YEARS[wk[1]]
    out["skipped_duplicates"] = sorted(skip)
    return out


# ---------------------------------------------------------------- Reference Works, Research Documents, Stories
# These have no references. Works are found by the titles in Folio's contents pane (the export
# keeps no levels); paragraphs are cited by work code and number, e.g. {MOL ¶123}, and carry
# the printed page they are on.
REF_TITLES = [
    ("AGOL", "A Gift of Light"), ("APAY", "A Prophet Among You"), ("BHP", "Believe His Prophets", "Rebok, Denton Edward"),
    ("DGRGC", "Divine Guidance in the Remnant of God's Church"), ("EGWHC", "Ellen G. White and Her Critics"),
    ("EGWMR", "Ellen G. White - Messenger to the Remnant"), ("MOL", "Messenger of the Lord"),
    ("AGOP", "The Abiding Gift of Prophecy"), ("EGWW", "The Ellen G. White Writings"),
    ("GVEGW", "The Great Visions of Ellen G. White", "Coon, Roger W."),
    ("SPAM", "The Spirit of Prophecy in the Advent Movement"),
    ("TOJ", "The Testimony of Jesus"), ("VOTS", "The Voice of The Spirit"),
    ("WOEGW", "The World of Ellen G. White", "Land, Gary (editor)"),
    ("WEWM", "What Ellen White has Meant to Me", "Douglass, Herbert E. (editor)"),
    ("WIB", "Why I Believe in Mrs. E. G. White")]
STOR_TITLES = [
    ("AOHT", "Angel Over Her Tent"),
    ("CJS", "Campfire Junior Stories from the days of S.D.A. Pioneers", "White, Arthur L. (compiler)"),
    ("HISM", "His Messenger"), ("ILTA", "I'd Like To Ask Sister White", "White, Ellen G. (selections)"),
    ("OMS", "Over My Shoulder", "Robinson, Ella White"), ("SISW", "Sister White", "Spalding, Arthur Whitefield"),
    ("SMG", "Stories of My Grandmother"), ("TSAL", "There Shines A Light")]
# Research Documents: titles as the contents pane shows them (long ones are cut off on screen,
# so each is matched as the start of a line). Codes are made from the titles.
DOC_TITLES = """101 Questions on the Sanctuary and on Ellen White|1888—Issues, Outcomes, Lessons|The 1907 Interview with John Harvey Kellogg|The 1911 Edition of “The Great Controversy”|Advent Experience|Amalgamation|Another Look At Israel Damman|The Ark of the Covenant, Will It Be Found?|Basic Principles of Understanding Ellen G. White’s Writings|Basic Rules of Interpretation–Internal and External|The Bible, Science, and Age of the Earth|The Biblical Basis for a Modern Prophet|Brief Statements Regarding the Writings of Ellen G. White|Calamities and God’s Love; Sin, Judgment, and the Shortne|Can All Be Prophets?|Charismatic Experiences In Early Seventh-day Adventist His|Charismatic Experiences in the Seventh-day Adventist Chur|Common or Uninspired Writings|Compilations—What They Are and What They Are Not|Conflicts in the Last Days|Counsel Regarding the Question of the 144,000|Counsels from the Spirit of Prophecy on Labor Unions and|A Critique of the Book Prophetess of Health|The Development of Adventist Thinking on Clean and Uncle|Doctrinal Development, Authority, and Ellen White|Dramatic Productions In SDA Institutions|The E. G. White Appeal in 1901 for the Reorganization of the|The E. G. White Counsel on Versions of the Bible|The Elijah Prophecy|Ellen G. White: A Brief Biography|Ellen G. White and Church Race Relations|Ellen G. White Comments on the Use of Tithe Funds|Ellen G. White the Person|Ellen G. White and the Shut Door Question|Ellen G. White Statements Concerning Cancer|Ellen G. White Statements Relating to Geology and Earth Sc|Ellen G. White statements related to the observance of Chri|Ellen G. White and the Tithe|Ellen G. White’s Attitude Toward Her Work|Ellen G. White’s Counsel and Practice on Tithe|Ellen G. White’s Use Of The Term “Race War,” and Related|Ellen G. White’s View of the Role of Women in the SDA Chu|Ellen Gould White Speaks Out Regarding The Work For The|Ellen White’s Integrative Themes|Ellen White’s Predictions|Ellen White and the Role of Women in the Church|Ellen White and Vegetarianism|Exhibits Relating to the Ordination of Women|The Fannie Bolton Story|The First Battle of Manassas, July 32, 1861|The Gathering of Israel|The Genealogy of Ellen G. White|God’s True Church Today|Has the Seventh-day Adventist Church Become Babylon?|Heralds of New Light|Hermeneutics Interpreting a 19th-Century Prophet in the Sp|Highlights of the Beginning of the Tithing System|The History and Use of the Tithe|How The Desire of Ages Was Written|Exhibits Relating to the Writing of The Desire of Ages|How Ellen White’s Books Were Written|The Integrity of the Sanctuary Truth|The Investigative Judgment in the Writings of Ellen G. White|Inspiration/Revelation: What It Is and How It Works|The Integrity of the Testimonies to the Church|Interpreting Ellen G. Whites Earth History Comments|Is The Great Controversy Missing a Chapter?|Issues on Revelation and Inspiration|The Light Still Shines|Mr. Faulkhead and the Secret Sign|Mrs. White’s Indebtedness|Minneapolis—1888: The “Forgotten” Issue|Music—Its Role, Qualities, and Influence|My Special Grandmother|A Nutrition Authority Discusses Mrs. E. G. White|Open and Shut Door|The Position of “The Bible, and the Bible Only” and the Rela|The Predictions of the 1856 Vision|Purpose and Objectives of Seventh-day Adventist Institution|The Ramik Report (Plagiarism/Copyright Issue)|Revelation-Inspiration – Ellen White’s Witness and Experie|Seventh-day Adventism—The Spirit Behind the Church|Seventh-day Adventists and Life Insurance|Seventh-day Adventists and the Reform Dress|Guiding Principles in Dress Reform|Shall We Use Flesh Foods?|Slavery—Will It Be Revived?|Some Hermeneutical Principles Bearing On the Ellen G. Wh|Some Key Thoughts from Ellen White on City Evangelism|Special Testimonies, Series B|The Spirit of Prophecy and the Cause of Reform|Spirit of Prophecy Counsels on Self-Supporting Work|Spirit of Prophecy Counsels Relating To Church-State Rela|The Right To Vote—Shall I Exercise It?|The Salamanca Vision and the 1890 Diary|The “Shut Door” Documents|The Spirit of Prophecy and Military Service|Ellen White’s Last Four Books|Tithing Principles and Guidelines|The Truth About The White Lie|Variation and Frequency of the Ellen G. White Visions|The Visions of Ellen G. White|Visions Or Seizures|W. W. Prescott and the 1911 Edition of The Great Controver|Was Ellen G. White A Plagiarist?|The Wedding Band, Ellen G. White, and the Seventh-day Ad|What Became of A. T. Jones and E. J. Waggoner?|Which Are Revealed, Words or Ideas?|Why Did Ellen G. White Borrow?|Will There Be Another Special Messenger?""".split("|")
TOC_LINE_RE = re.compile(r"\t\s*\d{1,4}\s*$")                       # "3. The Prophet \t 22"
BYLINE2_RE = re.compile(r"^(?:by|By|BY)\s+([A-Z][^\t]{2,80}?)\s*$")
COPYRIGHT_RE = re.compile(r"Copyright\s*(?:\u00a9|\(c\))?\s*(\d{4})", re.I)
NUM_PAGE_RE = re.compile(r"^\s*(\d{1,4})\s*$")


def _norm_title(t):
    t = unicodedata.normalize("NFKD", t)
    for a, b in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'),
                 ("\u2014", "-"), ("\u2013", "-"), ("\u2026", "...")):
        t = t.replace(a, b)
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def _name_from_byline(s):
    """'Robert W. Olson, Ph. D' -> 'Olson, Robert W.'; 'D. A. Delafield and Gerald Wheeler' -> two names."""
    s = re.sub(r",?\s*(?:Ph\.\s?D\.?|M\.?D\.?|Secretary|D\.?Min\.?)\.?$", "", s.strip()).strip(" ,.")
    s = re.split(r"\s+(?:\[|Review and Herald|\(|This account)", s)[0].strip(" ,.")
    if s.isupper():
        s = s.title()
    out = []
    for name in re.split(r"\s+and\s+|\s*&\s*", s):
        name = re.sub(r"^(?:Eld(?:er)?|Elder|Mrs?|Dr|Prof)\.?\s+", "", name.strip())
        parts = name.split()
        if len(parts) >= 2 and parts[-1][:1].isupper() and not parts[-1].endswith("."):
            out.append("%s, %s" % (parts[-1], " ".join(parts[:-1])))
        else:
            out.append(name)
    return "; ".join(out)


def parse_paged(src, w, library, titles, section):
    """titles: list of (code or None, title as shown in the contents pane[, author])."""
    term = re.compile(r"[.?!;:][\"'\u2019\u201d)\]]*$")
    with open(src, "r", encoding="cp1252", errors="replace") as fh:
        lines = [l.rstrip("\r\n") for l in fh]
    norm = [_norm_title(l) for l in lines]
    starts, pos = [], 0
    for entry in titles:
        code, t = entry[0], entry[1]
        nt = _norm_title(t)
        for i in range(pos, len(lines)):
            if norm[i].startswith(nt) and len(norm[i]) <= len(nt) + 80 and (i == 0 or not lines[i - 1].strip()):
                starts.append((i, code, clean(lines[i]), entry[2] if len(entry) > 2 else None))
                pos = i + 1
                break
        else:
            raise ValueError("%s: title not found: %s" % (os.path.basename(src), t))
    missing = 0
    for k, (i0, code, title, author) in enumerate(starts):
        i1 = starts[k + 1][0] if k + 1 < len(starts) else len(lines)
        year = None
        for s in lines[i0 + 1:min(i1, i0 + 14)]:
            bm = BYLINE2_RE.match(s.strip())
            if bm and author is None:
                author = _name_from_byline(bm.group(1))
            cm = COPYRIGHT_RE.search(s)
            if cm and year is None:
                year = int(cm.group(1))
        code = code or title_code(title, w.codes)
        base, n = code, 2
        while code in w.codes:                  # a code another library already uses
            code = "%s%d" % (base, n)
            n += 1
        wid = w.new_work(code, title, year, section, library, author)
        # pass 1: items, page markers and joins across page breaks
        items, join_next, last_num = [], False, None
        toc, toc_seen, toc_pages = None, set(), []
        for j, raw in enumerate(lines[i0 + 1:i1]):
            s = clean(raw.replace("\t", " "))
            if not s:
                continue
            if j < 16 and (BYLINE2_RE.match(s) or COPYRIGHT_RE.search(s) or
                           re.match(r"^(?:Edited|Illustrated|Selected|Compiled|As prepared or selected) by\b", s, re.I)):
                continue                  # title-page lines (author and year are read above)
            if toc:                       # a table of contents without page numbers
                ns = re.sub(r" \d+$", "", re.sub(r"^(?:chapter )?\d+ ", "", _norm_title(s)))
                if len(s) < 130 and not term.search(s) and ns not in toc_seen and \
                        not re.match(r"^(?:Chapter|CHAPTER)\s+\d", s):
                    toc_seen.add(ns)
                    continue
                toc = False               # a long paragraph, a chapter, or an entry repeated as a real heading
            if s in ("Contents", "Table of Contents", "CONTENTS", "TABLE OF CONTENTS"):
                ahead = [l for l in lines[i0 + 2 + j:i0 + 40 + j] if l.strip()][:8]
                toc = not any(TOC_LINE_RE.search(l) for l in ahead)   # tabbed ones are dropped line by line
                toc_seen = set()
                continue
            pm = NUM_PAGE_RE.match(raw)
            if pm:
                n = int(pm.group(1))
                if last_num is None or 0 < n - last_num <= 60:
                    last_num = n
                    items.append(("page", n))
                join_next = True
                continue
            if TOC_LINE_RE.search(raw):
                tm = re.match(r"^\s*(?:[\dIVXA-Z]{1,4}\.\s*)?(.+?)\s*\t\s*(\d{1,4})\s*$", raw)
                if tm:
                    toc_pages.append((_norm_title(tm.group(1)), int(tm.group(2))))
                continue
            if join_next and items and items[-1][0] == "page" and len(items) >= 2 and items[-2][0] == "text" \
                    and (s[:1].islower() or (not term.search(items[-2][1]) and len(items[-2][1]) >= 60)):
                items[-2] = ("text", items[-2][1] + " " + s)    # paragraph continued across the page
            else:
                items.append(("text", s))
            join_next = False
        # pass 2: headings, paragraphs and pages
        def is_heading(s):
            if re.search(r"[,\u2014\-]$", s):
                return False              # a verse line or a sentence cut off, not a heading
            has_term = term.search(s)
            chapter = len(s) < 160 and re.match(r"^(?:Chapter|CHAPTER)\s+[\dIVXLC]+\b", s) and not s.endswith(".")
            return bool(chapter or (len(s) < 120 and not has_term and not s[:1].islower()) or
                        (not has_term and s.count("\u2014") >= 2 and len(s) < 300))

        def is_level1(s):
            return bool(re.match(r"^(?:Chapter|CHAPTER|Part|PART|Section|SECTION|Appendix|APPENDIX)\b", s) or
                        (len(s) <= 80 and re.match(r"^\d{1,2}\.?\s*[\u2014-]?\s*[A-Z\u201c\"]", s)))

        kinds = [("page" if it[0] == "page" else ("head" if is_heading(it[1]) else "para")) for it in items]
        pages = [i for i, k in enumerate(kinds) if k == "page"]
        nxt = {a: (items[b][1] if b is not None else None) for a, b in zip(pages, pages[1:] + [None])}
        first_marker = pages[0] if pages else len(items)
        first_page = items[pages[0]][1] if pages else None
        heads_before = [i for i in range(first_marker) if kinds[i] == "head"]
        opening = heads_before[-1] if heads_before else -1     # the heading of the first numbered page
        cur_page, cur_marker, after_heading = None, None, False
        level1, subs, after_para = None, [], None
        rows = []                       # (text, level1, sub, page if numbers head the page, page if they end it)
        nxt_after = [None] * len(items)  # value of the next page marker after each item
        nv = None
        for idx in range(len(items) - 1, -1, -1):
            nxt_after[idx] = nv
            if kinds[idx] == "page":
                nv = items[idx][1]
        last_marker = items[pages[-1]][1] if pages else None
        for idx, it in enumerate(items):
            kind = kinds[idx]
            if kind == "page":
                cur_page, cur_marker, after_heading = it[1], idx, False
                continue
            s = it[1]
            if kind == "head":
                if is_level1(s) or after_para is None:
                    level1, subs = s[:300], []
                else:
                    if after_para:
                        subs = []
                    subs.append(s)
                after_para = False
                after_heading = True
                continue
            # the printed page this paragraph starts on, if the numbers head each page ...
            if cur_page is None:
                top = first_page - 1 if (first_page and first_page > 1 and idx > opening) else None
            else:
                nn = nxt.get(cur_marker)
                top = (nn - 1) if (nn and nn > cur_page + 1 and after_heading) else cur_page
            # ... and if they end each page
            bottom = nxt_after[idx] if nxt_after[idx] is not None else (last_marker + 1 if last_marker else None)
            sub = " \u2014 ".join(subs[-3:])[:300] if subs else None
            rows.append((s, level1, sub, top, bottom))
            after_para = True
        use = 3                          # numbers at the top of the page, unless the contents page disagrees
        if toc_pages and pages:
            score = [0, 0]
            for col in (3, 4):
                first = {}
                for r in rows:
                    for h in (r[1], r[2]):
                        if h:
                            first.setdefault(_norm_title(h), r[col])
                for t, pg in toc_pages:
                    if any(h.endswith(t) or t in h for h, v in first.items() if v == pg):
                        score[col - 3] += 1
            if score[1] > score[0]:
                use = 4
        per_page = {}
        for n, r in enumerate(rows, 1):
            page = r[use]
            para = None
            if page:
                per_page[page] = per_page.get(page, 0) + 1
                para = per_page[page]
            else:
                missing += 1
            w.add(wid, n, "%s \u00b6%d" % (code, n), code, page, str(page) if page else None, para, None,
                  r[1], r[2], 1, None, r[0])
    return {"works": len(starts), "paragraphs_without_page": missing}


def parse_ref_works(src, w):
    return parse_paged(src, w, "REF", REF_TITLES, "REFERENCE WORKS")


def parse_docs(src, w):
    return parse_paged(src, w, "DOC", [(None, t) for t in DOC_TITLES], "RESEARCH DOCUMENTS")


def parse_stories(src, w):
    return parse_paged(src, w, "STOR", STOR_TITLES, "STORIES")


# ---------------------------------------------------------------- index infobases
class RefSplitter:
    """Splits an index line into its text and its trailing list of Ellen White references, e.g.
    'golden calf made by 1BC 1109; CT 351; PP 317, 320-3' -> ('golden calf made by', '1BC 1109; ...')."""
    EXTRA = {"4aSG", "4bSG", "1SG", "2SG", "3SG", "Con", "RC", "CC", "LHU", "TMK", "TDG", "OHC", "UL", "FLB",
             "HP", "PM", "AG", "TSB", "1MCP", "2MCP", "Mar", "ML", "SD", "Te", "CME", "CTr", "SA", "HFM", "BEcho"}
    WORD = re.compile(r"(?:^|(?<=[\s(]))(\S+) (?=\d)")
    TOKEN = re.compile(r"^(?:(\S*[A-Za-z]\S*) )?\d[\dk\-\u2013,:. ]*?(?:ff?\.?)?$")
    SEE = re.compile(r"\s*\bSee (?:also )?.*$")

    def __init__(self, w):
        self.codes = {wk[1] for wk in w.works if wk[6] in ("EGW", "BIO")} | self.EXTRA

    def is_list(self, s):
        sm = self.SEE.search(s)
        if sm:
            s = s[:sm.start()]
        s = s.strip().rstrip(";.:").strip()
        if not s:
            return False
        first = True
        for tok in re.split(r"\s*;\s*", s):
            # a missing ';' before the next work code: 'TDG 33 UL 199:k'
            parts, start = [], 0
            for m in self.WORD.finditer(tok):
                if m.start() > 0 and m.group(1) in self.codes:
                    parts.append(tok[start:m.start()].strip())
                    start = m.start()
            parts.append(tok[start:].strip())
            for part in parts:
                m = self.TOKEN.match(part)
                if not m or (m.group(1) is None and first) or (m.group(1) is not None and m.group(1) not in self.codes):
                    return False
                first = False
        return True

    def __call__(self, line):
        for m in self.WORD.finditer(line):
            if m.group(1) in self.codes and self.is_list(line[m.start():]):
                return line[:m.start()].strip(" ,"), line[m.start():].strip()
        sm = self.SEE.search(line)
        if sm and sm.start() > 0:
            return line[:sm.start()].strip(" ,"), line[sm.start():].strip()
        return line.strip(), None


def parse_topical(src, w):
    """EGW Topical Index (the 3-volume Comprehensive Index): topic -> entries -> references."""
    split_refs = RefSplitter(w)
    with open(src, "r", encoding="cp1252", errors="replace") as fh:
        lines = [clean(l.rstrip("\r\n")) for l in fh]
    tid, seq, supp, ntop, nlines, noref = 0, 0, 0, 0, 0, 0
    db = w.db
    rows, topics = [], []
    i = 0
    while i < len(lines):
        s = lines[i]
        nx = lines[i + 1] if i + 1 < len(lines) else ""
        if not s or re.match(r"^[A-Z]$", s) or s.endswith(" Menu"):
            i += 1
            continue
        if len(s) < 100 and not re.search(r"\d", s) and nx.startswith(s) and \
                (len(nx) == len(s) or nx[len(s)] in " ,(") :
            tid += 1
            ntop += 1
            topics.append([tid, s, 0])
            seq, supp = 0, 0
            i += 1
            continue
        if tid == 0:
            i += 1
            continue
        if s == "Supplement":
            supp = 1
            i += 1
            continue
        entry, refs = split_refs(s)
        if refs is None:
            noref += 1
        seq += 1
        nlines += 1
        topics[-1][2] += 1
        rows.append((tid, seq, entry, refs, supp))
        i += 1
    db.executemany("INSERT INTO topics VALUES (?,?,?)", topics)
    db.executemany("INSERT INTO topic_lines(topic_id, seq, entry, refs, supplement) VALUES (?,?,?,?,?)", rows)
    return {"topics": ntop, "entries": nlines, "entries_without_refs": noref}


SI_LINE_RE = re.compile(r"^(\d{1,3}):\s?(\d{1,3})?((?:\s*[-\u2013,]\s*\d{1,3}(?![\d:]))*)(?:[\s,]+|$)(.*)$")


def parse_scripture_index(src, w):
    """EGW Scripture Index: book -> chapter -> 'verse(s) note references'."""
    split_refs = RefSplitter(w)
    book, rows, bad = None, [], 0
    with open(src, "r", encoding="cp1252", errors="replace") as fh:
        for raw in fh:
            s = clean(raw.rstrip("\r\n"))
            if not s or s.endswith(" Menu") or re.match(r"^Chapter \d+$", s):
                continue
            canon = ALIAS.get(s.lower())
            if canon:
                book = canon
                continue
            if book is None:
                continue
            m = SI_LINE_RE.match(s)
            if m:
                ch = int(m.group(1))
                nums = [int(x) for x in re.findall(r"\d+", (m.group(2) or "") + m.group(3))]
                v1, v2 = (min(nums), max(nums)) if nums else (0, 999)
                label = (s[:m.start(4)] if m.group(4) else s).strip(" ,")
                note, refs = split_refs(m.group(4))
            else:
                ch, v1, v2, label = 0, 0, 999, ""
                note, refs = split_refs(s)
            if refs is None:
                bad += 1
                refs, note = note, None
            rows.append((book, ch, v1, v2, "%s %s" % (book, label) if label else book, note or None, refs))
    w.db.executemany("INSERT INTO sindex(book, chapter, v1, v2, label, note, refs) VALUES (?,?,?,?,?,?,?)", rows)
    return {"entries": len(rows), "unparsed": bad}


BIB_SECTIONS = {"BOOKS": "BOOKS", "PERIODICALS": "PERIODICALS", "PAMPHLETS": "PAMPHLETS",
                "MISCELLANEOUS COLLECTIONS AND NON-E. G. WHITE MATERIALS": "MISCELLANEOUS COLLECTIONS",
                "BOOK AND PAMPHLET TITLES NOT INCLUDED IN THE BIBLIOGRAPHY": "TITLES NOT INCLUDED"}


def parse_bibliography(src, w):
    section, rows = None, []
    with open(src, "r", encoding="cp1252", errors="replace") as fh:
        for raw in fh:
            s = clean(raw.rstrip("\r\n"))
            if s in BIB_SECTIONS:
                section = BIB_SECTIONS[s]
                continue
            if not s or section is None or s.startswith("["):
                continue
            cm = re.search(r"\[([^\]]{1,40})\]\.?\s*$", s)
            code = cm.group(1).strip() if cm else None
            body = s[:cm.start()].strip() if cm else s
            tm = re.match(r"^(.+?[.?!])\s+(.*)$", body)
            title, details = (tm.group(1), tm.group(2)) if tm else (body, "")
            rows.append((section, title.rstrip("."), details, code))
    w.db.executemany("INSERT INTO biblio(section, title, details, code) VALUES (?,?,?,?)", rows)
    return {"entries": len(rows)}


WEB_HEAD_RE = re.compile(r"^([A-Z][A-Z'+\-]*(?:[ -][A-Z][A-Z'+\-]*)*)(?=[,.\s\[]|$)(.*)$")


def parse_webster(src, w):
    """Noah Webster's 1828 American Dictionary: HEADWORD, pos. definition ... numbered senses."""
    rows, cur = [], None
    with open(src, "r", encoding="cp1252", errors="replace") as fh:
        for raw in fh:
            s = clean(raw.rstrip("\r\n"))
            if not s or s.endswith(" Menu") or s.startswith("Used by permission"):
                continue
            m = WEB_HEAD_RE.match(s)
            if m and (len(m.group(1)) >= 2 or m.group(2).startswith(",")):
                if cur:
                    rows.append(cur)
                rest = m.group(2).lstrip(" ,")
                pm = re.match(r"^((?:n|a|v\.t|v\.i|v|adv|ppr|pp|pret|pron|prep|conj|exclam|interj|part|plu|n\.pl)\.(?:\s*(?:or|and|,)\s*(?:n|a|v\.t|v\.i|adv|ppr|pp)\.)*)\s*(.*)$", rest)
                pos, text = (pm.group(1), pm.group(2)) if pm else (None, rest)
                cur = [m.group(1).replace("+", "").title(), pos, text]
                continue
            if re.match(r"^[A-Z]$", s):
                continue
            if cur:
                cur[2] = (cur[2] + "\n" + s).strip()
    if cur:
        rows.append(cur)
    w.db.executemany("INSERT INTO webster(headword, pos, text) VALUES (?,?,?)", rows)
    return {"entries": len(rows)}


# ---------------------------------------------------------------- build
SOURCES = [("egw-comp.txt", parse_egw, True), ("egw-bio.txt", parse_bio, False),
           ("apl-wap.txt", parse_apl, False), ("apl-hist.txt", parse_hist, False),
           ("egw-ref.txt", parse_ref_works, False), ("egw-doc.txt", parse_docs, False),
           ("egw-stor.txt", parse_stories, False), ("egw-index.txt", parse_topical, False),
           ("egw-scrip.txt", parse_scripture_index, False), ("egw-bib.txt", parse_bibliography, False),
           ("nwad.txt", parse_webster, False)]


def build(dst, files):
    """files: list of (path, parser)"""
    t0 = time.time()
    w = Writer(dst)
    used, extra = [], {}
    for path, parser in files:
        print("  reading %s ..." % os.path.basename(path), flush=True)
        extra[os.path.basename(path)] = parser(path, w)
        used.append(os.path.basename(path))
    stats, ns = w.finish({"source": ", ".join(used), "built": time.strftime("%Y-%m-%d %H:%M"),
                          "schema": "4"})
    for lib, nw, n, nr in stats:
        print("%-5s works=%d paragraphs=%d with_ref=%d" % (lib, nw, n, nr or 0))
    print("scripture_citations=%d  %s  %.0fs" % (ns, extra, time.time() - t0))


def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    data = os.path.join(here, "data")
    if len(argv) >= 3:
        dst = argv[-1]
        names = {n: p for n, p, _ in SOURCES}
        files = []
        for path in argv[1:-1]:
            parser = names.get(os.path.basename(path).lower())
            if not parser:
                print("Unknown export %s: expected one of %s" % (path, ", ".join(names)))
                return 2
            files.append((path, parser))
    elif len(argv) == 1:
        dst = os.path.join(here, "egw.sqlite")
        if os.path.exists(dst):
            dst += ".new"   # the running server swaps it in at its next start
        files = [(os.path.join(data, n), p) for n, p, _ in SOURCES if os.path.exists(os.path.join(data, n))]
        if not any(os.path.basename(f) == "egw-comp.txt" for f, _ in files):
            print("Export not found: %s\nSee data/README.md for how to make it."
                  % os.path.join(data, "egw-comp.txt"))
            return 1
    else:
        print(__doc__)
        return 2
    for f, _ in files:
        if not os.path.exists(f):
            print("Export not found: %s" % f)
            return 1
    print("Building %s from %s ..." % (dst, ", ".join(os.path.basename(f) for f, _ in files)))
    build(dst, files)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
