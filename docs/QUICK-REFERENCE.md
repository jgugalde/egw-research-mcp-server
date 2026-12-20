# EGW Research quick reference

Dec 20, 2026 · @Jeffrey Ugalde

## Overview

egw-research is a search server on your computer that holds the full text of the Ellen G. White Estate’s EGW Research 2008 CD-ROM, indexed for fast searching. The current index was built on December 20, 2026.

What the index holds:

- 256,826 paragraphs of Ellen White’s published writings, plus six more libraries (next section)
- 103,515 Bible citations, linked to the paragraphs that cite them
- The White Estate’s Scripture Index (13,858 entries) and Comprehensive Topical Index (13,557 topics, 304,275 entries)
- The Bibliography of her published writings (652 entries)
- Noah Webster’s 1828 American Dictionary (70,568 entries)

You don’t need to name tools. Ask Claude in plain words, such as “find where Ellen White comments on Daniel 8:14.” This guide names each tool and its options so you can ask for exactly what you want.

Searches cover only Ellen White’s own writings unless you ask for another library. A second connector, egw2-research, holds her writings as the White Estate publishes them today; the sections on egw2-research and on choosing a connector below cover it.

## Libraries and sections

Every search tool takes a `library` option. Use one code, several codes separated by commas (`EGW,BIO`), or `all`.

| Code | Library | What it contains | Works | Paragraphs |
| --- | --- | --- | --- | --- |
| EGW | Ellen G. White writings (default) | Books (126), Periodicals (64), Manuscript Releases (27), Miscellaneous Collections (12), Pamphlets (167) | 396 | 256,826 |
| APL | Words of the Adventist Pioneers | J. White, Bates, Andrews, U. Smith, A. T. Jones, Waggoner, Miller, Himes and others: Periodicals (39), Books (243), Pamphlets (106), Study Guides (4), Letters (6), Sermons (1) | 399 | 542,456 |
| HIST | Historical Reference Works | D'Aubigné, Edersheim, Foxe, Luther, Wylie | 5 | 22,285 |
| REF | Reference works about her ministry | Messenger of the Lord, Her Critics, A Prophet Among You and others | 16 | 21,404 |
| BIO | Biography | A. L. White's 6 volumes, Woman of Vision, EGW in Europe | 9 | 20,616 |
| DOC | White Estate research documents | Papers on the sanctuary, 1888, tithe, the shut door and more | 110 | 18,379 |
| STOR | Stories about Ellen White | Collected stories | 8 | 4,769 |

To narrow a search within a library, set `section` to one of its collections, for example `PERIODICALS` or `MANUSCRIPT RELEASES`. To limit a search to particular works, list their codes in `works`, for example `["DA","GC","RH"]`.

## Quick start: which tool for which task

| Task | Tool | Example ask |
| --- | --- | --- |
| Find paragraphs containing words or a phrase | `egw_search` | Find “present truth” in her earliest writings |
| Find what she wrote on a Bible passage | `egw_scripture` | Where does she comment on Rev 14:6? |
| Look up a subject in the Topical Index | `egw_topic` | Topical Index entries for Sabbath, “change of” |
| Get the exact text of a reference, or check a quotation | `egw_get` | Get DA 123.2 |
| Read the paragraphs around a quotation | `egw_context` | Show DA 123.2 in context |
| Read a chapter or article in order | `egw_read` | Read the first chapter of The Desire of Ages |
| List a book’s chapters or a periodical’s articles | `egw_outline` | Outline of DA |
| Count how often a word or phrase appears | `egw_count` | Count “present truth” in Ellen White and the pioneers |
| Find a work’s code | `egw_list_works` | List J. N. Andrews’ works |
| Look up publication facts | `egw_bibliography` | When was The Desire of Ages first published? |
| Find a word’s 1828 meaning | `egw_define` | What did “prevent” mean in 1828? |
| Describe the index | `egw_about` | What’s in the EGW index? |

## Full-text search: egw\_search

