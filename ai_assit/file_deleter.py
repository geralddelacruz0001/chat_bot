
import os
import sys
from pathlib import Path

FOLDER = Path(__file__).resolve().parent

PROTECTED_FILES = {
    "ai_runner.py",
    "file_deleter.py",
    "file_deleter1.py",
    "ai_prompt.py",
}


def file_deleter(filenames):
    deleted = []
    errors = []

    print("=" * 45)
    print("          PYTHON FILE DELETER")
    print("=" * 45)
    print(f"Folder: {FOLDER}")

    for filename in filenames:

        # Filename validation
        if not filename or Path(filename).name != filename:
            errors.append(f"Invalid filename: {filename}")
            continue

        if filename in PROTECTED_FILES:
            errors.append(f"Protected file: {filename}")
            continue

        filepath = FOLDER / filename

        try:
            # Ensure file remains inside allowed folder
            if filepath.resolve().parent != FOLDER.resolve():
                errors.append(f"Outside allowed folder: {filename}")
                continue

            if not filepath.is_file():
                errors.append(f"File not found: {filename}")
                continue

            filepath.unlink()
            deleted.append(filename)

            print(f"[DELETED] {filename}")

        except OSError as error:
            errors.append(f"{filename}: {error}")

    print("\n===== DELETION SUMMARY =====")

    for filename in deleted:
        print(f"[SUCCESS] {filename}")

    for error in errors:
        print(f"[ERROR] {error}")

    print("\n===== REMAINING FILES =====")

    remaining = sorted(
        f.name for f in FOLDER.iterdir()
        if f.is_file()
    )

    for filename in remaining:
        status = "[LOCKED]" if filename in PROTECTED_FILES else "[AVAILABLE]"
        print(f"{status} {filename}")

    print(f"\nDeleted: {len(deleted)}")
    print(f"Failed: {len(errors)}")

    return deleted, errors


if __name__ == "__main__":

    if "--confirmed" not in sys.argv:
        print("[REFUSED] Confirmation required.")
        sys.exit(1)

    filenames = [
        arg for arg in sys.argv[1:]
        if arg != "--confirmed"
    ]

    if not filenames:
        print("[ERROR] No filenames supplied.")
        sys.exit(1)

    deleted, errors = file_deleter(filenames)

    sys.exit(1 if errors else 0)
