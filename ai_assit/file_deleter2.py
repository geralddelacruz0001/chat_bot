import argparse, os, shutil, sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", default=".", help="Folder to clean")
    parser.add_argument("--pattern", default="*", help="File pattern")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--trash", default="trash", help="Trash folder")
    parser.add_argument("--purge", action="store_true", help="Permanent delete")
    args = parser.parse_args()

    root = Path(args.path).resolve()
    trash = Path(args.trash).resolve()
    self_name = Path(__file__).name

    for f in root.glob(args.pattern):
        if not f.is_file() or f.name == self_name:
            continue
        if args.dry_run:
            print(f"[DRY-RUN] Would delete: {f.name}")
            continue
        if args.purge:
            f.unlink()
            print(f"[PURGED] {f.name}")
        else:
            trash.mkdir(exist_ok=True)
            shutil.move(str(f), str(trash / f.name))
            print(f"[TRASHED] {f.name} -> {trash}")

if __name__ == "__main__":
    main()