`egw_search` finds paragraphs and returns each one with its exact reference, such as {DA 123.2}. The total number of matches comes first, then a short snippet of each paragraph with the matched words marked «like this».

### Search modes

| Mode | Finds paragraphs with | Example query |
| --- | --- | --- |
| `all` (default) | Every word, anywhere in the paragraph | `sanctuary cleansing` |
| `phrase` | The exact words, in order | `"present truth"` |
| `any` | At least one of the words | `Sabbath Sunday` |
| `near` | The words within `distance` words of each other (default 10) | `latter rain` with distance 5 |
| `fts` | Raw SQLite FTS5 syntax: AND, OR, NOT, NEAR() and grouping | `sanctif* NOT perfection` |

Add `*` to find a word’s endings: `sanctif*` matches sanctify, sanctified and sanctification.

### Options

- `library`, `section`, `works`: where to search (see Libraries and sections)
- `year_from`, `year_to`: for periodicals, the article’s year; for everything else, the work’s publication year
- `sort`: `relevance` (default), `chronological` or `canonical`
- `full_text`: whole paragraphs instead of snippets
- `include_editorial`: also search prefaces, forewords and compilers’ notes (off by default)
- `limit` (1–100, default 20) and `offset` for paging

### Examples tested on your index

- `"present truth"`, phrase mode, chronological: 1,886 paragraphs. The earliest is the broadside of January 31, 1849, {Broadside2, January 31, 1849 par. 3}.
- `latter rain`, near mode with distance 5, library APL, 1888–1890: 2 paragraphs, including A. T. Jones’ exposition of Matthew 24 {March 14, 1890 ATJ, EMTF 56.1}.

When there are more results, the reply says so with the next offset, for example “More results: call again with offset=2.”

## Bible passages: egw\_scripture

`egw_scripture` finds where a Bible passage is discussed. Give it a verse (`John 3:16`), a range (`Rev 14:6-12`) or a whole chapter (`Daniel 8`).

For Ellen White it answers in two parts:

1. **Scripture Index entries.** The White Estate’s four-volume index lists every page where she comments on the passage, even where she doesn’t quote it. An entry marked `:k` is a key passage.
2. **Citing paragraphs.** These are the paragraphs that cite the passage by chapter and verse.

Example: `Rev 14:6` returns index entries for the verse and for each range that includes it (14:6-7, 14:6-8, 14:6-12 and others), then 49 paragraphs that cite Revelation 14:6.

### Options

- `full_text`: whole paragraphs (default) or references only (`false`)
- `index`: include the Scripture Index entries (default true)
- `sort`: `books_first` (default) or `chronological`
- `library`: set to `APL` to see how the pioneers used the passage, or to another library
- `works`, `section`, `year_from`, `year_to`, `limit`, `offset`: as in egw\_search

Index entries are page references. `GC 311-2` means pages 311–312, and `UL 277:6` means page 277, paragraph 6. Pass them to egw\_get as written to read the text.

## Topical Index: egw\_topic

`egw_topic` looks up a subject in the Comprehensive Index to the Writings of Ellen G. White and returns its entries and sub-entries with page references.

There are three ways to use it:

- `topic`: a subject name, such as `Sabbath`, `Health reform` or `Sanctuary`. A partial name lists the topics that match.
- `contains`: narrows a long topic to entries containing some text. Example: topic `Sabbath` with contains `change of` returns GC 52-4, and from the supplement, Mar 205:4.
- `search`: finds words inside entries across all topics, with `mode` set to `all`, `phrase` or `any`.

Results show 120 entries by default. Use `limit` and `offset` to page through more.

Entries under **Supplement** come from later compilations and are cited page:paragraph. `DA 281-9` means pages 281–289, and `3SM 339:1` means page 339, paragraph 1. Pass either form to egw\_get as written.

## Reading and verifying quotations

Four tools work together to get from a reference to the exact text and its setting.

### egw\_get: exact text by reference

