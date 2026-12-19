# data/

Put your EGW Research 2008 exports here under these names:

| File | Infobase (main-menu button) | Required? |
|---|---|---|
| `egw-comp.txt` | The Published Ellen G. White Writings (*EGW Writings*) | yes |
| `apl-wap.txt` | Words of the Adventist Pioneers | optional |
| `apl-hist.txt` | Historical Reference Works (*Historical Works*) | optional |

Everything in this folder except this README is git-ignored. The texts are
copyright the Ellen G. White Estate and the Adventist Pioneer Library, and
must not be committed.

## Making an export

You need EGW Research 2008 installed from your CD-ROM. Each export takes a few
minutes. The steps below are for the Ellen White writings. The other two work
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

On the main menu, click **Words of the Adventist Pioneers** or **Historical
Works**. The title bar changes to *Words of the Adventist Pioneers* (about
`803,279` records) or *Historical Reference Works* (about `29,936` records).
Then repeat steps 2–4 with these file names:

| Infobase | File name | Size (Comprehensive Research Edition) | Export time |
|---|---|---|---|
| Words of the Adventist Pioneers | `…\data\apl-wap.txt` | about 281 MB, 1.15 million lines | about 2 minutes |
| Historical Reference Works | `…\data\apl-hist.txt` | about 21 MB | a few seconds |

The pioneers' file begins with `Words of the Adventist Pioneers Menu`, and the
historical file with `Historical Reference Works Menu`. While Folio is writing
a file, other programs can't open it. Wait for the export dialog to close.

## Next

From the project folder, build the index:

```
python build_index.py
```

It indexes every export it finds here. See the main
[README](../README.md#5-build-the-index) for the expected output.
