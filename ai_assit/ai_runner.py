import json
import os
import subprocess
import sys
from pathlib import Path

# --- Safety config ---
ALLOWED_ACTIONS = {"read_file", "list_dir", "count_lines", "echo", "run_script"}
ALLOWED_SCRIPTS = {"file_deleter.py"}
ALLOWED_ROOT = Path.cwd().resolve()


def is_safe_path(p: Path) -> bool:
    try:
        p.resolve().relative_to(ALLOWED_ROOT)
        return True
    except ValueError:
        return False


def action_read_file(params):
    path = Path(params["path"])
    if not is_safe_path(path):
        return f"[REFUSED] Outside allowed root: {path}"
    if not path.is_file():
        return f"[ERROR] Not a file: {path}"
    return path.read_text(encoding="utf-8")


def action_list_dir(params):
    path = Path(params.get("path", "."))
    if not is_safe_path(path):
        return f"[REFUSED] Outside allowed root: {path}"
    return "\n".join(sorted(os.listdir(path)))


def action_count_lines(params):
    path = Path(params["path"])
    if not is_safe_path(path):
        return f"[REFUSED] Outside allowed root: {path}"
    if not path.is_file():
        return f"[ERROR] Not a file: {path}"
    with path.open(encoding="utf-8") as f:
        return str(sum(1 for _ in f))


def action_echo(params):
    return str(params.get("text", ""))


def action_run_script(params):
    script = params.get("script")
    args = params.get("args", [])
    confirm = params.get("confirm", False)
    interactive = params.get("interactive", False)

    if script not in ALLOWED_SCRIPTS:
        return f"[REFUSED] Script not allowed: {script}"

    path = Path(script)
    if not is_safe_path(path) or not path.is_file():
        return f"[REFUSED/ERROR] Invalid or outside root: {script}"

    if not confirm:
        return f"[DRY-RUN] Would run: python {script} {' '.join(args)}\n(set 'confirm': true to actually run)"

    try:
        if interactive:
            # Ibigay ang terminal sa script — ikaw ang mag-iinput
            print(f"[INTERACTIVE] Running: python {script} {' '.join(args)}")
            print("-" * 40)
            result = subprocess.run(
                [sys.executable, script, *args],
                cwd=ALLOWED_ROOT,
            )
            print("-" * 40)
            return f"[INTERACTIVE EXIT {result.returncode}]"
        else:
            result = subprocess.run(
                [sys.executable, script, *args],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=ALLOWED_ROOT,
            )
            out = result.stdout.strip()
            err = result.stderr.strip()
            return (
                f"[EXIT {result.returncode}]\n"
                f"STDOUT:\n{out or '(empty)'}\n"
                f"STDERR:\n{err or '(empty)'}"
            )
    except subprocess.TimeoutExpired:
        return "[ERROR] Script timed out (30s)"
    except Exception as e:
        return f"[ERROR] {e}"

ACTIONS = {
    "read_file": action_read_file,
    "list_dir": action_list_dir,
    "count_lines": action_count_lines,
    "echo": action_echo,
    "run_script": action_run_script,
}


def load_tasks(path="tasks.json"):
    p = Path(path)
    if not p.is_file():
        print(f"[ERROR] Task file not found: {path}")
        sys.exit(1)
    return json.loads(p.read_text(encoding="utf-8"))


def run_task(task):
    action = task.get("action")
    params = task.get("params", {})
    if action not in ALLOWED_ACTIONS:
        return f"[REFUSED] Action not allowed: {action}"
    return ACTIONS[action](params)


def main():
    tasks = load_tasks()
    if isinstance(tasks, dict):
        tasks = [tasks]
    for i, task in enumerate(tasks, 1):
        print(f"=== Task {i}: {task.get('action')} ===")
        print(run_task(task))
        print()


if __name__ == "__main__":
    main()