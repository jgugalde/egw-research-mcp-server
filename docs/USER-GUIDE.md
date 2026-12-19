# User guide: searching the libraries

This guide shows how to research with the EGW Research connector in Claude.
It covers each library on its own, the indexes, and then all the libraries
together. Every example here was run against the index.

You don't need to type tool calls. Ask Claude in plain words and it picks the
tool and settings. Each example below shows:

- **Ask:** something you can type to Claude.
- **Call:** the tool call Claude makes. Use it to check what was searched, or
  to ask for a precise setting ("use phrase mode", "only 1888 to 1890").
- **Result:** a shortened sample of the output.

For every parameter, see [TOOLS.md](TOOLS.md).

---

## 1. The libraries

| Library | Name to use | What it holds | How a paragraph is cited |
|---|---|---|---|
| Ellen G. White writings | `EGW` (the default) | 408 works: books, periodical articles, manuscript releases, pamphlets, compilations | `{DA 123.2}`, `{RH, March 25, 1890 par. 8}` |
| EGW Biography | `BIO` (or say "biography") | A. L. White's 6 volumes, *Woman of Vision*, *Ellen G. White in Europe*, the *Life Sketches* manuscript | `{3BIO 415.5}` |
| Ellen G. White Reference Works | `REF` (or "reference works") | 16 books about her ministry: *Messenger of the Lord*, *Ellen G. White and Her Critics*, *A Prophet Among You* … | `{MOL ¶1133}`, shown with its printed page |
| White Estate Research Documents | `DOC` (or "documents") | 110 papers: *101 Questions on the Sanctuary*, *The "Shut Door" Documents*, the 1907 Kellogg interview, tithe, 1888 … | `{SDD ¶229}`, with page |
| Stories about Ellen G. White | `STOR` (or "stories") | 8 books: *Stories of My Grandmother*, *His Messenger*, *Angel Over Her Tent* … | `{SMG ¶40}`, with page |
| Words of the Adventist Pioneers | `APL` (or "pioneers") | 399 works by J. White, Bates, Andrews, U. Smith, Miller, Himes, Litch, Jones, Waggoner, Prescott and others, including the *Review and Herald*, *Signs of the Times*, *Present Truth* and *General Conference Bulletins* | `{1865 JNA, CRBJ 6.5}` = year, author code, work code, page.paragraph |
| Historical Reference Works | `HIST` (or "historical works") | 5 works (see section 4) | `{HRSC ¶3894}` = work code and paragraph number |

Besides the libraries there are four **indexes and reference works**, each
with a tool of its own (section 6): the Topical Index, the Scripture Index,
the Bibliography and Webster's 1828 dictionary.

**The one rule to remember:** if you don't name a library, Claude searches
**Ellen White only**. To include the others, say so: "in the biography", "in
the pioneers", "in the research documents", "in all the libraries".

The one exception: if you name specific works, Claude searches the libraries
those works belong to. "Compare GC with D'Aubigné" searches both.

### The twelve tools at a glance

| Tool | Use it to… |
|---|---|
| `egw_search` | Find paragraphs by words or phrases |
| `egw_count` | See how often something occurs, by work, collection and decade |
| `egw_scripture` | Find where a Bible passage is discussed (with the Scripture Index) |
| `egw_get` | Get the exact text of a reference, to quote it |
| `egw_context` | Read the paragraphs around a reference |
| `egw_read` | Read a chapter or article in order |
| `egw_outline` | List the chapters of a book or the articles in a periodical |
| `egw_list_works` | Find work codes, by title or author |
| `egw_topic` | Look up a subject in the Topical Index |
| `egw_bibliography` | Look up when and where one of her works was published |
| `egw_define` | Look up a word in Webster's 1828 dictionary |
| `egw_about` | Check what is in the index and when it was built |

---

## 2. Ellen G. White writings (`EGW`)

This is the default. Ask normally and this is what gets searched.

### Find an exact phrase

**Ask:** *Find where Ellen White uses the phrase "righteousness by faith".*

