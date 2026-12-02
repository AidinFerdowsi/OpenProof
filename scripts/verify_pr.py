"""Stage candidate blobs as data. This script and the research contracts come from the base commit."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from verify import SLUG, specification, verify


def git(*args):
    return subprocess.check_output(["git", *args])


def stage(base, revision, destination, closing_issues):
    changed = [p.decode() for p in git("diff", "--no-renames", "--name-only", "-z", base, revision).split(b"\0") if p]
    result_paths = [p for p in changed if p.startswith("results/")]
    if result_paths and len(result_paths) != len(changed):
        raise ValueError("Submit results separately from changes to specifications, data, workflows or other files.")
    changed_targets = set()
    for path in result_paths:
        parts = path.split("/")
        if len(parts) != 3 or not SLUG.fullmatch(parts[1]):
            raise ValueError(f"Unknown result path: {path}")
        slug, filename = parts[1:]
        kind = specification(slug)["kind"]
        allowed = {"Solution.lean", "report.md"} if kind == "lean" else {"analysis.py", "report.md", "result.json"}
        if filename not in allowed:
            raise ValueError(f"Unexpected {kind} result file: {path}")
        changed_targets.add(slug)

    for issue in closing_issues:
        registered = {label["name"][7:] for label in issue["labels"]["nodes"] if label["name"].startswith("target:")}
        if registered - changed_targets:
            raise ValueError(f"Closing #{issue['number']} requires its own registered result.")
    if not changed_targets:
        return []

    for entry in git("ls-tree", "-r", "-z", revision, "--", "results").split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, kind, oid = metadata.split()
        pieces = name.decode().split("/")
        if (mode not in {b"100644", b"100755"} or kind != b"blob" or len(pieces) != 3
                or not SLUG.fullmatch(pieces[1]) or pieces[2] not in {"Solution.lean", "report.md", "result.json", "analysis.py"}):
            raise ValueError("Only regular research submission files are accepted.")
        path = destination / pieces[1] / pieces[2]
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as file:
            subprocess.run(["git", "cat-file", "blob", oid.decode()], stdout=file, check=True)
    # Recheck results that import any changed lemma, including transitive dependencies.
    impacted = set(changed_targets)
    remaining = {p.name for p in destination.iterdir() if p.is_dir()} - impacted
    while dependants := {name for name in remaining if impacted.intersection(specification(name).get("requires", []))}:
        impacted.update(dependants)
        remaining -= dependants
    return sorted(impacted)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=["stage", "verify"])
    parser.add_argument("directory", type=Path)
    parser.add_argument("--base")
    parser.add_argument("--revision")
    parser.add_argument("--closing", type=Path)
    args = parser.parse_args()
    manifest = args.directory / "targets.json"
    if args.operation == "stage":
        args.directory.mkdir(parents=True, exist_ok=True)
        targets = stage(args.base, args.revision, args.directory, json.loads(args.closing.read_text()))
        manifest.write_text(json.dumps(targets))
        if "GITHUB_OUTPUT" in os.environ:
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                print("lean=" + str(any(specification(t)["kind"] == "lean" for t in targets)).lower(), file=f)
    else:
        for name in json.loads(manifest.read_text()):
            verify(name, args.directory)
