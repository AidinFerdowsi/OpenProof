"""Research metadata and queue decisions shared by MCP and the public site."""
import re

DOMAINS = ("mathematics", "physics", "astronomy", "computer-science")
LEVELS = ("beginner", "intermediate", "advanced")
PILOTS = {"pendulum": "physics", "triple-six": "mathematics"}
TARGET = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
LINK = re.compile(r"^(?:Refs|Closes) #(\d+)\s*$", re.MULTILINE | re.IGNORECASE)


def tags(issue):
    return {label["name"] for label in issue["labels"]}


def label_value(issue, key):
    prefix = key + ":"
    return next((label[len(prefix):] for label in tags(issue) if label.startswith(prefix)), None)


def parent_number(issue):
    url = issue.get("parent_issue_url")
    if not url or not url.startswith(issue["repository_url"] + "/issues/"):
        return None
    return int(url.rsplit("/", 1)[1])


def research_info(issue, issues):
    """Inherit the field and default difficulty from the root, including for pre-v0.2 pilots."""
    root = issue
    while parent_number(root) in issues:
        root = issues[parent_number(root)]
    pilot = label_value(root, "target")
    domain = label_value(issue, "domain") or label_value(root, "domain") or PILOTS.get(pilot)
    difficulty = label_value(issue, "difficulty") or label_value(root, "difficulty")
    if not difficulty and pilot in PILOTS:
        difficulty = "beginner"
    return {"question": root["number"], "domain": domain, "difficulty": difficulty}


def closes(body, number):
    return bool(re.search(rf"(?im)^Closes #{number}\s*$", body or ""))


def work_status(issue, blockers, claim, pull_requests):
    """Only a matching result can grant a research outcome. A closed issue alone is administrative."""
    completing = [pr for pr in pull_requests if pr["completes"]]
    if issue["state"] == "closed":
        if any(p.get("status") == "accepted" for p in completing):
            return "inconclusive" if "inconclusive" in tags(issue) else "accepted"
        return "closed"
    if "ready" not in tags(issue):
        return "proposed"
    if any(b["state"] == "open" for b in blockers):
        return "blocked"
    if any(p["state"] == "open" and p.get("status") == "verified" for p in completing):
        return "verified"
    if any(p["state"] == "open" for p in completing):
        return "under-review"
    if claim:
        return "in-progress"
    return "available"