**Call:**
```json
egw_search {"query": "righteousness by faith", "mode": "phrase"}
```

**Result:**
```
39 paragraphs match "righteousness by faith" (showing 1-20, sorted by relevance).
…
{RH, March 25, 1890 par. 8} — The Review and Herald · March 25, 1890 Open the Heart to Light.
   … our churches are dying for the want of teaching on the subject of «righteousness by faith» in Christ …
```

Without `"mode": "phrase"` the words can be anywhere in the paragraph, which
finds far more. Matches in snippets are marked «like this».

### Choose how words must match

| You want | Ask | Setting |
|---|---|---|
| Every word, anywhere in the paragraph | "…paragraphs with *sanctuary* and *cleansing*" | `mode: all` (default) |
| The exact phrase | "…the phrase *latter rain*" | `mode: phrase` |
| Any of the words | "…*Sunday law* or *Sunday legislation*" | `mode: any` |
| Words close together | "…*sanctuary* within 5 words of *cleansing*" | `mode: near`, `distance: 5` |
| Word beginnings | "…anything starting with *sanctif*" | `query: "sanctif*"` |

### Narrow to books, periodicals, years or particular works

**Ask:** *What did she write about the shut door between 1844 and 1851, in date order?*

```json
egw_search {"query": "shut door", "year_from": 1844, "year_to": 1851, "sort": "chronological"}
```

**Ask:** *Search only The Great Controversy and Early Writings for the sanctuary and its cleansing.*

```json
egw_search {"query": "sanctuary cleansing", "mode": "near", "distance": 5, "works": ["GC", "EW"]}
```

**Ask:** *Only her Review and Herald articles from 1888 to 1892 on justification.*

```json
egw_search {"query": "justification", "works": ["RH"], "year_from": 1888, "year_to": 1892, "sort": "chronological"}
```

Collections you can name: `BOOKS`, `PERIODICALS`, `PAMPHLETS`,
`MANUSCRIPT RELEASES`, `MISCELLANEOUS COLLECTIONS`.

> **About years.** Periodical articles carry their own date. Books carry their
> publication year. Compilations (e.g. *Selected Messages*, *Manuscript
> Releases*) carry the year they were **compiled**, not the year she wrote the
> passage. For "what she wrote in 1890", periodicals are the reliable guide.

### Bible verses she comments on

**Ask:** *Where does Ellen White comment on Daniel 8:14?*

```json
egw_scripture {"reference": "Daniel 8:14"}
```

**Result:**
```
Scripture Index (Ellen G. White Estate, 4 vols.): where Ellen White comments on this passage, by page. …
  Daniel (whole book): PM 313
  Daniel 8 (whole chapter): PK 547
  Daniel 8:13, 14: PK 554
  Daniel 8:14: CW 29-30; Ev 222-3; EW 42-3, 54-6, … GC 324-9, 351-3, 398-400, … 1T 52, 58; 5T 575; …

49 paragraphs cite Daniel 8:14 (showing 1-25).
{CET 49.2} — Christian Experience and Teachings of Ellen G. White (1922) · AN ERROR IN RECKONING
…
```

The answer has two parts:
- **The Scripture Index**, the White Estate's four-volume index: every page
  where she comments on the passage, even where she doesn't quote it. Ask
  Claude to fetch any of those pages ("show me PK 554"). `GC 324-9` means
  pages 324–329.
- **The paragraphs that cite it** by chapter and verse in the text.

The reference can be a verse (`John 3:16`), a range (`Rev 14:6-12`) or a whole
chapter (`Daniel 8`). Add `"sort": "chronological"` for date order, or
`"index": false` for the citing paragraphs only.

### Check a quotation and read it in context

**Ask:** *Give me the exact text of RH March 25, 1890 paragraph 8, and the paragraphs around it.*

```json
egw_get     {"refs": "RH, March 25, 1890 par. 8"}
egw_context {"ref": "RH, March 25, 1890 par. 8", "before": 2, "after": 2}
```

