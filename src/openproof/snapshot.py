"""Build a public, read-only view of research and its evidence."""
from collections import defaultdict
from datetime import datetime, timezone
import re
import tomllib

from .catalog import catalog_issues, load_catalog
from .research import LINK, PILOTS, TARGET, closes, label_value, parent_number, research_info, work_status
from .work import CLAIM, HANDOFF, active_claim


def result_status(root, issue, pr, files, statuses, reviews):
    """Check the submitted artifact, the exact revision and the independent review separately."""
    target = label_value(issue, "target")
    fallback = "closed" if pr["state"] == "closed" else "under-review"
    if not target or not TARGET.fullmatch(target) or pr["base"]["ref"] != "main":
        return fallback
    spec = root / "research" / target / "spec.toml"
    if not spec.is_file():
        return fallback
    kind = tomllib.loads(spec.read_text())["kind"]
    artifact = f"results/{target}/" + ("Solution.lean" if kind == "lean" else "result.json")
    check = next((s for s in statuses if s["context"] == "openproof/verify"), None)
    if (artifact not in files or not check or check["state"] != "success"
            or check["creator"]["login"] != "github-actions[bot]"):
        return fallback
    if pr["state"] == "open":
        return "verified"
    decisions = {}
    for review in reviews:
        if (review["commit_id"] == pr["head"]["sha"] and review["user"]["login"] != pr["user"]["login"]
                and review["author_association"] in {"OWNER", "COLLABORATOR", "MEMBER"}
                and review["state"] in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}):
            decisions[review["user"]["login"]] = review["state"]
    if pr.get("merged_at") and (root / artifact).is_file() and "APPROVED" in decisions.values():
        return "accepted"
    return fallback


def section(issue, name):
    body = (issue.get("body") or "").replace("\r\n", "\n")
    parts = re.split(r"(?m)^#{2,3} ", body)
    return next((p.partition("\n")[2].strip() for p in parts if p.startswith(name + "\n")), "")


