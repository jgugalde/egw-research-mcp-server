# egw-research-mcp-server

A local [Model Context Protocol](https://modelcontextprotocol.io) (MCP) server
that lets Claude, or any MCP client, search, read and quote three libraries
from your own copy of the **EGW Research 2008** CD-ROM (Folio Views edition,
Ellen G. White Estate):

- **Ellen G. White's Complete Published Writings:** books, periodicals,
  pamphlets, Manuscript Releases.
- **Words of the Adventist Pioneers:** books, pamphlets and periodical articles
  by James White, Joseph Bates, J. N. Andrews, Uriah Smith, A. T. Jones,
  E. J. Waggoner, J. N. Loughborough, William Miller, Joshua V. Himes and
  others, including the *Review and Herald*, *Present Truth*, *Signs of the
  Times* and *General Conference Bulletins*. This library is optional.
- **Historical Reference Works:** D'Aubigné, Edersheim, Foxe, Luther and
  Wylie. This library is optional.

The program has no API of its own, so this project works from a one-time text
export of each library. `build_index.py` turns the exports into one fast SQLite
full-text index, and `server.py` serves it to Claude as nine research tools.
Searches cover Ellen White's writings unless you ask for another library or
for all of them. It runs entirely on your computer and needs nothing beyond
the standard Python library.

> **No text from the CD-ROM is included in this repository.** You build the
> index from your own licensed copy of EGW Research 2008. See
> [Copyright](#copyright).

## What it can do

| Tool | Purpose |
|---|---|
| `egw_search` | Full-text search: all words, exact phrase, any word, words near each other, or raw FTS5 syntax. Filter by library, work, collection or year; sort by relevance, date or book order. |
| `egw_count` | How often a word or phrase occurs, broken down by work, collection and decade. Compare Ellen White with the pioneers. |
| `egw_get` | Exact text by reference: `DA 123.2`, `DA 123.2-4`, `DA 123`, `DA 123.2-124.1`, `RH, November 21, 1907 par. 3`, `RH Nov 21 1907`; pioneers `1865 JNA, CRBJ 5.1` or `CRBJ 5.1`; historical works `HRSC ¶808`. |
| `egw_context` | The paragraphs before and after a reference. |
| `egw_read` | Read a work in order from a chapter or article heading, a reference, or a paragraph number. |
| `egw_outline` | Chapters of a book, or articles of a periodical (paged, filterable by year or text). |
| `egw_list_works` | Works and their reference codes, by library, with authors and years for the pioneers. |
| `egw_scripture` | Paragraphs that cite a Bible passage: `John 3:16`, `Jn 3:16`, `1 John 4:8`, `Rev 14:6-12`, `Daniel 8`. |
| `egw_about` | What the index contains. |

Every paragraph comes back with its reference as printed and where it sits:
author (for the pioneers and historians) · work · chapter or article ·
subheading. For example:

```
{DA 123.2} — The Desire of Ages (1898) · Chap. 12 - The Temptation
{1865 JNA, CRBJ 5.1} — Andrews, John Nevins · The Commandment to Restore and to Build Jerusalem · Chapter 1: ...
{HRSC ¶808} — D'Aubigne, J.H. Merle · History of the Reformation ... · Book 3—The Indulgences and the Theses ...
```

New to the connector? [docs/USER-GUIDE.md](docs/USER-GUIDE.md) shows how to
search each library on its own and all three together, with tested examples.
Full parameters are in [docs/TOOLS.md](docs/TOOLS.md).

### Coverage (Comprehensive Research Edition 2008)

| Library | Works | Paragraphs | With references |
|---|---:|---:|---:|
| Ellen G. White writings (`EGW`) | 408 | 256,826 | 250,279 |
| Words of the Adventist Pioneers (`APL`) | 399 | 542,456 | 536,602 |
| Historical Reference Works (`HIST`) | 5 | 22,285 | cited by ¶ number |
| **Total** | **812** | **821,567** | |

- **Ellen White:** 138 books, 64 periodicals, 27 Manuscript Releases volumes,
  12 miscellaneous collections and 167 pamphlets.
- **Pioneers:** 243 books, 106 pamphlets, 39 periodicals, 6 letters, 4 study
  guides and 1 sermon, by 62 authors and editors.
- **References:** the index keeps all but 2 of Ellen White's references (both
  malformed in the source), and 536,602 of the pioneers' 536,712. Most of the
  110 missing ones are malformed in the source, for example with no paragraph
  number.
- **Historical Reference Works** have no printed references, so each paragraph
  is cited by work code and paragraph number.
- **Bible citations:** 99,115 are indexed, 32,309 of them Ellen White's.

## Requirements

- **The EGW Research 2008 CD-ROM** (Folio Views edition, Ellen G. White
  Estate), installed on a Windows PC. You need it to make the exports. This
  project was built and tested with the *Comprehensive Research Edition 2008*.
  Other 2008 editions should work but contain fewer works; see
  [Other editions](#other-editions).
- **Python 3.9 or later**, from [python.org](https://www.python.org/downloads/).
  The standard installers include the SQLite full-text search (FTS5) this
  project needs. Nothing else needs to be installed.
- **An MCP client.** These instructions use the Claude desktop app.

## Setup

These steps use Windows, where EGW Research 2008 runs. Commands are typed in a
**Command Prompt opened in the project folder**: in File Explorer, open the
`egw-research-mcp-server` folder, click the address bar, type `cmd` and
press Enter.

### 1. Install EGW Research 2008

Install it from the CD-ROM as usual. It installs to `C:\Estate\Research 2008`
by default. Start it once and make sure the main menu opens. It shows
"Ellen G. White Writings" with buttons such as *EGW Writings* and
*KJV Bible*.

### 2. Get this project

Either run `git clone https://github.com/<you>/egw-research-mcp-server.git`,
or on GitHub use **Code → Download ZIP** and unzip it. For example, unzip it
to `C:\Users\<you>\Projects\egw-research-mcp-server`.

### 3. Install Python

Install Python 3.9 or later from python.org. On the installer's first screen,
tick **"Add python.exe to PATH"**. Then check it in the Command Prompt:

```
python --version
python -c "import sqlite3; sqlite3.connect(':memory:').execute('create virtual table t using fts5(x)'); print('FTS5 OK')"
```

If `python` is not found, type `py` instead of `python` in all the commands
below. The Python launcher is installed even when PATH is not set.

### 4. Export the writings from EGW Research 2008

This is a one-time step of a few minutes for each library. For each infobase,
use **File → Export… → Generic Text (\*.TXT), Export range "Entire
Infobase"**, and save it in this project's `data` folder under these names:

| Infobase (main-menu button) | Save as | Required? |
|---|---|---|
| The Published Ellen G. White Writings (*EGW Writings*) | `data\egw-comp.txt` | yes |
| Words of the Adventist Pioneers | `data\apl-wap.txt` | optional |
| Historical Reference Works (*Historical Works*) | `data\apl-hist.txt` | optional |

Two settings are easy to miss: the dialog opens on another folder, and Export
range starts on "Current View". Step-by-step instructions, with the expected
file sizes, are in **[data/README.md](data/README.md)**.

### 5. Build the index

```
python build_index.py
```

This reads every export it finds in `data\` and writes `egw.sqlite`. With all
three libraries the file is about 910 MB and the build takes about two
minutes. With Ellen White's writings alone, it is about 285 MB and takes about
half a minute. It ends with one summary line per library. For the
Comprehensive Research Edition 2008 these are:

```
APL   works=399 paragraphs=542456 with_ref=536602
EGW   works=408 paragraphs=256826 with_ref=250279
HIST  works=5 paragraphs=22285 with_ref=22285
```

With another edition the numbers will be different. A library far smaller than
expected, such as a few hundred paragraphs, means its export was only the
"Current View": export it again with "Entire Infobase". To choose the files
yourself, run `python build_index.py EXPORT.txt [EXPORT.txt ...] OUTPUT.sqlite`.
Each export must keep its standard name (`egw-comp.txt`, `apl-wap.txt` or
`apl-hist.txt`) so the right parser reads it.

### 6. Test it (optional)

```
python test_server.py
```

This runs 110 end-to-end checks over the MCP protocol and should end with
`0 checks failed`. The checks look up specific passages from the
Comprehensive Research Edition in all three libraries. If you left out an
optional library, or use another edition, the checks for passages that aren't
in your index will fail.

### 7. Add it to Claude

First find the full path to your Python:

```
python -c "import sys; print(sys.executable)"
```

In the Claude desktop app, open **Settings → Developer → Edit Config**. This
opens `claude_desktop_config.json`. Add an `egw-research` entry inside
`"mcpServers"`, using your Python path and the path to `server.py`:

```json
{
  "mcpServers": {
    "egw-research": {
      "command": "C:\\Program Files\\Python313\\python.exe",
      "args": ["C:\\Users\\<you>\\Projects\\egw-research-mcp-server\\server.py"]
    }
  }
}
```

- In JSON, each backslash must be doubled (`\\`).
- If `"mcpServers"` already has other servers, add only the `"egw-research": {...}`
  part. Put a comma between it and the entry before it, and no comma after
  the last entry. A missing comma is the most common reason the server
  doesn't appear.
- A virtual environment is optional, since only the standard library is used.
  If you use one, point `command` at `.venv\\Scripts\\python.exe`.

Save the file, then **quit Claude completely** (tray icon → Quit; closing the
window is not enough) and reopen it. "egw-research" should appear among your
connectors with 9 tools. Try asking: *"Use egw_get to show DA 123.2,"* or
*"What did the pioneers write about the shut door? Search the APL library."*

On macOS or Linux, use the path to `python3` and a forward-slash path to
`server.py`.

## Rebuilding the index

While Claude is running, the server keeps `egw.sqlite` open. If `egw.sqlite`
already exists, `python build_index.py` writes `egw.sqlite.new` instead. The
next time Claude starts, the server swaps the new file in.

## Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognized | Use `py` instead, or reinstall Python with "Add python.exe to PATH" ticked. |
| `Export not found: …data\egw-comp.txt` | The export isn't where `build_index.py` looks. Save it as `data\egw-comp.txt` inside the project folder, or pass its path: `python build_index.py path\to\egw-comp.txt egw.sqlite`. |
| `no such module: fts5` | Your Python's SQLite lacks full-text search. Install Python from python.org. |
| The build summary shows very few works or paragraphs | The export was the current view, not the whole infobase. Export again with Export range "Entire Infobase". |
| A library is missing from search results | Searches cover Ellen White's writings unless `library` is set. Ask for `APL`, `HIST` or `all`. Check that the export is in `data\` under its standard name and rebuild. |
| "egw-research" doesn't appear in Claude | Check the config for a missing or extra comma, single backslashes, or a wrong path. Quit Claude from the tray and reopen it. **Settings → Developer** shows each server's status and errors. |
| Claude shows an error from the server | `Index not found`: run `python build_index.py`. `The index is from an older version`: rebuild it. |

## Other editions

This project was developed with the *Comprehensive Research Edition 2008*.
Other 2008 CD-ROM editions use the same Folio Views program and export
format, so the indexer should work with them. Their work and paragraph counts
will differ, and some passages that `test_server.py` checks may be missing.
Earlier or later CD editions, and the Spanish `EGWEspanol` infobase, have not
been tested. If you try one, please open an issue with your build summary line.

## How it works

The exports are plain text with no markup, so the indexer reconstructs the
structure from the layout. Each library has its own parser:
- **Ellen White's writings:** collection and work titles, chapter and article
  headings, centered subheadings, paragraphs ending in `{references}`, page
  numbers to drop, and poetry or quoted verse belonging to a nearby paragraph.
- **Pioneers:** works come from each book's metadata block (name, code,
  author, date, type), and from the work code in every paragraph's reference
  (`{1865 JNA, CRBJ 5.1}`). The reference also gives the author, so each
  periodical article is credited to its writer or editor.
- **Historical works:** author, title and Volume/Book/Chapter headings are
  read from the layout. Each paragraph gets a stable citation such as
  `{HRSC ¶808}`.

[docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) describes the rules, the index
schema and the known limitations.

## Project layout

```
server.py                         MCP server (stdio, standard library only)
build_index.py                    export -> SQLite FTS5 index
test_server.py                    end-to-end test suite (110 checks)
claude_desktop_config.example.json
docs/USER-GUIDE.md                how to search the three libraries, with examples
docs/TOOLS.md                     tool reference
docs/HOW-IT-WORKS.md              parser rules, index schema, limitations
data/README.md                    how to make the exports (the exports themselves are git-ignored)
CHANGELOG.md
LICENSE
```

`egw.sqlite`, `egw.sqlite.new` and everything in `data/` except its README are
git-ignored.

## Copyright

The writings of Ellen G. White and the EGW Research 2008 CD-ROM are
© Ellen G. White Estate, Inc. The *Words of the Adventist Pioneers* collection's
form and format are © 1993–2008 Adventist Pioneer Library. This
repository contains only code. It
includes no text, index or export from the CD-ROM, and none should be
committed. Build the index from your own licensed copy for your personal
research.

As the CD's own guidance asks, acknowledge quotations by author and by book
and page, or by periodical and date. That applies to the pioneers' and
historians' works too. The `{reference}` the tools return with
each paragraph is that citation.

This project is independent and is not affiliated with or endorsed by the
Ellen G. White Estate.

## License

The code is released under the [MIT License](LICENSE).