`egw_get` takes many forms: `DA 123.2`, `DA 123.2-4`, `DA 123` (the whole page),
`DA 123-125`, `RH Nov 21 1907` (the whole article). Separate several with `;`.

### Read a chapter

**Ask:** *Read me the chapter "Luther Before the Diet" from The Great Controversy.*

```json
egw_outline {"work": "GC", "contains": "Luther"}
egw_read    {"work": "GC", "heading": "Luther Before the Diet", "count": 40}
```

### How often, and when

**Ask:** *How often does she use "latter rain", by decade?*

```json
egw_count {"query": "latter rain", "mode": "phrase", "by_decade": true}
```

---

## 3. Words of the Adventist Pioneers (`APL`)

Add "in the pioneers" (or "pioneer writings") to any request.

### Find authors and their works

**Ask:** *What works by Joseph Bates are in the pioneer library?*

```json
egw_list_works {"library": "APL", "query": "Bates"}
```

**Result:**
```
AJB - The Autobiography of Elder Joseph Bates … (1868) — Bates, Joseph  [711 paragraphs]
BP1 - [Bates' Pamphlet #1] The Opening Heavens … (1846) — Bates, Joseph  [63 paragraphs]
SLG - A Seal of the Living God … (1849) — Bates, Joseph  [279 paragraphs]
…
```

The query matches the title, the code or the author's name. Use the codes it
returns in `works`.

### Search one period

Pioneer references carry their own dates, so date filters are precise here.
Many periodical issues are dated to the day.

**Ask:** *In the pioneers, what was said about the shut door up to 1851, earliest first?*

```json
egw_search {"query": "shut door", "library": "APL", "year_to": 1851, "sort": "chronological"}
```

**Result:**
```
357 paragraphs match "shut" AND "door" (showing 1-20, sorted by chronological).
1. {1833 WiM, ESH 53.3} — Miller, William · Evidences from Scripture and History of the Second Coming …
2. {1838 JoL, PSC 159.1} — Litch, Josiah · The Probability of the Second Coming of Christ …
…
```

Add `"mode": "phrase"` to find "shut door" only as a phrase.

### Search one author or one periodical

**Ask:** *Search J. N. Andrews's book on the commandment to restore Jerusalem for "Cyrus".*

```json
egw_search {"query": "Cyrus", "works": ["CRBJ"]}
```

**Ask:** *What did the Review and Herald say about the 2300 days in the 1850s?*

```json
egw_search {"query": "2300 days", "mode": "phrase", "works": ["ARSH"], "year_from": 1850, "year_to": 1859, "sort": "chronological"}
```

Pioneer collections you can name: `BOOKS`, `PERIODICALS`, `PAMPHLETS`,
`LETTERS`, `STUDY GUIDES`, `SERMONS`.

### Who wrote it

Every pioneer paragraph shows its author:

```
{1865 JNA, CRBJ 6.5} — Andrews, John Nevins · The Commandment to Restore and to Build Jerusalem · …
{June 25, 1857 UrSe, ARSH 59.19} — Smith, Uriah (editor) · The Advent Review and Sabbath Herald · ITS RISE
```

"(editor)" means the article ran under the editor's name in the reference,
not under a named writer.

### Getting a pioneer reference

Give the reference **as printed**, with its date and author code:

```json
egw_get {"refs": "1865 JNA, CRBJ 6.5"}
egw_get {"refs": "April 7, 1851 JWe, ARSH 59.19"}
```

The short form (`CRBJ 6.5`) works for books. For periodicals, use the full
form. `ARSH 59.19` alone matches paragraph 59.19 in **every** issue of the
*Review* (over a dozen paragraphs).

### Bible verses the pioneers cite

**Ask:** *Which pioneer paragraphs cite Daniel 8:14, in date order?*

```json
egw_scripture {"reference": "Daniel 8:14", "library": "APL", "sort": "chronological", "full_text": false}
```

`"full_text": false` returns only the references, a quick list to scan before
reading.

---

## 4. Historical Reference Works (`HIST`)

Add "in the historical works" (or "the historians") to a request.

