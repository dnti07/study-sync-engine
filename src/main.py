import sys
from pathlib import Path

# Fix path resolution mapping when running as a compiled standalone binary (.exe)
current_dir = Path(__file__).parent
if str(current_dir) not in sys.path:
    sys.path.append(str(current_dir))


def classic():
    import tkinter as tk
    from gui import StudySyncUI
    from logger import CrashLogger

    """
    Initializes the system framework context, loads the master UI layout,
    and runs the global application loop handles safely.
    """
    # Instantiate our enterprise crash dumper to catch any unhandled boot exceptions
    sys_logger = CrashLogger()

    try:
        # Initialize primary Tkinter window structure
        root = tk.Tk()

        # Enforce dark theme style maps and geometries
        root.configure(bg="#1E1E1E")

        # Spin up our primary layout controller interface
        app = StudySyncUI(root)

        # Hand processing loop constraints over to the native OS window manager
        root.mainloop()

    except Exception as boot_error:
        # If the window fails to mount or an external asset is locked, dump diagnostics instantly
        sys_logger.log_exception(
            "Fatal runtime crash during system boot layout phase", boot_error
        )
        print(
            f"[FATAL BOOT ENGINE ERROR] Crash dump successfully recorded. Context: {str(boot_error)}"
        )
        sys.exit(1)


if __name__ == "__main__":
    if "--classic" in sys.argv:
        classic()
    elif "--web" in sys.argv:
        sys.argv.remove("--web")
        from desk import serve
        from filing import FilingDesk

        serve(FilingDesk().dispatch, 8722)

    else:
        from desktop import run

        sys.exit(run())
