import json
import os
import re
import subprocess
import sys
from pathlib import Path

ALLOWED_ROOT = Path.cwd().resolve()
ALLOWED_SCRIPTS = {"file_deleter.py", "file_deleter1.py", "ai_prompt.py", "ai_runner.py", "tasks.json"}


def is_safe_path(p: Path) -> bool:
    try:
        p.resolve().relative_to(ALLOWED_ROOT)
        return True
    except ValueError:
        return False


# --- Intent parser (rule-based) ---
def parse_intent(text: str):
    t = text.lower().strip()

    # read_file: "basahin <file>" / "read <file>" / "buksan <file>"
    m = re.search(r"(?:basahin|read|buksan|open)\s+([\w\-./]+\.\w+)", t)
    if m and not re.search(r"(?:run|patakbuhin|execute|i-run)", t):
        return {"action": "read_file", "params": {"path": m.group(1)}}

    # run_script: "patakbuhin <file>" / "run <file>" / "i-run <file>"
    m = re.search(r"(?:patakbuhin|run|execute|i-run)\s+([\w\-./]+\.py)", t)
    if m:
        interactive = bool(re.search(r"(?:interactive|pili|choose|prompt)", t))
        return {
            "action": "run_script",
            "params": {
                "script": m.group(1),
                "args": [],
                "confirm": True,
                "interactive": interactive,
            },
        }

    # list_dir: "listahan" / "list files" / "ipakita ang files"
    if re.search(r"(?:listahan|list files|ipakita.*files|ls)", t):
        return {"action": "list_dir", "params": {"path": "."}}

    # echo
    if t.startswith("echo "):
        return {"action": "echo", "params": {"text": text[5:]}}

    return None


# --- Actions ---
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
        return f"[DRY-RUN] Would run: python {script} {' '.join(args)}"

    try:
        if interactive:
            print(f"[INTERACTIVE] Running: python {script} {' '.join(args)}")
            print("-" * 40)
            result = subprocess.run([sys.executable, script, *args], cwd=ALLOWED_ROOT)
            print("-" * 40)
            return f"[INTERACTIVE EXIT {result.returncode}]"
        result = subprocess.run(
            [sys.executable, script, *args],
            capture_output=True, text=True, timeout=30, cwd=ALLOWED_ROOT,
        )
        return (
            f"[EXIT {result.returncode}]\n"
            f"STDOUT:\n{result.stdout.strip() or '(empty)'}\n"
            f"STDERR:\n{result.stderr.strip() or '(empty)'}"
        )
    except subprocess.TimeoutExpired:
        return "[ERROR] Script timed out (30s)"
    except Exception as e:
        return f"[ERROR] {e}"


ACTIONS = {
    "read_file": action_read_file,
    "list_dir": action_list_dir,
    "echo": action_echo,
    "run_script": action_run_script,
}


def execute(intent):
    if not intent:
        return "[ERROR] Hindi ko maintindihan ang prompt. Subukan: 'basahin file.py' o 'patakbuhin file.py interactive'"
    action = intent.get("action")
    if action not in ACTIONS:
        return f"[REFUSED] Unknown action: {action}"
    return ACTIONS[action](intent.get("params", {}))


def main():
    print("=== Simple AI Prompt Runner ===")
    print("Commands: 'basahin <file>', 'patakbuhin <file> [interactive]', 'listahan', 'echo <text>'")
    print("Type 'exit' to quit.\n")
    while True:
        try:
            prompt = input("prompt> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break
        if not prompt:
            continue
        if prompt.lower() in {"exit", "quit"}:
            print("Bye!")
            break
        intent = parse_intent(prompt)
        print(execute(intent))
        print()


if __name__ == "__main__":
    main()

    