| Code | Work | Author | Paragraphs |
|---|---|---|---:|
| `HRSC` | History of the Reformation of the Sixteenth Century | J. H. Merle D'Aubigné | 6,158 |
| `HIPR` | History of Protestantism | James A. Wylie | 7,466 |
| `BHOT` | The Bible History, Old Testament | Alfred Edersheim | 5,399 |
| `FBM` | Fox's Book of Martyrs | John Foxe | 2,038 |
| `LUGA` | Luther on Galatians | Martin Luther | 1,224 |

### Search them

**Ask:** *Find "Diet of Worms" in the historical works.*

```json
egw_search {"query": "Diet of Worms", "mode": "phrase", "library": "HIST"}
```

**Result:**
```
28 paragraphs match "Diet of Worms" (showing 1-20, sorted by relevance).
1. {HRSC ¶3894} — D'Aubigne, J.H. Merle · History of the Reformation of the Sixteenth Century · Book 13—The Protest and the Conference 1526-1529 · …
2. {HIPR ¶1257} — Wylie, James A. · History of Protestantism · Book 6: From the Leipsic Disputation to the Diet at Worms, 1521 · …
…
```

**Ask:** *What does Luther say about justification by faith alone in Galatians?*

```json
egw_search {"query": "justification faith alone", "works": ["LUGA"]}
```

### Browse by book and chapter

**Ask:** *Which part of D'Aubigné covers Worms? Read me its opening.*

```json
egw_outline {"work": "HRSC", "contains": "Worms"}
egw_read    {"work": "HRSC", "heading": "Book 7", "count": 25}
```

**Result:**
```
Book 7—The Diet of Worms 1521, January to May  — 297 paras, starts {HRSC ¶1718}
```

### Citing them

These works have no printed page references on the CD, so the index numbers
their paragraphs: `{HRSC ¶3894}` is D'Aubigné's paragraph 3894. The numbers
are reliable for finding the paragraph again here (`egw_get {"refs": "HRSC ¶3894"}`
or `"HRSC 3894"`), but they are **not page numbers** in any printed edition.
In a footnote, give the author, title, book and chapter shown with the
paragraph.

> **No years.** The historical works have no dates in the index, so a year
> filter (`year_from` / `year_to`) leaves them out. Don't add years when you
> want them included.

---

## 5. Biography, reference works, research documents and stories

These four libraries are about Ellen White: her life, her ministry, and
questions people have raised about it. Name the library in your request.

### The biography (`BIO`)

**Ask:** *What does the biography say about Minneapolis 1888?*

```json
egw_search {"query": "Minneapolis 1888", "library": "BIO"}
```

**Result:**
```
26 paragraphs match "Minneapolis" AND "1888" (showing 1-20, sorted by relevance).
1. {3BIO 415.5} — White, Arthur L. · Ellen G. White Volume 3 The Lonely Years 1876-1891 (1984) · A Personal and Frail Experience
2. {WV 247.4} — White, Arthur L. · Ellen White: Woman of Vision · What Happened In Minneapolis
…
```

The biography has printed references like her writings (`{3BIO 415.5}`), so
`egw_get`, `egw_context` and `egw_read` work the same way. The volumes are
`1BIO`–`6BIO`; *Woman of Vision* is `WV`, *Ellen G. White in Europe* `EGWE`.
*Life Sketches* and *Christian Experience and Teachings* are in her writings
(`LS`, `CET`), not here.

### Reference works (`REF`)

**Ask:** *Which reference works are there?*

```json
egw_list_works {"library": "REF"}
```

**Result:**
```
AGOL - A Gift of Light (1983) — Coon, Roger W.
APAY - A Prophet Among You (1955) — Jemison, T. Housel
EGWHC - Ellen G. White and Her Critics (1951) — Nichol, Francis D.
MOL - Messenger of the Lord (1998) — Douglass, Herbert E.
…
```

**Ask:** *What do the reference works say about Hazen Foss?*

```json
egw_search {"query": "Hazen Foss", "mode": "phrase", "library": "REF"}
```

