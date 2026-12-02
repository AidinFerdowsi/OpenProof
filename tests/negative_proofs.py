"""Exercise rejection with the real Lean comparator on Linux."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

with tempfile.TemporaryDirectory() as tmp:
    results = Path(tmp) / "results"
    shutil.copytree(ROOT / "tests/fixtures/results", results)
    leaf = results / "triple-even/Solution.lean"
    original = leaf.read_text()
    statement = original[original.index("theorem "):].partition(" := by")[0]
    cases = [
        ("changed statement", "theorem OpenProof.twoDividesTriple : True := by trivial\n", "triple-even"),
        ("placeholder", statement + " := by sorry\n", "triple-even"),
        ("unapproved transitive axiom", statement.replace("theorem OpenProof.twoDividesTriple", "axiom shortcut")
         + "\n" + statement + " := shortcut n\n", "triple-six"),
    ]
    for name, source, target in cases:
        leaf.write_text("import Init\n\n" + source)
        run = subprocess.run([sys.executable, str(ROOT / "scripts/verify.py"), "--results", str(results), target],
                             text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if run.returncode == 0 or run.stdout.count("Exporting #[") < 2 or "error: build failed" in run.stdout:
            raise AssertionError(f"Expected a comparator rejection for {name}\n{run.stdout}")
        print(f"Rejected {name}\n{run.stdout[-500:]}", flush=True)
