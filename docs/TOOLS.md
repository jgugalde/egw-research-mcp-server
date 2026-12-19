# Tool reference

All tools are read-only. The index holds three libraries:

| `library` | Contents | Reference form |
|---|---|---|
| `EGW` (default) | Ellen G. White's Complete Published Writings | `{DA 123.2}`, `{RH, November 21, 1907 par. 1}` |
| `APL` | Words of the Adventist Pioneers | `{1865 JNA, CRBJ 5.1}`, `{July 12, 1894 ATJ, AMS 218.2}` (date, author code, work code, page.paragraph) |
| `HIST` | Historical Reference Works | `{HRSC ¶808}` (work code and paragraph number, since the source has no references) |

Each paragraph is returned with its reference and location. For the pioneers
and historians, the location includes the author:

```
{DA 123.2} — The Desire of Ages (1898) · Chap. 12 - The Temptation
{1865 JNA, CRBJ 5.1} — Andrews, John Nevins · The Commandment to Restore and to Build Jerusalem · Chapter 1: THE SUBJECT STATED
{HRSC ¶808} — D'Aubigne, J.H. Merle · History of the Reformation of the Sixteenth Century · Book 3—... · Chapter 5 — ...
```

A pioneer periodical article is credited to the author in its reference. An
editor shows as, e.g., `Smith, Uriah (editor)`. Editor codes the CD doesn't
name show as the code, e.g. `WAS (editor)`.

A paragraph without its own reference (forewords, compilers' notes, some
front matter, book descriptions in the pioneer library) is shown as
`(no reference)`. Text that is not the library's own referenced text is
tagged `[editorial]` or `[no reference]`. Search, count and Scripture lookups
leave it out unless `include_editorial` is `true`.

Numbers and true/false values may be given as JSON values or as strings
(`5`, `"5"`, `true`, `"true"`).

## Common filters

`egw_search`, `egw_count` and `egw_scripture` accept:

| Parameter | Type | Meaning |
|---|---|---|
| `library` | `EGW` (default), `APL`, `HIST`, `all`, or several comma-separated (`"EGW,APL"`) | Which writings to search. Aliases: `pioneers`, `historical`. If `works` is given without `library`, the works' own libraries are used. |
| `works` | array of codes, or a comma-separated string | Limit to these works, e.g. `["DA","GC","RH"]` or `["ARSH"]`. Codes come from `egw_list_works`. Some codes cover more than one title: `RH`, `GH` and `SW` in Ellen White's periodicals, and `GCB`, `GCDB` and a few others, which exist in both her writings and the pioneers'. |
| `section` | string | Limit to one collection. Ellen White: `BOOKS`, `PERIODICALS`, `PAMPHLETS`, `MANUSCRIPT RELEASES`, `MISCELLANEOUS COLLECTIONS`. Pioneers: `BOOKS`, `PERIODICALS`, `PAMPHLETS`, `LETTERS`, `STUDY GUIDES`, `SERMONS`. Historical: `HISTORICAL WORKS`. |
| `year_from`, `year_to` | integer | For periodicals and dated pioneer references, the date in the reference. Otherwise the work's publication year. Compilations carry their compilation year. Historical works have no year. |
| `include_editorial` | boolean, default `false` | Also include prefaces, forewords and compilers' notes. |

---

## egw_search

Full-text search.