### Research documents (`DOC`)

**Ask:** *Search the White Estate documents for "shut door".*

```json
egw_search {"query": "shut door", "mode": "phrase", "library": "DOC"}
```

**Result:**
```
267 paragraphs match "shut door" …
{SDD ¶229} — The "Shut Door" Documents · Chapter 43—December 16, 1849 · The Shut Door Explained · p. 30
…
```

Find a document by title: *"Is there a document about the Kellogg
interview?"* runs `egw_list_works {"library": "DOC", "query": "Kellogg"}`.

### Stories (`STOR`)

**Ask:** *Find stories about Ellen White and the train that was uncoupled.*

```json
egw_search {"query": "train uncoupled", "library": "STOR"}
```

### Citing these works

The biography is cited by its printed references. The reference works,
documents and stories have none, so each paragraph is numbered within its
work (`{MOL ¶1133}`), and the location shows the **printed page** it starts
on (`p. 145`). In a footnote, give the author, title and page. You can also
fetch a whole printed page:

```json
egw_get {"refs": "MOL 145"}
```

The page comes from the page numbers in the text. At the start of a chapter
it can be one page late, so check it against the book before you publish.

---

## 6. The indexes: topics, Scripture, bibliography, dictionary

### Topical Index (`egw_topic`)

The *Comprehensive Index to the Writings of Ellen G. White* lists, for each
subject, every place she treats it.

**Ask:** *Look up "Sabbath" in the Topical Index: the entries about it as a sign.*

```json
egw_topic {"topic": "Sabbath", "contains": "sign"}
```

**Result:**
```
# Sabbath — 16 entries containing 'sign' (showing 1-16)
  19. God's sign (token)
  significance of, how Jews had lost — DA 283
  mark (sign) of Roman Church's authority is — Ev 234-5; GC 448; SR 383
  19. God's sign (token) — TM 131-41
  …
```

- Leave out `contains` to see the whole topic in order ("Sabbath" has 1,293
  entries; ask Claude to page through them).
- A partial name lists the topics that match: `"topic": "Sanct"`.
- To find a phrase anywhere in the index, use `search`:
  `egw_topic {"search": "latter rain", "mode": "phrase"}` returns
  `Topic › entry — references` lines.
- The references are to pages. Pass them to `egw_get` as written:
  `egw_get {"refs": "Ev 234-5; GC 448"}`.

### Scripture Index (in `egw_scripture`)

Shown at the top of every `egw_scripture` answer that includes Ellen White's
writings (section 2). It needs no separate request.

### Bibliography (`egw_bibliography`)

**Ask:** *When was Steps to Christ first published?*

```json
egw_bibliography {"query": "Steps to Christ"}
```

**Result:**
```
# BOOKS
Steps to Christ.  1892. Mountain View, CA: Pacific Press Publishing Association, 1956. 134 pp.  [SC]

# TITLES NOT INCLUDED
Can We Know God?  From Steps to Christ.
Happiness Digest.  See Steps to Christ.
…
```

The year after the title is the first publication; the publisher and year
after it are the edition on the CD. The last section lists books made from
her books under other titles.

### Webster's 1828 dictionary (`egw_define`)

Many words have changed meaning since the 1800s. Webster's 1828 dictionary
gives the meanings she and the pioneers knew.

**Ask:** *What did "prevent" mean in 1828?*

```json
egw_define {"word": "prevent"}
```

**Result:**
```
PREVENT, v.t.
[L. proevenio, supra.]
1. To go before; to precede.
I prevented the dawning of the morning, and cried. Psalm 119:147.
…
6. To hinder; to obstruct; …
```

Use `search` to find a word by its meaning: `egw_define {"search": "seventh day rest"}`.

---

## 7. Searching all the libraries together

Say "in all the libraries", "everywhere", or name the ones you want
("Ellen White and the biography").