def snapshot(root, gh, ref, offline=False):
    now = datetime.now(timezone.utc)

    def rows(path):
        return [] if offline else gh.api(path, pages=True)

    catalog = load_catalog(root / "research")
    issues = {i["number"]: i for i in rows("/issues?state=all&sort=created&direction=asc&per_page=100")
              if "pull_request" not in i}
    index = catalog_issues(issues.values())
    info = {n: research_info(i, issues) for n, i in issues.items()}
    slugs = {i["number"]: key for key, i in index.items() if key in catalog}
    for n, issue in issues.items():
        if info[n]["question"] == n and n not in slugs:
            pilot = label_value(issue, "target")
            slugs[n] = pilot if pilot in PILOTS and pilot not in slugs.values() else f"issue-{n}"
    comments = defaultdict(list)
    for c in rows("/issues/comments?per_page=100"):
        comments[int(c["issue_url"].rsplit("/", 1)[1])].append(c)
    submissions = defaultdict(list)
    activity = []
    people = {}

    def record(n, event, action, kind=None):
        login = event["user"]["login"]
        at = event.get("submitted_at") or event["created_at"]
        activity.append({"who": login, "action": action, "title": issues[n]["title"], "at": at,
                         "url": event["html_url"], "slug": slugs[info[n]["question"]]})
        person = people.setdefault(login, {"login": login, "contributions": 0, "reviews": 0,
                                          "handoffs": 0, "claims": 0, "last_active": at})
        if kind:
            person[kind] += 1
        person["last_active"] = max(at, person["last_active"])

    for pr in rows("/pulls?state=all&per_page=100"):
        linked = [n for n in dict.fromkeys(map(int, LINK.findall(pr["body"] or ""))) if n in issues]
        if not linked:
            continue
        number = pr["number"]
        reviews = rows(f"/pulls/{number}/reviews?per_page=100")
        files = {f["filename"] for f in rows(f"/pulls/{number}/files?per_page=100") if f["status"] != "removed"}
        statuses = rows(f"/commits/{pr['head']['sha']}/statuses?per_page=100")
        record(linked[0], pr, f"submitted #{number} for", "contributions")
        for review in reviews:
            if review.get("submitted_at"):
                if review["user"]["login"] == pr["user"]["login"]:
                    record(linked[0], review, f"commented on #{number} for")
                else:
                    record(linked[0], review, f"reviewed #{number} for", "reviews")
        for n in linked:
            submissions[n].append({"number": number, "title": pr["title"], "url": pr["html_url"],
                                   "state": pr["state"], "author": pr["user"]["login"],
                                   "completes": closes(pr["body"], n),
                                   "status": result_status(root, issues[n], pr, files, statuses, reviews)})

    def task(issue, entry, key):
        n = issue.get("number")
        notes, blockers = [], []
        if issue:
            record(n, issue, "opened")
            if issue.get("issue_dependencies_summary", {}).get("total_blocked_by"):
                blockers = rows(f"/issues/{n}/dependencies/blocked_by?per_page=100")
            for c in comments[n]:
                if c["body"].splitlines()[:1] == [CLAIM]:
                    record(n, c, "claimed", "claims")
                    continue
                if c["body"].splitlines()[:1] == [HANDOFF]:
                    record(n, c, "left a handoff on", "handoffs")
                notes.append({"who": c["user"]["login"], "body": c["body"], "url": c["html_url"],
                              "at": c["created_at"]})
        claim = active_claim(comments[n], now) if issue.get("state") == "open" else None
        status = work_status(issue, blockers, claim, submissions[n]) if issue else "proposed"
        return {"number": n, "id": key, "title": entry.get("title") or issue["title"],
                "goal": entry.get("goal") or section(issue, "Useful progress") or section(issue, "Question"),
                "difficulty": info.get(n, {}).get("difficulty") or entry.get("difficulty"),
                "status": status, "claim": claim, "url": issue.get("html_url"),
                "blockers": [b["number"] for b in blockers], "parent": parent_number(issue),
                "prs": submissions[n], "notes": notes}

    questions = []
    for slug in dict.fromkeys([*catalog, *slugs.values()]):
        root_number = next((n for n, value in slugs.items() if value == slug), None)
        issue = issues.get(root_number, {})
        entry = catalog.get(slug, {})
        tasks = [task(issue, entry, slug)]
        for starter in entry.get("tasks", []):
            child = index.get(slug + "/" + starter["id"], {})
            tasks.append(task(child, starter, starter["id"]))
        included = {t["number"] for t in tasks}
        for n, item in issues.items():
            if n not in included and info[n]["question"] == root_number:
                tasks.append(task(item, {}, f"issue-{n}"))
        classification = "demonstration" if slug in PILOTS else "community"
        spec = root / "research" / slug / "spec.toml"
        verification = tomllib.loads(spec.read_text())["kind"] if spec.is_file() else entry.get("verification")
        first = tasks[0]
        summary = entry.get("summary") or section(issue, "Question")
        if not summary or summary == first["title"]:
            summary = first["goal"]
        questions.append({"slug": slug, "number": root_number, "url": first["url"], "title": first["title"],
                          "summary": summary,
                          "domain": info.get(root_number, {}).get("domain") or entry.get("domain"),
                          "difficulty": first["difficulty"], "status": first["status"],
                          "classification": entry.get("classification", classification),
                          "verification": verification, "registered": spec.is_file(),
                          "sources": entry.get("sources", []), "tasks": tasks,
                          "spec_url": f"https://github.com/{gh.repo}/blob/{ref}/research/{slug}/README.md"
                          if entry or spec.is_file() else None})
    return {"repo": gh.repo, "generated_at": now.isoformat(), "questions": questions,
            "activity": sorted(activity, key=lambda e: e["at"], reverse=True),
            "contributors": sorted(people.values(), key=lambda p: p["last_active"], reverse=True)}
