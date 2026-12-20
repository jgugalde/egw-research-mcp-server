# Changelog

## 1.3.1 — 2026-12-20

- *Ye Shall Receive Power* is one work again. The CD-ROM lists each of its
  months as a work of its own, coded `January` ... `December` ("The Coming of
  the Spirit" ...), though every paragraph's reference is `YRP`. The months
  now go into `YRP` (1,655 paragraphs), and every reading's heading carries
  its month ("January — A Burning Fire"; the first of each month also gives
  the month's title, "January—The Coming of the Spirit"), so `works: ["YRP"]`,
  `egw_outline` and the counts by work treat it as one book and
  `egw_outline` with `contains: "January"` lists all 31 January readings. Ellen White's books: 126
  (was 138). Rebuild with `python build_index.py`.

## 1.3.0 — 2026-12-18

Eight more infobases from the EGW Research 2008 CD (index schema 4; rebuild
with `python build_index.py`). All are optional.

New libraries, searched with the existing tools:
- **EGW Biography** (`data/egw-bio.txt`, library `BIO`): Arthur L. White's six
  volumes, *Woman of Vision*, *Ellen G. White in Europe* and the *Life
  Sketches* manuscript, 20,616 paragraphs with their `{1BIO 52.3}`
  references. Six works the infobase shares with her writings are indexed
  once, in `EGW`.
- **Ellen G. White Reference Works** (`data/egw-ref.txt`, `REF`): 16 books,
  21,404 paragraphs.
- **White Estate Research Documents** (`data/egw-doc.txt`, `DOC`): 110
  papers, 18,379 paragraphs.
- **Stories about Ellen G. White** (`data/egw-stor.txt`, `STOR`): 8 books,
  4,769 paragraphs.
- These last three have no references. Works are found by their titles,
  paragraphs are cited `{MOL ¶123}`, and each shows the printed page it
  starts on. Each work's page-number convention (top or foot of the page) is
  chosen by checking its table of contents.

New index and reference tools:
- `egw_topic`: the *Comprehensive Index to the Writings of Ellen G. White*
  (Topical Index), 13,557 topics and 304,275 entries; look up a topic, narrow
  it, or search inside all entries.
- `egw_scripture` now begins with the White Estate's **Scripture Index**
  (13,858 verse entries): every page where she comments on a passage. Turn it
  off with `index: false`.
- `egw_bibliography`: the *Bibliography of the Complete Published Ellen G.
  White Writings* (652 entries).
- `egw_define`: Noah Webster's 1828 *American Dictionary* (70,568 entries).

Server:
- `egw_get` reads index-style lists (`PP 317, 320-3; 3T 296`), short page
  ranges (`DA 281-9` = pages 281–289), `3SM 339:1` and `LHU 47:k`, and
  printed pages of the new works (`MOL 145`).
- Library names and aliases for the new libraries; `egw_list_works` and
  `egw_about` list them in a fixed order.
- 12 tools; `test_server.py` has 143 checks.

Build:
- Faster: paragraph counts per work no longer scan the whole table, and the
  index splitter uses a set of work codes instead of a large regular
  expression. A full build of all eleven exports takes a minute or two.

Docs:
- New `docs/USER-GUIDE.md`: how to search every library on its own and all
  of them together, with examples tested against the live index, research
  recipes and tips.

## 1.2.0 — 2026-12-18

Two more libraries from the EGW Research 2008 CD (index schema 3; rebuild with
`python build_index.py`):
- **Words of the Adventist Pioneers** (`data/apl-wap.txt`, library `APL`): 399
  works and 542,456 paragraphs, 536,602 of them with references. Works come
  from the metadata blocks and the reference codes. Periodicals are named from
  their article citation lines. Every paragraph is credited to the author or
  editor in its reference.
- **Historical Reference Works** (`data/apl-hist.txt`, library `HIST`):
  D'Aubigné, Edersheim, Foxe, Luther and Wylie, with 22,285 paragraphs. The
  source has no references, so paragraphs are cited as `{CODE ¶n}`.
- Both are optional. `build_index.py` indexes whichever exports are in
  `data/`, and the build summary gives one line per library.
- 99,115 Bible citations are indexed across the three libraries.

Server:
- New `library` option for search, count, Scripture and list works: `EGW`
  (the default), `APL`, `HIST`, `all`, or a comma-separated list. Giving
  `works` alone searches those works wherever they are.
- Results show the author for the pioneers and historians.
- `egw_get` accepts pioneer references as printed (`1865 JNA, CRBJ 5.1`), in
  short form (`CRBJ 5.1`), and historical citations (`HRSC ¶808`).
- `egw_list_works` groups works by library and shows authors and years. It
  can search by author name.
- `egw_about` reports each library.
- In date order, undated items (`ND`) now come last, not first.
- `test_server.py` now runs 110 checks.

The Ellen White index is unchanged: 408 works, 256,826 paragraphs and 250,279
references, identical to 1.1.0.

## 1.1.0 — 2026-12-18

Parser (index schema 2; rebuild with `python build_index.py`):
- Recovered 246 references the first version lost. It now misses 2, both
  malformed in the source. The lost references were in these layouts:
  - a page number before the reference (`(224) {CH 223.2}`, `-338- {18MR 337.6}`);
  - a reference at the start of a line, or two on one line;
  - paragraphs indented by one space;
  - one-line paragraphs that were taken for headings;
  - indented verse.
- Paragraphs broken by a page number, and Folio paragraphs that span blank
  lines (an introduction, poems, then a citation such as `R. V.`), are now
  kept whole.
- Numbered letter titles (`1 - No Colonizing`) are no longer treated as
  separate works. That removed 90 false works.
- Bylines, page dashes, separators and table-of-contents lines no longer
  replace headings. Subheadings are stored separately from chapter and
  article titles.
- Notes wholly in brackets are flagged as editorial.
- Lettered front-matter pages (`GC88 a.1`) are accepted, and so is a
  periodical reference missing a comma.
- Added the Bible abbreviations `Thes.` and `Canticles`.
- `build_index.py` runs without arguments. It writes `egw.sqlite.new` when
  the index is in use.

Server:
- `egw_outline` pages its results and can filter by year or text. The Review
  and Herald previously returned thousands of lines.
- `egw_get` takes ranges across pages (`DA 123.2-124.1`), en dashes,
  abbreviated and ISO periodical dates, `:` as the separator, and lists of
  references. It shows every paragraph when a reference is duplicated in the
  source.
- Search treats hyphenated and apostrophe words as phrases, keeps quoted
  phrases inside a normal query, and gives a clear message for bad FTS syntax
  or an empty query.
- `egw_scripture` accepts `Jn`, `Mt`, `Mk`, `Lk`, `1John`, `I John`, reversed
  ranges and en dashes, and names the candidates for an ambiguous
  abbreviation.
- Results show work · chapter/article · subheading.
- Number and true/false values sent as strings are understood.
- Output is capped at 60,000 characters.
- `resources/list` and `prompts/list` are answered.
- The server swaps in `egw.sqlite.new` at start-up, and refuses an index
  built by an older version.
- Added `test_server.py`: 81 end-to-end checks.

## 1.0.0 — 2026-12-18

- First version: a Folio Views text export indexed into SQLite FTS5, and
  nine MCP tools (search, count, get, context, read, outline, list works,
  Scripture index, about).
