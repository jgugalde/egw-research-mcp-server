# data/

Put your EGW Research 2008 exports here under these names:

| File | Infobase (main-menu button) | Required? |
|---|---|---|
| `egw-comp.txt` | The Published Ellen G. White Writings (*EGW Writings*) | yes |
| `egw-bio.txt` | EGW Biography (*EGW Biography*) | optional |
| `egw-ref.txt` | Ellen G. White Reference Works (*Ellen G. White Reference Works*) | optional |
| `egw-doc.txt` | White Estate Research Documents (*Ellen G. White Estate Research Documents*) | optional |
| `egw-stor.txt` | Stories about Ellen G. White (*Ellen White Stories*) | optional |
| `apl-wap.txt` | Words of the Adventist Pioneers | optional |
| `apl-hist.txt` | Historical Reference Works (*Historical Works*) | optional |
| `egw-index.txt` | EGW Topical Index (*EGW Topical Index*) | optional |
| `egw-scrip.txt` | EGW Scripture Index (*EGW Scripture Index*) | optional |
| `egw-bib.txt` | EGW Bibliography (*EGW Bibliography*) | optional |
| `nwad.txt` | Webster's 1828 Dictionary (*Noah Webster's 1828 Dictionary*) | optional |

Everything in this folder except this README is git-ignored. The texts are
copyright the Ellen G. White Estate, their publishers and the Adventist
Pioneer Library, and must not be committed.

## Making an export

You need EGW Research 2008 installed from your CD-ROM. Each export takes a few
minutes. The steps below are for the Ellen White writings. The others work
the same way; see [The optional libraries](#the-optional-libraries).

1. **Start EGW Research 2008.** It opens Folio Views on the main menu of the
   Ellen White writings. The title bar should read
   **Folio Views - [The Published Ellen G. White Writings …]**, and the
   status bar at the bottom shows about `Record: 2 / 307,630`.
   - If another infobase is open (the KJV Bible, for example), click the
     **Home** (house) icon on the toolbar to return to the main menu.
   - If a search is active, choose **View → All Records** so the whole
     infobase is in view.
2. Choose **File → Export…**. An *Export* dialog opens. It looks like a normal
   Save dialog and starts in the program's own `Books` folder.
3. Set the three boxes at the bottom of the dialog:
   - **File name:** type the full path to this folder, for example
     `C:\Users\<you>\Projects\egw-research-mcp-server\data\egw-comp.txt`
   - **Save as type:** `Generic Text (*.TXT)`. This is usually already
     selected. Folio Flat File is not offered in this edition.
   - **Export range:** change **Current View** to **Entire Infobase**.

   **Options…** sets the line endings. Leave them on *Windows/DOS (carriage
   return and line feed)*.
4. Click **Export**. A progress bar shows "Exporting …egw-comp.txt". It takes
   about a minute and a half, and the dialog closes by itself when it's done.

## Checking the file

For the Comprehensive Research Edition 2008, `egw-comp.txt` is about
**154 MB** (154,178,679 bytes), with about 546,000 lines. It begins:

```
EGW Complete Published Writings Menu

BOOKS
AA - The Acts of the Apostles (1911)
```

Other editions give a different size. A file of only a few megabytes means
the export range was still *Current View*: export again with
*Entire Infobase*.

## The optional libraries

Every infobase has a button on the main menu (the menu is the same in each
infobase, so you can go from one to the next). Click the button, check the
title bar and the record count in the status bar, then repeat steps 2–4 with
the file name below. The Export dialog remembers the last folder, but set
**Export range** to **Entire Infobase** every time.

| Main-menu button | Title bar | Records | File name | Size (Comprehensive Research Edition) |
|---|---|---:|---|---|
| EGW Biography | Ellen G. White Biography Infobase | 42,674 | `…\data\egw-bio.txt` | about 10 MB |
| Ellen G. White Reference Works | Ellen White Reference Works | 30,763 | `…\data\egw-ref.txt` | about 9 MB |
| Ellen G. White Estate Research Documents | Ellen G. White Estate Research Documents | 33,305 | `…\data\egw-doc.txt` | about 7 MB |
| Ellen White Stories | Stories about Ellen G. White | 5,727 | `…\data\egw-stor.txt` | about 1.6 MB |
| Words of the Adventist Pioneers | Words of the Adventist Pioneers | 803,279 | `…\data\apl-wap.txt` | about 281 MB, 1.15 million lines (about 2 minutes) |
| Historical Works | Historical Reference Works | 29,936 | `…\data\apl-hist.txt` | about 21 MB |
| EGW Topical Index | Ellen G. White Topical Index | 321,964 | `…\data\egw-index.txt` | about 14 MB (about half a minute) |
| EGW Scripture Index | Scripture Index Vol. 1-4 | 16,224 | `…\data\egw-scrip.txt` | about 0.65 MB |
| EGW Bibliography | Ellen G. White Bibliography | 674 | `…\data\egw-bib.txt` | about 53 KB |
| Noah Webster's 1828 Dictionary | Webster's 1828 Dictionary | 149,912 | `…\data\nwad.txt` | about 12.5 MB (about half a minute) |

Each file begins with the infobase's menu line, such as `EGW Biography Menu`
or `Webster's 1828 Dictionary Menu`. While Folio is writing a file, other
programs can't open it. Wait for the export dialog to close.

Two things to know:
- The **Scripture Index** may open at a Bible book rather than at its menu.
  That's fine: with *Entire Infobase* the whole index is exported.
- The **Reference Works**, **Research Documents** and **Stories** are matched
  to their works by title. The titles are built into `build_index.py`, so an
  edition with different works in these infobases will stop with
  "title not found" and needs those lists updated.

## Next

From the project folder, build the index:

```
python build_index.py
```

It indexes every export it finds here. See the main
[README](../README.md#5-build-the-index) for the expected output.
