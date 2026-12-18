# How it works

## Why an export?

EGW Research 2008 is a Folio Views 4 application. Its books are Folio
infobases (`.nfo`): compressed, proprietary files with no public API. The
end-user license forbids reverse-engineering the software, so this project
does not read those files. It uses Folio's own **File → Export** command,
which writes the infobase as plain text (`Generic Text`). This edition does
not offer the richer Folio Flat File format.

## The export format

Generic Text loses Folio's markup, but the layout is consistent:

```
BOOKS                                   <- collection, at the margin
AA - The Acts of the Apostles (1911)    <- work: CODE - Title (year)

Chap. 1 - God's Purpose for His Church  <- heading, at the margin
     The church is God's appointed ...  <- paragraph, indented 5 spaces,
     ... to the world.  {AA 9.1}           ending in its reference
                                        76   <- page number, far right
continued text after a page break ...
           "Poetry or quoted verse,     <- verse, indented further
            line by line" Psalm 23:1.
                    Centered Subheading
```

Periodicals end paragraphs with `{RH, November 21, 1907 par. 1}`, and
articles begin with a date-and-title line such as
`November 21, 1907 A Call to Consecration`.

The file is Windows-1252 text with CRLF line endings.

## Parsing rules (`build_index.py`)

The parser reads line by line, tracking indentation, blank lines and page
breaks:

1. **Collections**: `BOOKS`, `PERIODICALS`, `PAMPHLETS`, `MANUSCRIPT RELEASES`
   and `MISCELLANEOUS COLLECTIONS`, at the margin.
2. **Works**: `CODE - Title` at the margin, where the code contains a letter
   or the title has a year. Numbered letter titles such as
   `1 - No Colonizing` are headings, not works.
3. **References**: a `{...}` is a reference only if it parses as a book form
   (`CODE page.para`, where the page may be roman or lettered) or a
   periodical form (`Title, Month D, YYYY par. N`). Braces around ordinary
   words in the text are left alone. A line may hold several references,
   start with one, or be nothing but one. Text before each reference closes
   the open paragraph. A page number on the same line (`(224) {CH 223.2}`,
   `-338- {18MR 337.6}`) is dropped.
4. **Page numbers and page breaks** (`76`, `- 2 -`, `-ii-`, `(123)`) are
   dropped. A paragraph continues across them.
5. **Skipped lines**: bylines (`Mrs. E. G. White`), separators (`* * * * *`),
   `(Concluded.)`, table-of-contents lines with dot leaders, and
   `Table of Contents`.
6. **Paragraphs** start with a 3–7-space indent, or with a long or referenced
   line indented further. Short consecutive lines join as one paragraph of
   poetry.
7. **A short line at the margin** is a *candidate*. If no reference closes it,
   it becomes a **heading**. Consecutive heading lines with no paragraph
   between them are combined (`Letter 12, 1890 — Dear Brother:`). Periodical
   date-and-title lines are always headings.
8. **Short centered lines** are **subheadings**, unless a reference then closes
   them. In that case they were indented verse or a signature, and they become
   the paragraph's text.
9. **Held blocks.** A Folio paragraph can span blank lines: an introduction,
   several poems, then the reference. Text without a reference is held. A
   later reference then closes all of it in these cases:
   - a bare reference line;
   - a short citation line such as `R. V. {DA 62.1}`;
   - a block at the margin.

   A new indented paragraph or a heading releases the held text as
   paragraphs without references.
10. **Editorial text**: a paragraph with no reference, mostly in capitals (as
    forewords are), or wholly in brackets (`[Release requested by ...]`) is
    flagged as editorial and left out of searches by default.
11. **Bible citations** are taken from each paragraph's text:
    - 66 books with common abbreviations, including roman-numeral prefixes;
    - verse ranges (`14:6-12`) and lists (`58:13, 14`);
    - continuations (`Colossians 2:6; 3:1`).

## Validation

These checks were run against the full 2008 export:

| Check | Result |
|---|---|
| References in the export vs. in the index | 250,293 vs. 250,279. The 14 differences are 12 braces around ordinary words and 2 references that are malformed in the source (`{PH095 41}` has no paragraph number; `{CTBH v.1}` stands on a table-of-contents line). |
| 400 random paragraphs compared with the source | All match. Each starts where the source paragraph starts and ends at its reference. |
| `test_server.py` | 81 checks pass. No call takes over 1.5 seconds. Ranked searches for very common words such as "the" take about 0.2 s. |

## Index schema (`egw.sqlite`)

```sql
works(id, code, title, year, section, subgroup, n_paras)
paras(id, work_id, seq,                 -- seq: order within the work
      ref, ref_code, page, page_label, para, pdate,   -- parsed reference
      heading, subheading, egw, text)   -- egw = 1 for her own referenced text
scripture(para_id, book, chapter, v1, v2)
meta(key, value)                        -- source, built, schema (= 2)
paras_fts  -- FTS5 over paras.text (unicode61, diacritics removed)
```

`page` holds numeric pages. Roman and lettered pages are kept in
`page_label`. `pdate` is the ISO date of a periodical paragraph.

## Known limitations

- **Duplicate references in the source.** Folio sometimes repeats a reference
  on two paragraphs (`{6T 414.3}`). Several articles in one periodical issue
  also each have a `par. 1`. The index keeps both, faithful to the source.
- **Paragraphs without references.** About 6,500 remain. Most are prefaces,
  notes and front matter, and some texts in compilations have no reference in
  the source.
- **Headings** are inferred from layout. A few unusual layouts (letters,
  tables, poetry printed at the margin) may show a salutation or a line of
  verse as a heading or subheading. Paragraph text and references are not
  affected.
- **Dates.** Decade counts use the periodical date, or else the work's
  publication year. A compilation counts under its compilation year, not the
  year the passage was first written.
- **Edition.** The text is the 2008 CD-ROM edition. The online EGW Writings
  library has since added material and revised some texts.
- **Other infobases on the CD** (EGW Index, Scripture Index, Webster 1828,
  KJV, Pioneer Library) are not indexed. The Spanish edition (`EGWEspanol`)
  has not been tested.
