# How it works

## Why an export?

EGW Research 2008 is a Folio Views 4 application. Its books are Folio
infobases (`.nfo`): compressed, proprietary files with no public API. The
end-user license forbids reverse-engineering the software, so this project
does not read those files. It uses Folio's own **File → Export** command,
which writes the infobase as plain text (`Generic Text`). This edition does
not offer the richer Folio Flat File format.

Three infobases are indexed, each with its own parser in `build_index.py`:

| Export | Infobase file | Parser | Library code |
|---|---|---|---|
| `data/egw-comp.txt` | `egw-comp.nfo`, The Published Ellen G. White Writings | `parse_egw` | `EGW` |
| `data/apl-wap.txt` | `apl-wap.nfo`, Words of the Adventist Pioneers | `parse_apl` | `APL` |
| `data/apl-hist.txt` | `apl-hist.nfo`, Historical Reference Works | `parse_hist` | `HIST` |

The parsers feed one `Writer`, which assigns work and paragraph ids, extracts
Bible citations from every paragraph, and builds the full-text index.

# Ellen G. White writings (`parse_egw`)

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

# Words of the Adventist Pioneers (`parse_apl`)

## The export format

The export is 281 MB and 1.15 million lines, from 803,279 Folio records. It is
laid out differently from Ellen White's writings:

```
Andrews, John Nevins (1829-1883)                    <- author, with a biography
The Commandment to Restore and to Build Jerusalem
Name: <TAB>The Commandment to Restore and to Build Jerusalem    <- metadata block
Book Code: <TAB>CRBJ
Author: <TAB>Andrews, John Nevins
Author Code: <TAB>JNA
Date of Publication: <TAB>1865
Publisher: <TAB>...
Publication Type: <TAB>Book
Number of Pages: <TAB>55

    Chapter 1: THE SUBJECT STATED<TAB>5             <- table of contents (tab, page)
Chapter 2: THE DECREE OF CYRUS                      <- heading
Mr. T., in order to extend the 483 prophetic        <- paragraph at the margin
7                                                   <- page number
days from the decree ... birth. {1865 JNA, CRBJ 6.5}
```

Periodical article collections, and the chronological run of periodicals from
1840, have no metadata block. They are headed by lines such as
`The Advent Review and Sabbath Herald, Vol. 54 (1879)`, then a date line, then
an article citation such as
`"The Death of Saul" The Advent Review And Sabbath Herald 54, 25, p. 195.`

A reference has the form `{[date] AUTHOR, WORK page.para}`. The date can be
`1865`, `July 12, 1894`, `April 1902`, `May, 1893` or `ND`, or be left out.
The author code may end in `e` for an editor (`UrSe`), or be `N/A`.

## Parsing rules

1. **Metadata blocks** (`Name:`, `Book Code:`, … `Number of Pages:`) register
   a work: its title, year, author, and type. The type becomes the
   collection: BOOKS, PAMPHLETS, LETTERS, STUDY GUIDES or SERMONS. Words like
   `PERIODICALS` also occur inside the text, so they are not trusted as
   section markers.
2. **Works** are created from the work code in each paragraph's reference.
   Codes with no metadata block are periodicals. Each is named from its
   article citation lines (most reliable), else from its volume or
   `… Articles (1879-1904)` headings, else from a `Title (year)` heading.
3. **Paragraphs:** lines are collected until a line ends in a reference, so a
   paragraph broken by a page number is kept whole. Text before each of
   several references on one line is closed by that reference.
4. **Blank lines** end a block that had no reference. Up to three short lines
   become heading lines, joined as `date — article title`. Title-page lines
   are left out of headings: everything before a "Table of Contents" line,
   "Information about this Book", and bylines such as "By Eld. J. N.
   Andrews". Longer text (book descriptions, biographies) is kept as a
   paragraph without a reference and attached to the next work.
5. **Tabs:** a tabbed line with no reference that ends in a page number is a
   table-of-contents line and is skipped. Other tabbed lines (tables,
   indented verse) are kept as text.
6. **Authors:** the author code of each reference is translated through the
   metadata blocks once the whole file has been read. `UrSe` becomes
   `Smith, Uriah (editor)`. Codes with no metadata keep the code, e.g.
   `WAS (editor)`. `N/A` gives no author.

# Historical Reference Works (`parse_hist`)

The export is 21 MB, from 29,936 Folio records. It holds five works, one per
author:
- J. H. Merle d'Aubigné, *History of the Reformation of the Sixteenth
  Century* (`HRSC`)