| Parameter | Default | Meaning |
|---|---|---|
| `query` | required | The words to find. |
| `mode` | `all` | `all`: every word must occur. `phrase`: the exact phrase. `any`: at least one word. `near`: the words within `distance` words of each other. `fts`: raw [SQLite FTS5 query syntax](https://www.sqlite.org/fts5.html#full_text_query_syntax). |
| `distance` | 10 | Maximum words apart, for `near`. |
| `sort` | `relevance` | `relevance`, `chronological` (by periodical date or publication year), or `canonical` (book order). |
| `full_text` | `false` | Return whole paragraphs instead of snippets. Matches in snippets are marked «like this». |
| `limit` | 20 | 1 to 100. |
| `offset` | 0 | For paging. |
| *plus the common filters* | | |

Query syntax in `all`, `any` and `near` modes:
- A quoted phrase inside the query is kept as a phrase:
  `judgment "investigative judgment"`.
- A trailing `*` matches a prefix: `sanctif*`.
- Hyphenated and apostrophe words are matched as phrases: `self-denial`,
  `God's`.
- Searching ignores case and accents.

Examples:
```json
{"query": "righteousness by faith", "mode": "phrase"}
{"query": "sanctuary cleansing", "mode": "near", "distance": 5, "works": ["GC", "EW"]}
{"query": "shut door", "year_from": 1844, "year_to": 1851, "sort": "chronological"}
{"query": "shut door", "library": "APL", "year_to": 1851, "sort": "chronological"}
{"query": "righteousness by faith", "mode": "phrase", "library": "all"}
```

## egw_count

Counts matching paragraphs, broken down by work and by collection. When more
than one library is counted, works and collections are labelled with their
library, e.g. `EGW:GC` and `APL:ARSH`.

| Parameter | Default | Meaning |
|---|---|---|
| `query`, `mode`, `distance` | | As in `egw_search`. |
| `by_decade` | `false` | Add a breakdown by decade. |
| `limit` | 40 | How many works to list. |
| *plus the common filters* | | |

## egw_get

Returns the exact text for one or more references. Use it to verify a
quotation before citing it.

| Parameter | Meaning |
|---|---|
| `refs` | One reference, several separated by `;`, or an array. |

Accepted forms:

| Form | Example |
|---|---|
| One paragraph | `DA 123.2`, `{DA 123.2}`, `da 123.2`, `DA 123:2` |
| Paragraph range | `DA 123.2-4` |
| Whole page | `DA 123` |
| Page range | `DA 123-125` |
| Range across pages | `DA 123.2-124.1` |
| Roman or lettered front-matter pages | `CTBH v.1`, `GC88 a.1` |
| Periodical paragraph | `RH, November 21, 1907 par. 3`, `RH, Nov. 21, 1907, par 3`, `RH 1907-11-21 par 3` |
| Periodical paragraph range | `RH, Nov 21, 1907 par 2-5` |
| Whole periodical article | `RH Nov 21 1907` |
| Multi-word periodical code | `AU Gleaner, February 1, 1905 par. 1` |
| Pioneer reference as printed | `1865 JNA, CRBJ 5.1`, `{July 12, 1894 ATJ, AMS 218.2}` |
| Pioneer reference, short form | `CRBJ 5.1`, `CRBJ 7.1-2`, `CRBJ 5`. A periodical page such as `ARSH 59.19` can match several issues. |
| Historical work paragraph | `HRSC ¶808`, `HRSC 808`, `HRSC 808-812` |

Book codes are matched exactly first, then ignoring case. A few references
occur twice in the source itself (e.g. `{6T 414.3}`, or several articles in
one issue that each have a `par. 1`). In that case every distinct paragraph
is returned.

## egw_context

| Parameter | Default | Meaning |
|---|---|---|
| `ref` | required | Any single reference accepted by `egw_get`. |
| `before`, `after` | 3 | Paragraphs on each side, up to 40. |

The paragraph asked for is marked with `▶`.

## egw_read

Reads a work in order, with chapter (`##`) and subheading (`###`) markers.

| Parameter | Default | Meaning |
|---|---|---|
| `work` | required | Work code, e.g. `SC`, `DA`, `RH`. |
| `heading` | | Start at the first heading or subheading containing this text. |
| `from_ref` | | Start at this reference. |
| `start` | 1 | Start at this paragraph number. |
| `count` | 25 | Paragraphs to return, at most 80. |

The result ends with the `start` value to continue from, or with `(end of work)`.

## egw_outline

Lists the chapters of a book, or the articles of a periodical, with the
reference each one starts at.

| Parameter | Default | Meaning |
|---|---|---|
| `work` | required | Work code. |
| `year` | | Periodicals: only articles from this year. |
| `contains` | | Only headings containing this text. |
| `limit` | 150 | Headings to list. |
| `offset` | 0 | For paging. |

## egw_list_works

Lists works grouped by library and collection. Pioneer works show their year
and author.

| Parameter | Meaning |
|---|---|
| `library` | `EGW`, `APL`, `HIST` or `all` (the default here). |
| `section` | Limit to one collection. |
| `query` | Text in the title, code or author, e.g. `Testimonies`, `Loughborough`. |

## egw_scripture

Finds paragraphs that cite a Bible passage by chapter and verse. It searches
Ellen White's writings by default; set `library` for the pioneers or the
historians.

| Parameter | Default | Meaning |
|---|---|---|
| `reference` | required | `John 3:16`, `Jn 3:16`, `1 John 4:8`, `I John 4:8`, `1John 4:8`, `Ps 23`, `Song of Solomon 2:4`, `Rev 14:6-12`, `Daniel 8` (a whole chapter). |
| `sort` | `books_first` | `books_first` or `chronological`. |
| `full_text` | `true` | Whole paragraphs, or only their references. |
| `limit` | 25 | 1 to 100. |
| `offset` | 0 | For paging. |
| *plus the common filters* | | including `library` |

A verse range matches any citation that overlaps it. An abbreviation that
could mean more than one book (`Phi` for Philippians or Philemon) returns an
error naming the candidates. Only citations written with chapter and verse
(`Isaiah 58:13, 14`) are indexed. A quotation with no citation is not.

## egw_about

Reports the index's build date and source files, with paragraph counts for
each library and collection.