| Ask for | Setting |
|---|---|
| Everything | `"library": "all"` |
| Ellen White and her biography | `"library": "EGW,BIO"` |
| Everything about her (biography, reference works, documents, stories) | `"library": "BIO,REF,DOC,STOR"` |
| Ellen White and the pioneers | `"library": "EGW,APL"` |
| Ellen White and the historians | `"library": "EGW,HIST"` |
| Pioneers and historians | `"library": "APL,HIST"` |

Results from every library are ranked in one list. Each one shows its author
and work, so you can tell them apart.

### Start with a count

A count across libraries shows where a topic lives before you read anything.
Each work is labelled with its library.

**Ask:** *How often is "righteousness by faith" used in all the libraries, by decade?*

```json
egw_count {"query": "righteousness by faith", "mode": "phrase", "library": "all", "by_decade": true}
```

**Result:**
```
374 matching paragraphs in 62 works for "righteousness by faith".
By collection: APL PERIODICALS 218, APL BOOKS 109, EGW BOOKS 19, EGW MANUSCRIPT RELEASES 9, EGW PERIODICALS 8, …, HIST HISTORICAL WORKS 3, …
   60  APL:GCDB - General Conference Daily Bulletin
   49  APL:ARSH - The Advent Review and Sabbath Herald
   42  APL:PTUK - The Present Truth
…
By decade (periodical date, else the work's publication year): 1840s 1, 1850s 5, … 1890s 161, 1900s 61, …
```

The 1890s spike after Minneapolis (1888) shows up at once.

**Ask:** *Compare how Ellen White and the pioneers used "investigative judgment".*

```json
egw_count {"query": "investigative judgment", "mode": "phrase", "library": "EGW,APL"}
```

```
247 matching paragraphs in 70 works for "investigative judgment".
By collection: APL BOOKS 136, EGW BOOKS 45, APL PERIODICALS 32, EGW PERIODICALS 13, …
```

### Trace an idea through time

**Ask:** *Show me, in date order, how the shut door was discussed by Ellen White and the pioneers before 1852.*

```json
egw_search {"query": "shut door", "mode": "phrase", "library": "EGW,APL", "year_to": 1851, "sort": "chronological", "limit": 50}
```

Use `offset` to page on (`"offset": 50`), or ask Claude to "keep going".

### One verse across every library

**Ask:** *Who cites Daniel 8:14, across all the libraries? Just the references.*

```json
egw_scripture {"reference": "Daniel 8:14", "library": "all", "full_text": false, "sort": "chronological"}
```

Because Ellen White's writings are included, the Scripture Index comes
first.

**Ask:** *Where does "Minneapolis" come up, across everything?*

```json
egw_count {"query": "Minneapolis", "library": "all"}
```

**Result:**
```
1135 matching paragraphs in 92 works for "Minneapolis".
By collection: APL PERIODICALS 313, EGW MISCELLANEOUS COLLECTIONS 237, APL BOOKS 207, EGW MANUSCRIPT RELEASES 134, BIO BIOGRAPHY 91, DOC RESEARCH DOCUMENTS 69, REF REFERENCE WORKS 34, …
  216  EGW:1888 - The Ellen G. White 1888 Materials (1987)
  214  APL:GCB - General Conference Bulletin
  139  APL:MMM - Manuscripts and Memories of Minneapolis …
   55  BIO:3BIO - Ellen G. White Volume 3 The Lonely Years 1876-1891 (1984)
   28  REF:MOL - Messenger of the Lord
…
```

### Ellen White beside her historical sources

Name the works and both libraries are searched. You don't need `library`.

**Ask:** *Put The Great Controversy's account of Luther at Worms beside D'Aubigné's.*

```json
egw_search {"query": "Luther Worms emperor", "works": ["GC", "HRSC"]}
```

**Result:**
```
33 paragraphs match "Luther" AND "Worms" AND "emperor" (showing 1-20, sorted by relevance).
1. {HRSC ¶1989} — D'Aubigne, J.H. Merle · … Book 7—The Diet of Worms 1521, January to May · Chapter 11 — The Conflict at Worms …
2. {HRSC ¶1867} — D'Aubigne, J.H. Merle · … Chapter 7 — Departure for the Diet of Worms …
3. {GC 150.4} — The Great Controversy (1911) · Chap. 8 - Luther Before the Diet
4. {GC 146.2} — The Great Controversy (1911) · Chap. 8 - Luther Before the Diet
…
```

