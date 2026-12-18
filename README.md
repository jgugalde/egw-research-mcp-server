# egw-research-mcp-server

A local [Model Context Protocol](https://modelcontextprotocol.io) (MCP) server
that lets Claude, or any MCP client, search, read and quote **Ellen G. White's
Complete Published Writings** from your own copy of the **EGW Research 2008**
CD-ROM (Folio Views edition, Ellen G. White Estate).

The program has no API of its own, so this project works from a one-time text
export. `build_index.py` turns that export into a fast SQLite full-text index,
and `server.py` serves it to Claude as nine research tools. It runs entirely on
your computer and needs nothing beyond the standard Python library.

> **No Ellen G. White text is included in this repository.** You build the
> index from your own licensed copy of EGW Research 2008. See
> [Copyright](#copyright).

## What it can do

| Tool | Purpose |
|---|---|
| `egw_search` | Full-text search: all words, exact phrase, any word, words near each other, or raw FTS5 syntax. Filter by work, collection or year; sort by relevance, date or book order. |
| `egw_count` | How often a word or phrase occurs, broken down by work, collection and decade. |
| `egw_get` | Exact text by reference: `DA 123.2`, `DA 123.2-4`, `DA 123`, `DA 123.2-124.1`, `RH, November 21, 1907 par. 3`, `RH Nov 21 1907`. |
| `egw_context` | The paragraphs before and after a reference. |
| `egw_read` | Read a work in order from a chapter or article heading, a reference, or a paragraph number. |
| `egw_outline` | Chapters of a book, or articles of a periodical (paged, filterable by year or text). |
| `egw_list_works` | Works and their reference codes. |
| `egw_scripture` | Paragraphs where she cites a Bible passage: `John 3:16`, `Jn 3:16`, `1 John 4:8`, `Rev 14:6-12`, `Daniel 8`. |
| `egw_about` | What the index contains. |

Every paragraph comes back with its standard reference, e.g. `{DA 123.2}` or
`{RH, November 21, 1907 par. 1}`, and where it sits:
work · chapter or article · subheading. Full parameters and examples are in
[docs/TOOLS.md](docs/TOOLS.md).

Coverage from the 2008 Complete Published Writings infobase:

| Collection | Works | Paragraphs |
|---|---:|---:|
| Books | 138 | 135,402 |
| Periodicals | 64 | 60,135 |
| Manuscript Releases | 27 | 28,933 |
| Miscellaneous Collections | 12 | 18,771 |
| Pamphlets | 167 | 13,585 |
| **Total** | **408** | **256,826** |

250,279 paragraphs carry references (all but 2 of the references in the
export, and those 2 are malformed in the source), and 32,309 Bible citations
are indexed.

## Requirements

- **The EGW Research 2008 CD-ROM** (Folio Views edition, Ellen G. White
  Estate), installed on a Windows PC. You need it to make the export. This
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

This is a one-time step of a few minutes. The short version:
**File → Export… → Generic Text (\*.TXT), Export range "Entire Infobase",
save as `data\egw-comp.txt` in this project folder.**

Two settings are easy to miss: the dialog opens on the program's own folder,
and Export range starts on "Current View". The step-by-step instructions, and
how to check the file, are in **[data/README.md](data/README.md)**.

### 5. Build the index

```
python build_index.py
```

This reads `data\egw-comp.txt` and writes `egw.sqlite` (about 285 MB) in about
a minute. It ends with a summary line. For the Comprehensive Research Edition
2008 the line is:

```
works=408 paragraphs=256826 with_ref=250279 scripture_citations=32309 orphan_refs=1  33s
```

With another edition the numbers will be different. A total far smaller than
expected, such as a few hundred paragraphs, means the export was only the
"Current View": export again with "Entire Infobase". To use other paths, run
`python build_index.py SOURCE.txt OUTPUT.sqlite`.

### 6. Test it (optional)

```
python test_server.py
```

This runs 81 end-to-end checks over the MCP protocol and should end with
`0 checks failed`. The checks look up specific passages from the
Comprehensive Research Edition. With another edition, a few may fail because
those passages are not in it.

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
connectors with 9 tools. Try asking: *"Use egw_get to show DA 123.2."*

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
| `Export not found: …data\egw-comp.txt` | The export isn't where `build_index.py` looks. Save it as `data\egw-comp.txt` inside the project folder, or pass its path: `python build_index.py path\to\export.txt egw.sqlite`. |
| `no such module: fts5` | Your Python's SQLite lacks full-text search. Install Python from python.org. |
| The build summary shows very few works or paragraphs | The export was the current view, not the whole infobase. Export again with Export range "Entire Infobase". |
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

The export is plain text with no markup, so the indexer reconstructs the
structure from the layout:
- collection and work titles
- chapter and article headings, and centered subheadings
- paragraphs ending in `{references}`
- page numbers to drop
- poetry and quoted verse that belong to the paragraph before or after them

[docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) describes the rules, the index
schema and the known limitations.

## Project layout

```
server.py                         MCP server (stdio, standard library only)
build_index.py                    export -> SQLite FTS5 index
test_server.py                    end-to-end test suite (81 checks)
claude_desktop_config.example.json
docs/TOOLS.md                     tool reference
docs/HOW-IT-WORKS.md              parser rules, index schema, limitations
data/README.md                    how to make the export (export itself is git-ignored)
CHANGELOG.md
LICENSE
```

`egw.sqlite`, `egw.sqlite.new` and `data/egw-comp.txt` are git-ignored.

## Copyright

The writings of Ellen G. White and the EGW Research 2008 CD-ROM are
© Ellen G. White Estate, Inc. This repository contains only code. It
includes no text, index or export from the CD-ROM, and none should be
committed. Build the index from your own licensed copy for your personal
research.

As the CD's own guidance asks, acknowledge quotations by author and by book
and page, or by periodical and date. The `{reference}` the tools return with
each paragraph is that citation.

This project is independent and is not affiliated with or endorsed by the
Ellen G. White Estate.

## License

The code is released under the [MIT License](LICENSE).
