"""Check spot-trd end to end without touching the real journal, GitHub or the network.

Runs the test suite and then the real CLI in a throwaway copy with no .git, sync off and an empty paper journal.
Exit code 0 = everything passed.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKIP = shutil.ignore_patterns(".git", ".venv", "raw", "logs", "dashboard", "__pycache__", ".pytest_cache")
failures = []


def digest() -> dict:
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((ROOT / "journal").rglob("*")) if p.is_file()}


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        failures.append(name)
        print("      " + detail.strip()[-3000:].replace("\n", "\n      "))


def main() -> int:
    before = digest()
    with tempfile.TemporaryDirectory(prefix="spot-verify-") as tmp:
        copy = Path(tmp) / "spot-trd"
        shutil.copytree(ROOT, copy, ignore=SKIP)
        env = {**os.environ, "PYTHONPATH": str(copy), "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}

        def run(*args: str) -> tuple[int, str]:
            r = subprocess.run([sys.executable, *args], cwd=copy, env=env, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=600)
            return r.returncode, r.stdout + r.stderr

        code, out = run("-c", "import spot_trd; print(spot_trd.__path__[0])")
        isolated = code == 0 and Path(out.strip()).resolve().is_relative_to(copy.resolve())
        check("the CLI runs from the throwaway copy", isolated, out)
        if not isolated:
            return 1  # never run journal commands against the real project

        code, out = run("-m", "pytest", "-q", "-p", "no:cacheprovider")
        check("test suite (includes the strategy freeze and the halal guard)", code == 0, out)
        print("      " + (out.strip().splitlines() or ["no output"])[-1])

        watch = copy / "config" / "watch.yaml"
        text = watch.read_text(encoding="utf-8")
        watch.write_text(text.replace("cloud_sync: true", "cloud_sync: false"), encoding="utf-8")
        (copy / "journal" / "mode").write_text("paper", encoding="utf-8")
        journal = copy / "journal" / "paper_journal.csv"
        journal.unlink(missing_ok=True)

        def spot(*args: str) -> tuple[int, str]:
            return run("-m", "spot_trd.cli", *args)

        code, out = spot("--help")
        check("spot --help", code == 0 and "Daily" in out, out)
        code, out = spot("deposit", "25")
        check("deposit 25 is logged", code == 0 and journal.exists(), out)

        plan = {"orders": [[50000.0, 0.0001], [49000.0, 0.0001]], "stop": 47000.0, "risk_usdt": 0.5,
                "valid_until": "2099-01-01T00:00:00", "signal_date": "2026-01-01", "rules_version": 2,
                "strategy": "pullback"}
        code, out = run("-c", "import json,sys; from spot_trd.journal import append_event, PAPER_JOURNAL_PATH as p; "
                        "append_event(p, event='plan', trade_id='T001', details=sys.argv[1])", json.dumps(plan))
        check("a test plan is recorded", code == 0, out)
        code, out = spot("buy", "--usdt", "5", "--btc", "0.0001")
        check("buy is logged", code == 0, out)
        code, out = spot("status")
        check("status shows the open trade", code == 0 and "Open T001" in out, out)
        code, out = spot("sell", "--usdt", "5.5", "--btc", "0.0001")
        check("sell is logged", code == 0, out)
        code, out = spot("status")
        check("status shows one closed winning trade", code == 0 and "Closed trades: 1, wins 1" in out, out)

        saved = journal.read_bytes()
        for args in (["sell", "--usdt", "5", "--btc", "1"], ["buy", "--usdt", "abc", "--btc", "1"], ["mode", "margin"]):
            code, out = spot(*args)
            check(f"bad input is refused: spot {' '.join(args)}", code != 0 and journal.read_bytes() == saved, out)

    check("the real journal is untouched", digest() == before, "files in journal/ changed during the check")
    print(f"\n{'ALL PASSED' if not failures else 'FAILED: ' + '; '.join(failures)}")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