- Alfred Edersheim, *The Bible History, Old Testament* (`BHOT`)
- John Foxe, *Fox's Book of Martyrs* (`FBM`)
- Martin Luther, *Luther on Galatians* (`LUGA`)
- J. A. Wylie, *History of Protestantism* (`HIPR`)

The text has **no references**: only one `{…}` occurs in the whole file. The
parser builds the structure from the layout:

1. `Surname, Names (1794-1872)` starts an author, and the next line is the
   work's title. The work code is taken from the title's initials.
2. Page-number lines are dropped. Text split by one is joined again when the
   next line starts in lowercase, or when the line before had no final
   punctuation.
3. A short line without final punctuation is a heading. Lines that begin with
   Volume, Book or Part, and `History of …—Volume n`, are the main heading.
   Chapter numbers, chapter summaries and Bible-passage lines become the
   subheading.
4. Every other line is a paragraph, cited as `{CODE ¶n}`, where n is its
   number within the work. These citations stay the same as long as the
   export and the parser do.

# Validation

These checks were run against the full 2008 exports.

## Ellen G. White writings

| Check | Result |
|---|---|
| References in the export vs. in the index | 250,293 vs. 250,279. The 14 differences are 12 braces around ordinary words and 2 references that are malformed in the source (`{PH095 41}` has no paragraph number; `{CTBH v.1}` stands on a table-of-contents line). |
| 400 random paragraphs compared with the source | All match. Each starts where the source paragraph starts and ends at its reference. |


## Words of the Adventist Pioneers

| Check | Result |
|---|---|
| References in the export vs. in the index | 536,712 vs. 536,602. Of the 110 missing, 72 are malformed in the source (no paragraph number, e.g. `{April 2, 1895 ATJ, GCB 12}`). |
| 400 random paragraphs compared with the source | 399 match exactly. In the other, an image caption ("Page 393 Picture 3: …") is joined to the start of the paragraph. |

## Historical Reference Works

Sampled paragraphs, headings and page-break joins were checked by hand. No
page number remains as a heading, and only 54 of the 22,285 paragraphs start
in lowercase.

## Tests and speed

`test_server.py` runs 110 checks, and all pass. No call takes over 1.5
seconds. A ranked search for a word as common as "the" across all 821,567
paragraphs takes about 0.6 s. Typical searches take a few hundredths of a
second.

# Index schema (`egw.sqlite`, schema 3)

```sql
works(id, code, title, year, section, subgroup,
      library,                          -- EGW, APL or HIST
      author,                           -- work author (pioneer books, historians)
      n_paras)
paras(id, work_id, seq,                 -- seq: order within the work
      ref, ref_code, page, page_label, para, pdate,   -- parsed reference
      heading, subheading,
      main,                             -- 1 = the library's own referenced text
      author,                           -- paragraph author (pioneer references)
      text)
scripture(para_id, book, chapter, v1, v2)
meta(key, value)                        -- source, built, schema (= 3)
paras_fts  -- FTS5 over paras.text (unicode61, diacritics removed)
```

`page` holds numeric pages, or the paragraph number for historical works.
Roman and lettered pages are kept in `page_label`. `pdate` is an ISO date
(`1894-07-12`, `1902-04` or `1865`) for periodical and dated pioneer
references.

# Known limitations

General:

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
- **Other infobases on the CD** (EGW Topical Index, Scripture Index, Webster
  1828, KJV, EGW Biography) are not indexed. The Spanish edition
  (`EGWEspanol`) has not been tested.

Ellen G. White writings:
- In *Life Sketches of James White and Ellen G. White* (1880 and 1888, `LS80`
  and `LS88`), James White's chapters carry Ellen White's references and are
  indexed as her text.

Words of the Adventist Pioneers:
- **Untitled periodicals:** five small periodicals or extras have no
  recognizable title in the export, so their code serves as the title
  (`GBJ`, `EVCO`, `ADREs`, `ADREx`, `DAAR`).
- **Editor codes:** codes with no metadata block, such as `WASe`, `LAHe` and
  `LTNe`, are shown as the code, e.g. `WAS (editor)`. They are not resolved
  to names.
- **Codes shared with Ellen White's periodicals:** a few work codes, such as
  `GCB` and `GCDB`, exist in both libraries. Use `library` to choose.
- **Headings:** an article's heading is built from the lines before its first
  paragraph (date, title, volume), so it can include a masthead line.

Historical Reference Works:
- **Citations:** these works have no printed references. Their `¶` citations
  are the paragraph's position in this index, not a page in a printed
  edition. Quote them together with the work title and the chapter shown.
- **Short lines:** a short line without final punctuation is read as a
  heading, so a few short poem lines may appear as subheadings.
