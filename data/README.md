# data/

Put your EGW Research 2008 export here, named `egw-comp.txt`. Everything in
this folder except this README is git-ignored. The text is copyright the
Ellen G. White Estate and must not be committed.

## Making the export

You need EGW Research 2008 installed from your CD-ROM. It takes a few minutes.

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

## Next

From the project folder, build the index:

```
python build_index.py
```

See the main [README](../README.md#5-build-the-index) for the expected
output.