Use `egw_get` to check a quotation word for word. It accepts every reference form in the cheat sheet below, and several references at once separated by `;`. Example: `DA 123.2; RH, November 21, 1907 par. 3` returns both paragraphs, each with its work, chapter or article heading.

It also takes index-style lists straight from the Topical or Scripture Index, such as `PP 317, 320-3; 3T 296`.

### egw\_context: the paragraphs around a quotation

`egw_context` shows the paragraphs before and after a reference, with the reference itself marked ▶. Set `before` and `after` to choose how many (default 3, maximum 40).

### egw\_read: a work in order

`egw_read` reads a work from a starting point. Give the `work` code and one of these:

- `heading`: text in a chapter or article heading
- `from_ref`: a reference to start at
- `start`: a paragraph sequence number from egw\_outline

Set `count` for the number of paragraphs (default 25, maximum 80).

### egw\_outline: chapters and articles

`egw_outline` lists a book’s chapters, or a periodical’s articles, with the reference and sequence number each starts at. Example: DA has 88 sections, and Chap. 1, “God With Us,” starts at {DA 19.1}, sequence 10.

Options: `contains` filters headings, `year` limits a periodical to one year, and `limit` (default 150) with `offset` pages the list.

## Counting usage: egw\_count

`egw_count` counts the paragraphs that match a word or phrase and breaks the total down by collection and by work. It takes the same `query`, `mode`, `distance`, `library`, `section`, `works` and year options as egw\_search.

- `by_decade`: adds a breakdown by decade, useful for seeing when a term came into use
- `limit`: the number of works listed (default 40)

Example: `"present truth"` in phrase mode with library `EGW,APL` matches 11,067 paragraphs in 326 works. The top three are the pioneers’ periodical *The Present Truth* (5,752), the *Advent Review and Sabbath Herald* (2,492) and the *General Conference Bulletin* (294).

The counts are of matching paragraphs, not of every occurrence. A paragraph that uses the phrase three times counts once.

## Finding works: egw\_list\_works and egw\_bibliography

`egw_list_works` lists works with their codes, by library. Search with `query` for words in the title, the code or the author’s name, and narrow with `library` and `section`. Example: `Andrews` in library APL lists 26 works by J. N. Andrews with their codes, years and sizes, such as CRBJ, *The Commandment to Restore and to Build Jerusalem* (1865).

`egw_bibliography` gives publication facts for Ellen White’s works from the Bibliography of her Complete Published Writings: title, year first published, publisher, edition, pages and code. Search by title words or a code, and narrow with `section` (BOOKS, PERIODICALS, PAMPHLETS, MISCELLANEOUS COLLECTIONS or TITLES NOT INCLUDED).

Example: *The Desire of Ages* was first published in 1898. The edition indexed is Pacific Press, 1940, 863 pages, code DA.

Search the bibliography by title words for a precise answer. A short code like `DA` also matches inside other codes and titles, and returned 78 entries.

## Word meanings in 1828: egw\_define

`egw_define` gives a word’s definition from Noah Webster’s 1828 *American Dictionary of the English Language*, the English of Ellen White’s and the pioneers’ day. Words such as conversation, prevent and peculiar have shifted meaning since then.

- `word`: the word to define
- `search`: words to find inside definitions instead, with `mode` set to `all`, `phrase` or `any`
- `limit`: entries to show (default 10)

Example: for `prevent`, Webster gives the older senses “to go before; to precede,” citing Psalm 119:147, and notes they were already obsolete in 1828. The only current sense then was “to hinder.”

## Reference formats cheat sheet