Then use `egw_context` on any pair to read them side by side.

> **Phrase versus words.** `"Diet of Worms"` as a phrase finds 28 paragraphs in
> the historians but only one in Ellen White. She usually writes "the Diet at
> Worms" or "the diet". When one library seems silent, retry in the default
> `all` mode (every word, any order) before concluding.

---

## 8. Research recipes

**Study a doctrine from the ground up**
1. `egw_count` with `library: "all"` and `by_decade: true`: where and when the topic appears.
2. `egw_search` with `library: "APL"`, `sort: "chronological"`: how the pioneers first stated it.
3. `egw_search` (Ellen White) on the same terms: her statements.
4. `egw_scripture` on the key text with `library: "all"`: the Bible basis each used.
5. `egw_get` on every quotation you'll use, then `egw_context` to be sure it isn't taken out of context.

**Start a topic from the index**
1. `egw_topic` with the subject: her own index of where she treats it.
2. `egw_get` the pages of the entries that fit your question.
3. `egw_search` for the same subject, to catch what the index groups
   differently.

**Understand a statement in its setting**
1. `egw_get` the statement and note its date.
2. `egw_search` the biography (`BIO`) for that year and place, for what was
   happening at the time.
3. `egw_search` the research documents (`DOC`) for a paper on the question.
4. `egw_define` any word whose meaning may have shifted since.

**Prepare a sermon quotation**
1. Search Ellen White in `phrase` mode for the line you remember.
2. `egw_get` the reference for the exact wording.
3. `egw_context` with 3 paragraphs either side.
4. Cite as `{reference}`. Claude copies the reference exactly.

**Find what a pioneer wrote in a given year**
1. `egw_list_works` with the author's name to get codes.
2. `egw_search` with `library: "APL"`, `year_from` and `year_to` set to that year.
3. `egw_outline` on a periodical with `year` to list that year's articles.

**Check a historical claim**
1. `egw_search` in `HIST` for the event.
2. `egw_read` the chapter in D'Aubigné or Wylie.
3. Compare with Ellen White using `works: ["GC", "HRSC"]` (or `HIPR`).

**Follow one of her citations to D'Aubigné**
*The Great Controversy* cites him by book and chapter, e.g. `--D'Aubigne, b. 6, ch. 11.`
1. `egw_outline {"work": "HRSC", "contains": "Book 6"}`: where Book 6 starts.
2. `egw_read {"work": "HRSC", "from_ref": "<that ¶>"}`: read on to Chapter 11,
   or search within HRSC for a phrase from her quotation.

---

## 9. Tips and pitfalls

- **Default is Ellen White only.** If a biography, document, pioneer or
  historian you expected is missing, check that the library was named.
- **Editorial matter is left out.** Prefaces, forewords and compilers' notes
  are skipped unless you ask to "include editorial matter"
  (`include_editorial: true`).
- **Some codes exist in two libraries.** `GCB` and `GCDB` (General Conference
  bulletins) are in both Ellen White's writings and the pioneers'. Add
  `library` to pick one.
- **Undated items come last** in date order. Some pioneer pamphlets are dated
  `ND` (no date), and most research documents have no year.
- **Years of the reference works and stories** are the copyright year of the
  edition on the CD (2000 for the stories), not the first edition's.
- **Accents and case are ignored.** `D'Aubigne` finds `D'Aubigné`. `God's` and
  `self-denial` are matched as written.
- **Snippets or whole paragraphs.** Search returns snippets; ask for "full
  paragraphs" (`full_text: true`) or use `egw_get` for the complete text.
- **More results.** Searches return 20 at a time (up to 100 with `limit`). Ask
  Claude to continue, or set `offset`.
- **Check the index.** "What's in the EGW index?" runs `egw_about`: library
  sizes and the build date.
