"""Read reviewed question metadata and match it to the public GitHub issues."""
import re
import tomllib
from urllib.parse import urlparse

from .research import DOMAINS, LEVELS, TARGET

MARKER = re.compile(r"^<!-- openproof:catalog ([a-z0-9-]+(?:/[a-z0-9-]+)?) -->$", re.M)
END = "<!-- /openproof:catalog -->"


def load_catalog(research):
    questions = {}
    for file in sorted(research.glob("*/question.toml")):
        slug = file.parent.name
        question = tomllib.loads(file.read_text())
        sources = question["sources"]
        if (not TARGET.fullmatch(slug) or not (file.parent / "README.md").is_file()
                or not question["title"].strip() or not question["summary"].strip()
                or question["domain"] not in DOMAINS or question["difficulty"] not in LEVELS
                or question["classification"] not in {"open-problem", "exploratory"}
                or question["verification"] not in {"lean", "reproduction"}
                or not question["tasks"] or not sources
                or any(urlparse(s).scheme != "https" or not urlparse(s).hostname for s in sources)):
            raise ValueError(f"Invalid research question in {file}")
        ids = set()
        for task in question["tasks"]:
            if (not TARGET.fullmatch(task["id"]) or task["id"] in ids or not task["title"].strip()
                    or not task["goal"].strip() or task["difficulty"] not in LEVELS):
                raise ValueError(f"Invalid or duplicated starter task in {file}")
            ids.add(task["id"])
        questions[slug] = question
    return questions


def catalog_issues(issues):
    index = {}
    for issue in issues:
        if "pull_request" in issue or issue.get("author_association") not in {"OWNER", "MEMBER", "COLLABORATOR"}:
            continue
        match = MARKER.search(issue.get("body") or "")
        if match:
            if match[1] in index:
                raise ValueError(f"Duplicate catalog marker {match[1]}")
            index[match[1]] = issue
    return index