| Source | Format | Example |
| --- | --- | --- |
| Book paragraph | code page.paragraph | `DA 123.2` |
| Paragraph range | page.paragraph-paragraph, or across pages | `DA 123.2-4`, `DA 123.2-124.1` |
| Whole page or pages | code page | `DA 123`, `DA 123-125` |
| Manuscript Releases | volume, code, page.paragraph | `1MR 45.3` |
| Periodical paragraph | code, date par. n | `RH, November 21, 1907 par. 3` |
| Whole periodical article | code date | `ST Jan 2 1893` |
| Biography | volume, BIO, page.paragraph | `1BIO 123.4` |
| Pioneers | as printed, with or without year and author | `1865 JNA, CRBJ 5.1` or `CRBJ 5.1` |
| Historical, reference, document and story works | code ¶paragraph, or a printed page | `HRSC ¶808`, `MOL ¶123`, `MOL 145` |
| Index page references | pages, or page:paragraph | `GC 311-2`, `3SM 339:1` |
| Several at once | separated by `;` | `PP 317, 320-3; 3T 296` |
| Bible passage (egw\_scripture) | book chapter:verse, a range or a chapter | `John 3:16`, `Rev 14:6-12`, `Daniel 8` |

Cite quotations by the {reference} shown with each paragraph. Historical works, reference works, research documents and stories have no printed references, so they are cited by work code and paragraph number, such as {HRSC ¶808}, with the printed page where the text has one.

## egw2-research: the current White Estate edition

egw2-research holds Ellen White’s writings as the White Estate publishes them today on egwwritings.org, built from its EPUB books. Its index was built on December 20, 2026 (version 2.3.0). Its tools are named `egw2_…` and work like the `egw_…` tools above, so both connectors can run at once.

| Library | egw2-research | egw-research |
| --- | --- | --- |
| Ellen White’s writings (EGW) | 311,603 paragraphs: books (158), periodicals (67), pamphlets (200), Manuscript Releases (27), collections (11) | 256,826 paragraphs |
| Adventist Pioneers (APL) | 542,456 paragraphs, copied from the CD-ROM with the same references | 542,456 paragraphs |
| Historical works (HIST) | 26 works | 5 works |
| Study guides (SG) | 29 works | none |
| Biography, reference works, research documents, stories | Yes | Yes |
| Topical Index, Scripture Index, Bibliography | No | Yes |
| Webster’s 1828 | 70,568 entries, A to Z | 70,568 entries, A to Z |
| Bible citations linked | 120,882 | 103,515 |

It has eleven tools: `egw2_search`, `egw2_count`, `egw2_get`, `egw2_context`, `egw2_read`, `egw2_outline`, `egw2_list_works`, `egw2_scripture`, `egw2_define`, `egw2_about`, and one with no egw-research counterpart, `egw2_from_source`.

### What egw2-research adds

- **Where a compilation paragraph came from.** A paragraph from a compilation shows its original source, such as “Source: Testimonies for the Church 7:14 (1902)”. That counts sources printed at the end of the paragraph after a dash as well as those printed as notes.
- **egw2\_from\_source** works the other way: give it an original and it lists every compilation that reprints it. A book code works (“7T 14” is read as *Testimonies for the Church* 7:14, “MH 349” as *The Ministry of Healing*, 349), and numbers stay whole (“7:14” never matches “5:146”).
- **Labels on books that are not her exact words.** Adaptations in today’s language (*Humble Hero*, *Love Under Fire*, *Steps to Jesus*, *True Education* …), condensations (*From Eternity Past*, *From Here to Forever* …) and devotionals with inclusive wording (*Homeward Bound*, *From the Heart*, *Christ Triumphant*, *To Be Like Jesus*) say so in brackets after their title. *A Call to Stand Apart* is in two forms: AC is a paraphrase and CSA is her original wording.
- **A year for every Ellen White book**, so year filters and chronological order include the newer compilations.
- **Books published after 2008**, such as *Ministry to the Cities* (2012) and *Homeward Bound* (2015), and the SDA Bible Commentary’s Ellen G. White comments, each indexed under the verse it comments on.

The two editions number some paragraphs differently. Check a reference in the edition you will cite.

## Which connector to use

Use egw-research for the indexes and egw2-research for current wording and newer books; either works for the pioneers and Webster’s 1828.

