# StudySync Engine · How does a timer survive a restart?

Set a 25-minute session, pause after a minute and close the app. The next launch should offer 24 minutes. The clock face draws what the session knows. The session uses the database to remember what happened.

**Start here** · [Desktop setup](docs/DESKTOP.md) · [Clock logic](src/native/journal.py#L123) · [Automated window test](desktop_check.py)

## The Python desktop, file by file

| File | Responsibility |
| --- | --- |
| [src/desktop.py](src/desktop.py#L36) | Starts Qt, selects a journal path, acquires an instance lock and opens the window. |
| [src/native/window.py](src/native/window.py#L324) | Connects buttons to session actions. `tick` checks completion and refreshes the interface. The planner can attach a task ID. |
| [src/native/dial.py](src/native/dial.py#L33) and [theme.py](src/native/theme.py#L250) | Paint the dial and weekly bars. A slow repaint should never count as additional study time. |
| [src/native/journal.py](src/native/journal.py#L21) | `Journal` holds the SQLite tables, plans, history and CSV export. `Session` owns the timer rules. |
| [src/native/files.py](src/native/files.py#L166) | Shows a preview, obtains confirmation and runs file work away from the UI thread. |
| [src/filing.py](src/filing.py#L49) and [scanner.py](src/scanner.py) | Suggest destinations, optionally inspect local contents, validate a plan and apply or undo moves. |

## Trace a session

```mermaid
stateDiagram-v2
    [*] --> Ready
    Ready --> Running: Start
    Running --> Paused: Save remaining time
    Paused --> Running: Resume
    Paused --> Ready: Reset
    Running --> Ready: Reset
    Running --> Complete: Deadline reached
    Complete --> Ready: Record focus or discard break
```

1. [start](src/native/journal.py#L147) creates a unique token and stores one active row. A token identifies this attempt even if two tasks share a title.
2. [resume](src/native/journal.py#L180) adds the saved seconds to the current clock reading. [remaining](src/native/journal.py#L138) calculates `max(0, self.deadline - self.clock())`. This gives the right value even if the interface missed ten redraws.
3. [pause](src/native/journal.py#L175) checkpoints the seconds before clearing the deadline. The saved duration is portable across restarts. A sudden interruption can lose time since the latest checkpoint.
4. [finish_if_due](src/native/journal.py#L191) deletes the active row by token. Only a successful deletion for a focus session inserts a completed row and closes the linked plan. SQLite groups these changes in one transaction, so they succeed or fail together.

The key guard is `if changed and not item["rest"]`. A second tick has no matching active row to delete. A completed break has no study minutes to add. The [week view](src/native/journal.py#L93) groups completed sessions by local completion date.

## Trace a file from preview to undo

Take a disposable folder with a file called `velocity.pdf`. The [window test](desktop_check.py) expects the proposed directory `Academics/Physics`. Previewing and cancelling preserve the original file. Selecting **File selected** and confirming invokes [apply](src/filing.py#L107).

[identity](src/filing.py#L12) captures device, inode, size and modification time. [transfer](src/filing.py#L31) checks that the source still matches and that paths stay inside the chosen folder. It creates an exclusive hard link at the destination before removing the original name. An existing destination or unsupported filesystem can prevent the move. An interruption between operations can leave two names for one file.

[Undo](src/filing.py#L135) checks the latest batch again. Changed files and occupied paths are skipped. Undo history lives in memory only. Test with copies even in demo mode. The earlier automatic [watcher](src/watcher.py) belongs to the classic application.

## Run the checks

After installing the [desktop requirements](requirements-desktop.txt), run from the repository root.

```sh
python -m unittest tests.test_journal tests.test_filing
python desktop_check.py
python src/desktop.py --demo
```

The tests use a controllable clock and a temporary folder. Try changing a journal label, pausing and opening the Journal page, then resuming. For a new filing category, start with [config.json](src/config.json) and add a matching filename plus an ambiguous counterexample to [test_filing.py](tests/test_filing.py). Changing the dial should require no database edits.
