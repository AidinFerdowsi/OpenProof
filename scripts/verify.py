"""Verify a submitted result against its separately reviewed specification."""
import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYTHON_IMAGE = "python:3.12.11-slim-bookworm@sha256:519591d6871b7bc437060736b9f7456b8731f1499a57e22e6c285135ae657bf7"
AXIOMS = ["propext", "Classical.choice", "Quot.sound"]
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def specification(slug):
    if not SLUG.fullmatch(slug):
        raise ValueError(f"Invalid target {slug!r}")
    with (ROOT / "research" / slug / "spec.toml").open("rb") as f:
        return tomllib.load(f)


def regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular file at {path}")
    return path


def lean(slug, results):
    with tempfile.TemporaryDirectory(prefix="openproof-lean-") as tmp:
        work = Path(tmp)
        (work / "Solutions").mkdir()
        visited = set()
        active = set()
        use_mathlib = False

        def stage(name):
            nonlocal use_mathlib
            if name in active:
                raise ValueError(f"Cyclic Lean prerequisite: {name}")
            if name in visited:
                return
            active.add(name)
            spec = specification(name)
            for dependency in spec.get("requires", []):
                stage(dependency)
            module = spec["module"]
            if not re.fullmatch(r"[A-Z][A-Za-z0-9_]*", module):
                raise ValueError("Invalid Lean module name")
            dest = work / "Solutions" / f"{module}.lean"
            if dest.exists():
                raise ValueError(f"Duplicate Lean module {module}")
            shutil.copyfile(regular(results / name / "Solution.lean"), dest)
            use_mathlib |= spec.get("mathlib", False)
            active.remove(name)
            visited.add(name)

        stage(slug)
        spec = specification(slug)
        toolchain = ROOT / "lean"
        config = (toolchain / "lakefile.toml").read_text()
        manifest = "lake-manifest.json"
        if use_mathlib:
            config += "\n" + (toolchain / "mathlib.toml").read_text()
            manifest = "mathlib-manifest.json"
        (work / "lakefile.toml").write_text(config)
        shutil.copyfile(toolchain / manifest, work / "lake-manifest.json")
        shutil.copyfile(toolchain / "lean-toolchain", work / "lean-toolchain")
        shutil.copyfile(ROOT / "research" / slug / "Challenge.lean", work / "Challenge.lean")
        (work / "comparator.json").write_text(json.dumps({
            "challenge_module": "Challenge", "solution_module": "Solutions." + spec["module"],
            "theorem_names": [spec["theorem"]], "permitted_axioms": AXIOMS,
        }))
        subprocess.run(["lake", "comparator"], cwd=work, check=True, timeout=900)


def match(expected, observed, tolerance, path="result"):
    if type(expected) in (float, int):
        if (type(observed) not in (float, int) or not math.isfinite(observed)
                or not math.isclose(expected, observed, rel_tol=0, abs_tol=tolerance)):
            raise ValueError(f"{path}: expected {expected!r}, received {observed!r}")
    elif isinstance(expected, dict) and isinstance(observed, dict) and expected.keys() == observed.keys():
        for key in expected:
            match(expected[key], observed[key], tolerance, f"{path}.{key}")
    elif isinstance(expected, list) and isinstance(observed, list) and len(expected) == len(observed):
        for i, (left, right) in enumerate(zip(expected, observed)):
            match(left, right, tolerance, f"{path}[{i}]")
    elif type(expected) is not type(observed) or observed != expected:
        raise ValueError(f"{path}: content differs from the registered check")


def reproduce(slug, results):
    target = ROOT / "research" / slug
    spec = specification(slug)
    data = target / "data"
    for name, digest in spec["data"].items():
        if Path(name).name != name or hashlib.sha256(regular(data / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Dataset checksum mismatch: {name}")
    submission = results / slug
    if not regular(submission / "report.md").read_text().strip():
        raise ValueError("Include an interpretation in report.md")
    analysis = regular(submission / "analysis.py").resolve()
    reported = json.loads(regular(submission / "result.json").read_text())
    # Only these two read-only mounts enter the disposable process. Bound runtime and output inside it.
    command = ["docker", "run", "--rm", "--network=none", "--read-only", "--cap-drop=ALL",
               "--security-opt=no-new-privileges", "--pids-limit=64", "--memory=256m", "--cpus=1",
               "--user=65534:65534", "--tmpfs=/tmp:rw,noexec,nosuid,size=4m",
               "-v", f"{data.resolve()}:/data:ro", "-v", f"{analysis}:/analysis.py:ro",
               PYTHON_IMAGE, "timeout", "-k", "2", "40", "sh", "-c",
               "python -I -B /analysis.py /data >/tmp/result 2>/tmp/error || "
               "{ tail -c 4096 /tmp/error >&2; exit 1; }; cat /tmp/result"]
    rerun = json.loads(subprocess.check_output(command, timeout=120))
    match(reported, rerun, spec["absolute_tolerance"])
    # A registered reference check is optional for new research with no known numerical answer.
    if (target / "check.py").exists():
        reference = subprocess.check_output([sys.executable, "-I", str(target / "check.py"), str(data)], timeout=60)
        match(json.loads(reference), rerun, spec["absolute_tolerance"])


def verify(slug, results):
    spec = specification(slug)
    directory = results / slug
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError(f"No submitted results for {slug} in {results}")
    if spec["kind"] == "lean":
        lean(slug, results)
    elif spec["kind"] == "reproduction":
        reproduce(slug, results)
    else:
        raise ValueError(f"Unknown verification method for {slug}")
    print(f"Verified {slug}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("targets", nargs="+")
    parser.add_argument("--results", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    try:
        for slug in dict.fromkeys(args.targets):
            verify(slug, args.results.resolve())
    except (OSError, ValueError, subprocess.SubprocessError, KeyError) as error:
        sys.exit(str(error))