| Task | Connector | Tool |
| --- | --- | --- |
| Where she comments on a verse, including pages that don’t cite it | egw-research | `egw_scripture` (Scripture Index) |
| Paragraphs citing a verse, in books published after 2008 too | egw2-research | `egw2_scripture` |
| A subject in the Topical Index | egw-research | `egw_topic` |
| Publication facts for a book | egw-research | `egw_bibliography` |
| Where a compilation paragraph came from, or where a passage was reprinted | egw2-research | `egw2_from_source` |
| Wording as the White Estate publishes it today | egw2-research | `egw2_get` |
| Books published after 2008, study guides, the 21 added historical works | egw2-research | `egw2_search` |
| The Adventist pioneers | Either | `egw_search` or `egw2_search` with library APL |
| A word’s meaning in 1828 | Either | `egw_define` or `egw2_define` |
| Checking a quotation | Both | `egw_get` and `egw2_get`, to compare the two editions |

Quote Ellen White from the original book. Where a compilation, adaptation or devotional gives the passage, trace it to its source first.

## Working with BibleWorks

BibleWorks 9 supplies the Bible text, the Greek and Hebrew, and word searches. egw-research supplies what Ellen White and the pioneers wrote about it. These four workflows combine them.

### Verse study

1. Read the passage in BibleWorks with `bw_goto`, in an English version (nkj, kjv, esv) and in BNM or WTM for each word’s lemma and parsing.
2. Find her comments with `egw_scripture` on the same reference.
3. Pull the Scripture Index pages with `egw_get`.
4. Run `egw_scripture` again with library `APL` to compare the pioneers.

### Word study

1. Find every verse with a Greek or Hebrew word with `bw_search`, for example `.agaph*` in BNM.
2. Search the English word in her writings with `egw_search`, or count it by decade with `egw_count`.
3. Check what the English word meant in her day with `egw_define`.

### Topic study

1. Look up the subject in the Topical Index with `egw_topic`.
2. Read the key entries with `egw_get`, noting the Bible texts she cites.
3. Read those texts in the original languages in BibleWorks with `bw_goto` or `bw_search`.

### Checking a quotation

1. Get the exact wording with `egw_get` and read its setting with `egw_context`.
2. Compare the Bible text she quotes with the KJV and other versions in BibleWorks, to see which translation her wording follows.

BibleWorks also has 11 Spanish Bibles, such as r60 (Reina-Valera 1960). The EGW index is English only.

## Tips and gotchas

- **Only Ellen White by default.** Every search covers library EGW unless you set `library`. To include the pioneers, the biography and the rest, use `all`.
- **Editorial text is left out.** Prefaces, forewords and compilers’ notes are skipped unless you set `include_editorial`.
- **Year filters use the publication year.** A book compiled after her death carries the compilation’s year, not the year she first wrote the material. *Last Day Events* (1992) counts as 1992. To date her own words, search periodicals and manuscript releases, or sort chronologically.
- **Compilations repeat earlier material.** The same paragraph can appear in an original source and in several later compilations. Prefer the earliest source when you cite.
- **Some editions adapt the wording.** *Christ Triumphant* (CTr, 1999) is marked Gender Neutral. Check its wording against the original source before quoting it. egw2-research labels these books, and the adaptations and condensations, in brackets after their title.
- **egw\_read needs a heading as printed.** A heading search for “Investigative Judgment” in GC found nothing. List the headings first with `egw_outline` and `contains`, or start from a reference or sequence number.
- **Ye Shall Receive Power is one book, YRP.** Each reading’s heading starts with its month (“January — A Burning Fire”), so `egw_outline` on YRP with `contains` “January” lists all 31 January readings.
- **Results come in pages.** When a reply says “More results: call again with offset=N,” ask for the next page.
- **Counts are paragraphs.** egw\_count counts matching paragraphs, not every use of a word.
- **Index entries come from the printed index.** A few carry raw marks such as `???` or brackets. Read the page with egw\_get before relying on one.
- **The source is the 2008 CD-ROM.** Works first published after 2008 are not in the index. Use egw2-research for those.
- **Rebuilding the index.** egw\_about shows the build date and the source files. If the index is rebuilt, check it again.
