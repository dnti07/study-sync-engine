# StudySync Engine · Native desktop, version 3

## Open your focus room

On Windows, choose a successful [Native desktop build](https://github.com/dnti07/study-sync-engine/actions/workflows/desktop.yml) and download the **StudySync-Engine-Windows-x64** artifact. GitHub may ask you to sign in. Extract the entire archive and open **StudySync-Engine.exe**. Leave the _internal folder alongside it. This build is unsigned.

Alternatively, install Python 3.12, extract the [source archive](https://github.com/dnti07/study-sync-engine/archive/refs/heads/main.zip) and double-click **Start-StudySync.cmd**. The first launch installs packages into an isolated environment. Subsequent launches reuse that environment.

For Linux or macOS, use a Python 3.12 virtual environment.

```sh
python -m pip install -r requirements-desktop.txt
python src/desktop.py
```

The app opens a native Qt window and uses a local SQLite journal. No web server or browser is needed. Run `python src/desktop.py --demo` for a temporary sample journal. Even in demo mode, File desk operates on the actual folder you choose. Use a disposable folder to try it.

## Work through a session

1. In **Planner**, enter one intention, its date and a duration between 1 and 180 minutes. You can also start a session directly from the clock.
2. Use **Focus room** to start, pause or resume. The clock continues across pages. Leaving the app during a session saves it paused. Progress is also saved periodically. The timer measures elapsed time while running. It cannot tell whether you are studying.
3. Finishing a focus timer adds one journal entry and completes any linked plan. A reset, break or manually completed plan adds no study minutes. Change your daily goal to suit your schedule.
4. In **Journal**, add a reflection or export a UTF-8 CSV. The window displays the latest 100 sessions. The export includes all completed focus sessions and reflections. The seven-day chart shows minutes on the local date of completion.

## Organize notes safely

Choose a study folder, then **Review folder**. The preview considers up to 200 visible files directly inside it. Hidden and linked items stay outside the plan. Check or change each proposed destination. Set any entry to **Leave in place** to skip it. Only **File selected** followed by confirmation starts a move. Review a small test folder before organizing important notes.

Suggestions come from filenames, then optional local extraction, then unambiguous file types. Optional PDF scanning reads text from up to three pages. OCR for trusted images needs Tesseract and English or Japanese language data installed separately. Files larger than 15 MiB skip extraction. For conflicting or unrecognised suggestions choose a folder yourself.

The file service rechecks file identity, modification time and destination. It creates each destination as an exclusive hard link, then removes the original name. A changed source, occupied path or unsupported filesystem is skipped. A power interruption between those operations can leave two names. Keep a separate backup. Do not edit or rename notes while filing.

**Undo last batch** works for the last successful batch in the current process and skips changed or occupied paths. Review the listed results before starting another batch. Closing the window discards the undo information. Filing destinations and paths stay out of the journal.

## Storage and checks

The operating system’s local application data directory for StudySync Engine contains journal.sqlite3 and an instance lock. On Windows this is usually under %LOCALAPPDATA%. Close the app before copying the database for backup. The desktop journal is separate from the previous browser’s history.

Run `python -m unittest` and `python desktop_check.py` from the checkout. Tests use temporary files and an injected clock to exercise start, pause, recovery, completion, plan updates, preview, cancellation, filing and undo. The Windows workflow packages the app and launches the executable against temporary data. Optional OCR depends on your installed language data.

StudySync’s application code is MIT licensed. The desktop uses separate, dynamically linked PySide6 and Qt libraries. The original font license notices are included.
