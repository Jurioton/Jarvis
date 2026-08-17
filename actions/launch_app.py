"""
actions/launch_app.py

Launches applications by name, via .desktop file lookup (the standard
Linux desktop entry format). This is a pure "hands" function -- it
assumes the Consent Gate has already approved this action. It never
checks for consent itself; it just executes and reports the outcome.

Public function:
    launch_app(app_name: str) -> ActionResult
        Input: a human-friendly app name, e.g. "firefox", "vscode",
            "spotify" (case-insensitive, partial match allowed).
        Output: ActionResult -- success/failure, plus a human-readable
            message describing what happened.
"""

import subprocess
import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger("actions.launch_app")

# Standard locations where .desktop files live on most Linux distros.
_DESKTOP_FILE_DIRS = [
    Path("/usr/share/applications"),
    Path("/usr/local/share/applications"),
    Path.home() / ".local/share/applications",
]


@dataclass
class ActionResult:
    success: bool
    message: str
    app_name: str | None = None


def _parse_desktop_file(path: Path) -> dict:
    """Extracts the Name and Exec fields from a .desktop file."""
    fields = {}
    try:
        for line in path.read_text(errors="ignore").splitlines():
            if line.startswith("Name=") and "Name" not in fields:
                fields["Name"] = line.split("=", 1)[1].strip()
            elif line.startswith("Exec=") and "Exec" not in fields:
                # Strip .desktop-spec placeholders like %U, %f, %F
                exec_line = line.split("=", 1)[1].strip()
                fields["Exec"] = exec_line.split()[0] if exec_line else ""
    except OSError:
        pass
    return fields


def _find_desktop_entry(app_name: str) -> dict | None:
    """
    Searches known .desktop directories for a case-insensitive,
    partial match on the app's display name or filename.
    """
    query = app_name.lower()
    for directory in _DESKTOP_FILE_DIRS:
        if not directory.exists():
            continue
        for desktop_file in directory.glob("*.desktop"):
            if query in desktop_file.stem.lower():
                fields = _parse_desktop_file(desktop_file)
                if fields.get("Exec"):
                    return fields
            fields = _parse_desktop_file(desktop_file)
            if query in fields.get("Name", "").lower() and fields.get("Exec"):
                return fields
    return None


def launch_app(app_name: str) -> ActionResult:
    """
    Launches an application by name.

    Input: app_name -- human-friendly name, e.g. "firefox".
    Output: ActionResult with success flag and a human-readable message.

    This function does NOT check for consent -- the caller (Brain, via
    the Consent Gate) must have already approved this action before
    calling it.
    """
    if not app_name or not app_name.strip():
        return ActionResult(success=False, message="No app name given.")

    entry = _find_desktop_entry(app_name.strip())
    if entry is None:
        logger.warning(f"No .desktop entry found for '{app_name}'")
        return ActionResult(
            success=False,
            message=f"Could not find an application matching '{app_name}'.",
            app_name=app_name,
        )

    exec_cmd = entry["Exec"]
    display_name = entry.get("Name", app_name)

    try:
        # Detached so the launched app doesn't block or die with this process.
        subprocess.Popen(
            [exec_cmd],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        logger.info(f"Launched '{display_name}' via: {exec_cmd}")
        return ActionResult(success=True, message=f"Launched {display_name}.", app_name=display_name)
    except OSError as e:
        logger.error(f"Failed to launch '{display_name}': {e}")
        return ActionResult(
            success=False,
            message=f"Found {display_name} but failed to launch it: {e}",
            app_name=display_name,
        )


if __name__ == "__main__":
    # Quick manual check: python -m actions.launch_app firefox
    import sys
    logging.basicConfig(level=logging.INFO)

    if len(sys.argv) != 2:
        print("Usage: python -m actions.launch_app <app_name>")
        sys.exit(1)

    result = launch_app(sys.argv[1])
    print(result.message)
    sys.exit(0 if result.success else 1)

# TODO: exec_line.split()[0] strips app-specific args (e.g. --app=<url> 
# for web apps), keeping only the binary. Fix: strip only known 
# %-placeholder codes, not all arguments.