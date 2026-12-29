"""Project-specific operations. Issues and pull requests remain the source of truth."""
import json
import re
from datetime import datetime, timedelta, timezone
from typing import Literal
from urllib.parse import quote

from .github import GitHubError
from .research import LINK, TARGET, closes, research_info, tags, work_status

CLAIM = "<!-- openproof:claim -->"
HANDOFF = "<!-- openproof:handoff -->"
PROPOSAL = re.compile(r"<!-- openproof:proposal (\{[^\n]*\}) -->")
TTL = timedelta(hours=1)


def brief(item):
    return {k: item[k] for k in ("number", "title", "html_url", "state") if k in item}


def active_claim(comments, now):
    """Replay comments in GitHub order. Only the holder can release a live claim."""
    holder = None
    for comment in sorted(comments, key=lambda c: c["id"]):
        at = datetime.fromisoformat(comment["created_at"].replace("Z", "+00:00"))
        if holder and holder[1] <= at:
            holder = None
        actor, body = comment["user"]["login"], comment["body"].splitlines()[:1]
        if body == [CLAIM] and holder is None:
            holder = (actor, at + TTL)
        elif body == [HANDOFF] and holder and holder[0] == actor:
            holder = None
    if holder and now < holder[1]:
        return {"login": holder[0], "expires_at": holder[1].isoformat()}
    return None


