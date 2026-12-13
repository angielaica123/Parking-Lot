import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
FOLDER = "vehicle_records"   # change this to your folder's name


def git(*args):
    return subprocess.run(
        ["git", *args], cwd=HERE, capture_output=True, text=True, timeout=30,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},  # never stop to ask for a password
    )


def save_to_github(plate, csv_text):
    """Save one vehicle's CSV in the folder, then commit and push it."""
    folder = HERE / FOLDER
    folder.mkdir(exist_ok=True)
    path = f"{FOLDER}/{plate}_records.csv"
    (HERE / path).write_text(csv_text, newline="")

    try:
        result = git("add", "--", path)
        if result.returncode == 0 and git("diff", "--cached", "--quiet", "--", path).returncode != 0:
            result = git("commit", "-m", f"Update records for {plate}", "--", path)
        if result.returncode == 0:
            result = git("push")
        if result.returncode != 0:
            print("GitHub upload failed:", result.stderr or result.stdout)
    except (OSError, subprocess.TimeoutExpired) as error:
        print("GitHub upload failed:", error)
