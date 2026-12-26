# StudySync Engine · Version 3

**[How the code works](CODE_GUIDE.md)** · Trace the focus timer, journal recovery and a reversible file move.

A native Python study room by [Mohammad Hammad Faridi](https://github.com/dnti07). Plan a session, start the brass clock, save a short reflection and file the work you produced.

[Desktop guide](docs/DESKTOP.md) · [Windows builds](https://github.com/dnti07/study-sync-engine/actions/workflows/desktop.yml) · [Version 2 snapshot](https://github.com/dnti07/study-sync-engine/tree/v2-original) · [Original Version 1](https://github.com/dnti07/study-sync-engine/tree/v1-original)

![Native Qt focus room with a hand-drawn timer and clearly marked sample week](docs/desktop.jpg)

Open **Start-StudySync.cmd** on Windows with Python 3.12, or run the following in a virtual environment.

```sh
python -m pip install -r requirements-desktop.txt
python src/desktop.py
```

The default launcher opens the Python desktop. PySide6 draws the dial and weekly progress in a native window. SQLite saves plans, paused timers and journal entries. The file desk previews proposed moves and waits for confirmation. Optional extraction runs locally. Test filing on spare files because it changes their actual locations.

**Developer checks** run with `python -m unittest` and `python desktop_check.py`. [The desktop guide](docs/DESKTOP.md) explains storage, backups and the limits of undo.

---

## The earlier browser edition

**Version 2 · Focus room** &nbsp; / &nbsp; [Try the browser edition](https://dnti07.github.io/resume/studio/study.html) &nbsp; / &nbsp; [Version 1 · Original desktop application](https://github.com/dnti07/study-sync-engine/tree/v1-original)

A local study workspace by [Mohammad Hammad Faridi](https://github.com/dnti07). Set a single intention, study against a quiet clock and sort the notes afterwards.

![A brass and green mechanical focus timer, local session counts and the file desk shortcut](docs/preview.jpg)

## Start the desk

Use Python 3.10 or later in a virtual environment. Run these commands from the project folder.

```sh
python -m pip install -r requirements.txt
python src/main.py --web
```

The desk opens at [127.0.0.1:8722](http://127.0.0.1:8722/). Ctrl+C stops the server. The local service is for one trusted user. Keep it on loopback.

To explore without installing Python, open [src/web/index.html](src/web/index.html) in a downloaded copy. The browser edition supports the timer, journal, filename suggestions and CSV export. Only the Python edition can read file contents, move files or undo filing.

## Three parts of a study session

- **Focus room** offers 15, 25, 50 and 90 minutes with pause, resume and reset. Keep the tab open. The remaining time uses a deadline so it can catch up after the tab sleeps.
- **File desk** previews up to 200 visible files in one folder. Paste its full path, check the proposed destinations, change individual folders or leave files in place. Select **File selected** only after reviewing the plan.
- **Journal** keeps up to 100 completed sessions in this browser and shows the last seven days. Clearing browser storage also clears this history. Folder paths and file lists stay out of the journal.

## Filing rules

Use a test folder first and keep a separate backup of valuable work. Configure categories and keyword lists in [config.json](src/config.json). The local edition checks filenames first. Optional content scanning examines up to three PDF pages and can read images through Tesseract with English or Japanese language data installed. Add Tesseract to PATH. Only scan trusted files. Files over 15 MiB skip content scanning. Unknown or ambiguous matches need a manual choice.

The desk checks the review ticket, filename, destination, file identity, size and modification time. It creates the destination using an exclusive hard link before removing the source name. Existing targets, changed files, linked paths and unsupported filesystems are skipped. A power failure between these two steps can leave both names. **Undo** covers the last successful batch while the Python process is running, provided the files still match and their original paths are free. Avoid simultaneous edits during filing.

## Development and compatibility

- [filing.py](src/filing.py) handles review, filing and undo. [scanner.py](src/scanner.py) handles text extraction.
- [src/web](src/web) contains the responsive desk, the SVG clock and local font licenses. Motion respects the operating system setting.
- Run `python -m unittest` for file safety and loopback request checks.
- `python src/main.py --classic` opens the Tkinter interface with the original folder watcher and Windows focus controls. Classic auto-filing and force-closing selected processes can affect unsaved work. V2 leaves running applications alone and only files on request.

See [LICENSE](LICENSE) for the software license.