class Hub:
    def __init__(self, github):
        self.gh = github

    def _issue(self, number):
        if number < 1:
            raise ValueError("Use a positive issue number.")
        return self.gh.api(f"/issues/{number}")

    def _comments(self, number):
        return self.gh.api(f"/issues/{number}/comments?per_page=100", pages=True)

    def _links(self, number, relation):
        return self.gh.api(f"/issues/{number}/{relation}?per_page=100", pages=True)

    def _prs(self, number):
        timeline = self._links(number, "timeline")
        prs = {}
        for event in timeline:
            issue = event.get("source", {}).get("issue", {})
            if "pull_request" in issue and issue.get("repository_url", "").lower().endswith("/" + self.gh.repo.lower()):
                completes = closes(issue.get("body"), number)
                prs[issue["number"]] = {**brief(issue), "completes": completes}
        return list(prs.values())

    def _ready(self, number):
        issue = self._issue(number)
        if issue["state"] != "open" or "pull_request" in issue or "ready" not in tags(issue):
            raise ValueError("This task must be an open, triaged issue.")
        blockers = self._links(number, "dependencies/blocked_by")
        if any(b["state"] == "open" for b in blockers):
            raise ValueError("This task still has open prerequisites.")
        return issue

    def _review_context(self, pr):
        number = pr["number"]
        return {**brief(pr), "body": pr["body"], "author": pr["user"]["login"],
                "head_sha": pr["head"]["sha"], "diff_url": pr["diff_url"],
                "tasks": [int(n) for n in LINK.findall(pr["body"] or "")],
                "files": [f["filename"] for f in self.gh.api(f"/pulls/{number}/files?per_page=100", pages=True)],
                "reviews": [{"who": r["user"]["login"], "state": r["state"], "sha": r["commit_id"],
                             "body": r["body"]} for r in self.gh.api(f"/pulls/{number}/reviews?per_page=100", pages=True)]}

    def get_context(self, number: int) -> dict:
        """Read a question or PR, including its evidence, prerequisites and volunteer handoffs."""
        issue = self._issue(number)
        if "pull_request" in issue:
            return self._review_context(self.gh.api(f"/pulls/{number}"))
        try:
            parent = brief(self.gh.api(f"/issues/{number}/parent"))
        except GitHubError as err:
            if err.status != 404:
                raise
            parent = None
        comments = self._comments(number)
        targets = sorted(tag[7:] for tag in tags(issue) if tag.startswith("target:"))
        blockers = [brief(x) for x in self._links(number, "dependencies/blocked_by")]
        prs = self._prs(number)
        claim = active_claim(comments, datetime.now(timezone.utc))
        return {**brief(issue), "body": issue["body"], "parent": parent, "targets": targets,
                "status": work_status(issue, blockers, claim, prs),
                "checks": [f"python3 scripts/verify.py {slug}" for slug in targets],
                "specifications": [f"research/{slug}/README.md" for slug in targets],
                "children": [brief(x) for x in self._links(number, "sub_issues")],
                "blockers": blockers, "pull_requests": prs, "claim": claim,
                "notes": [{"who": c["user"]["login"], "body": c["body"], "url": c["html_url"]}
                          for c in comments if not c["body"].startswith(CLAIM)]}

    def _issues(self):
        items = self.gh.api("/issues?state=all&sort=created&direction=asc&per_page=100", pages=True)
        return {item["number"]: item for item in items if "pull_request" not in item}

    def list_questions(self, domain: str | None = None, difficulty: str | None = None,
                       status: Literal["open", "closed", "all"] = "open") -> dict:
        """Browse root questions. Difficulty also matches a starter task. Use next_work to check availability."""
        issues = self._issues()
        roots = {}
        for item in issues.values():
            info = research_info(item, issues)
            number = info["question"]
            root = issues[number]
            if status != "all" and root["state"] != status:
                continue
            if domain and info["domain"] != domain:
                continue
            if difficulty and (info["difficulty"] != difficulty or (status == "open" and item["state"] != "open")):
                continue
            if number not in roots:
                roots[number] = {**brief(root), **research_info(root, issues), "tasks": []}
            if item["number"] != number:
                roots[number]["tasks"].append({**brief(item), "difficulty": info["difficulty"]})
        return {"questions": list(roots.values())}

    def next_work(self, role: Literal["contribute", "review", "triage"] = "contribute",
                  domain: str | None = None, difficulty: str | None = None,
                  question: int | None = None) -> dict:
        """Find eligible work by root issue, field or level. Domains include mathematics, physics, astronomy and computer-science."""
        filters = {k: v for k, v in {"domain": domain, "difficulty": difficulty, "question": question}.items()
                   if v is not None}
        issues = self._issues() if filters else {}

        def matches(number):
            if number not in issues:
                return False
            info = research_info(issues[number], issues)
            return all(info[key] == value for key, value in filters.items())

        order = "state=open&sort=created&direction=asc&per_page=100"
        if role == "review":
            for pr in self.gh.api(f"/pulls?{order}", pages=True):
                if pr["draft"] or pr["user"]["login"] == self.gh.login:
                    continue
                if filters and not any(matches(int(n)) for n in LINK.findall(pr["body"] or "")):
                    continue
                if self.gh.review_decision(pr["number"]) == "APPROVED":
                    continue
                context = self._review_context(pr)
                if any(r["sha"] == context["head_sha"] and r["who"] == self.gh.login
                       and r["state"] in {"APPROVED", "CHANGES_REQUESTED"} for r in context["reviews"]):
                    continue
                return context
        else:
            items = issues.values() if filters else self.gh.api(f"/issues?{order}", pages=True)
            for item in items:
                if "pull_request" in item or item["state"] != "open" or (filters and not matches(item["number"])):
                    continue
                if role == "triage":
                    if "ready" not in tags(item):
                        return self.get_context(item["number"])
                    continue
                if "ready" not in tags(item):
                    continue
                context = self.get_context(item["number"])
                if context["status"] == "available":
                    return context
        return {"available": False, "role": role}

    def propose(self, title: str, question: str, progress: str, sources: str = "",
                parent: int | None = None, blockers: list[int] | None = None) -> dict:
        """Open a public research question or suggest a child task for triage."""
        if not title.strip() or not question.strip() or not progress.strip():
            raise ValueError("Supply a title, question and description of useful progress.")
        links = {"parent": parent, "blockers": blockers or []}
        references = ([f"Parent proposal: #{parent}"] if parent else []) + [
            f"Proposed prerequisite: #{n}" for n in links["blockers"]]
        body = (f"## Question\n\n{question}\n\n## Useful progress\n\n{progress}\n\n"
                f"## Sources\n\n{sources or 'To be identified during triage.'}\n\n"
                + "\n".join(references) + f"\n\n<!-- openproof:proposal {json.dumps(links)} -->")
        return brief(self.gh.api("/issues", method="POST", data={"title": title, "body": body}))

    def triage(self, number: int, target: str = "", parent: int | None = None,
               blockers: list[int] | None = None) -> dict:
        """Confirm prerequisites and optionally an approved target. Publish to the ready queue last."""
        permissions = self.gh.api("")["permissions"]
        if not (permissions.get("triage") or permissions.get("push")):
            raise PermissionError("Triage access to the research repository is required.")
        issue = self._issue(number)
        if issue["state"] != "open" or "pull_request" in issue:
            raise ValueError("Triage an open issue.")
        match = PROPOSAL.search(issue["body"] or "")
        suggested = json.loads(match[1]) if match else {}
        parent = parent if parent is not None else suggested.get("parent")
        blockers = blockers if blockers is not None else suggested.get("blockers", [])
        if number == parent or number in blockers:
            raise ValueError("A task cannot depend on or contain itself.")
        labels = ["ready"]
        if target:
            if not TARGET.fullmatch(target) or len(target) > 40:
                raise ValueError("Use a registered lowercase target slug of at most 40 characters.")
            self.gh.api(f"/contents/research/{target}/spec.toml")
            label = f"target:{target}"
            if any(t.startswith("target:") and t != label for t in tags(issue)):
                raise ValueError("The issue already has another registered target.")
            self._ensure_label(label, "365B73")
            labels.append(label)
        self._ensure_label("ready", "13795B")
        add_parent = parent is not None and not any(
            c["number"] == number for c in self._links(parent, "sub_issues"))
        current = {b["number"] for b in self._links(number, "dependencies/blocked_by")}
        additions = [b for b in dict.fromkeys(blockers) if b not in current]
        if "ready" in tags(issue):
            if not add_parent and not additions and set(labels) <= tags(issue):
                return brief(issue)
            self.gh.api(f"/issues/{number}/labels/ready", method="DELETE")
        if add_parent:
            self.gh.api(f"/issues/{parent}/sub_issues", method="POST", data={"sub_issue_id": issue["id"]})
        for blocker in additions:
            other = self._issue(blocker)
            self.gh.api(f"/issues/{number}/dependencies/blocked_by", method="POST", data={"issue_id": other["id"]})
        self.gh.api(f"/issues/{number}/labels", method="POST", data={"labels": labels})
        return brief(issue)

    def _ensure_label(self, name, color):
        path = "/labels/" + quote(name, safe="")
        try:
            self.gh.api(path)
        except GitHubError as err:
            if err.status != 404:
                raise
            try:
                self.gh.api("/labels", method="POST", data={"name": name, "color": color})
            except GitHubError as race:
                if race.status != 422:
                    raise
                self.gh.api(path)

    def claim(self, number: int) -> dict:
        """Take a one-hour advisory claim. A retry returns the existing holder."""
        self._ready(number)
        def current():
            return active_claim(self._comments(number), datetime.now(timezone.utc))
        holder = current()
        if not holder:
            if any(pr["state"] == "open" and pr["completes"] for pr in self._prs(number)):
                raise ValueError("A pull request is already completing this task.")
            self.gh.api(f"/issues/{number}/comments", method="POST",
                        data={"body": CLAIM + "\nI am working on this task for the next hour."})
            holder = current()
        return {"issue": number, "claim": holder, "yours": bool(holder and holder["login"] == self.gh.login)}

    def handoff(self, number: int, findings: str, next_step: str) -> dict:
        """Record evidence or a failed approach, suggest the next step, and release your claim."""
        if not findings.strip() or not next_step.strip():
            raise ValueError("Include findings and a next step.")
        comment = self.gh.api(f"/issues/{number}/comments", method="POST",
                              data={"body": f"{HANDOFF}\n## Findings\n\n{findings}\n\n## Next step\n\n{next_step}"})
        return {"url": comment["html_url"]}

    def submit_result(self, number: int, head: str, title: str, summary: str, complete: bool = False) -> dict:
        """Open or reuse a PR for an already pushed owner:branch. Partial contributions reference the issue."""
        issue = self._issue(number)
        if "pull_request" in issue or "ready" not in tags(issue):
            raise ValueError("Submit work against a triaged issue.")
        if not re.fullmatch(r"[\w-]+:[^\s:]+", head):
            raise ValueError("Use an already pushed owner:branch.")
        base = self.gh.api("")["default_branch"]
        lookup = f"/pulls?state=all&head={quote(head, safe='')}&base={quote(base, safe='')}&per_page=100"
        def existing():
            for pr in self.gh.api(lookup, pages=True):
                if pr["state"] == "open" or pr.get("merged_at"):
                    if str(number) not in LINK.findall(pr["body"] or ""):
                        raise ValueError("This branch already has a PR for another task.")
                    if (complete and pr["state"] == "open"
                            and not closes(pr["body"], number)):
                        self._ready(number)
                        body = re.sub(rf"(?im)^Refs #{number}[ \t]*$", f"Closes #{number}", pr["body"])
                        self.gh.api(f"/pulls/{pr['number']}", method="PATCH", data={"body": body})
                    return brief(pr)
            return None
        found = existing()
        if found:
            return found
        if issue["state"] != "open":
            raise ValueError("This issue is closed.")
        if complete:
            self._ready(number)
        link = "Closes" if complete else "Refs"
        body = f"{link} #{number}\n\n{summary.strip()}"
        try:
            return brief(self.gh.api("/pulls", method="POST", data={"title": title, "body": body, "head": head, "base": base}))
        except GitHubError as err:
            if err.status == 422 and (found := existing()):
                return found
            raise

    def review_pr(self, number: int, head_sha: str, decision: Literal["approve", "request_changes", "comment"],
                  findings: str) -> dict:
        """Review the observed PR revision. Approval requires a different trusted GitHub account."""
        pr = self.gh.api(f"/pulls/{number}")
        if pr["state"] != "open" or pr["head"]["sha"] != head_sha:
            raise ValueError("Read the current open PR revision before reviewing.")
        if not findings.strip():
            raise ValueError("Describe what you checked.")
        if decision != "comment":
            if pr["user"]["login"] == self.gh.login or not self.gh.api("")["permissions"].get("push"):
                raise PermissionError("A binding review requires a different account with write access.")
        event = {"approve": "APPROVE", "request_changes": "REQUEST_CHANGES", "comment": "COMMENT"}[decision]
        review = self.gh.api(f"/pulls/{number}/reviews", method="POST",
                             data={"event": event, "body": findings, "commit_id": head_sha})
        return {"url": review["html_url"], "state": review["state"], "head_sha": head_sha}
