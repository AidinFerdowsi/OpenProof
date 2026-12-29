"""Publish question issues and starter tasks, preserving discussions and manual status changes."""
import argparse
from pathlib import Path
import time

from openproof.catalog import END, MARKER, catalog_issues, load_catalog
from openproof.github import GitHub
from openproof.research import parent_number, tags

ROOT = Path(__file__).resolve().parents[1]


def entries(questions, repo, ref):
    for slug, question in questions.items():
        source = f"https://github.com/{repo}/blob/{ref}/research/{slug}/README.md"
        for item in [question, *question["tasks"]]:
            child = "id" in item
            key = f"{slug}/{item['id']}" if child else slug
            goal = item["goal"] if child else question["summary"]
            heading = "Useful progress" if child else question["classification"].replace("-", " ").capitalize()
            block = (f"<!-- openproof:catalog {key} -->\n## {heading}\n\n{goal}\n\n"
                     f"[Research method and sources]({source})\n{END}")
            labels = ["domain:" + question["domain"], "difficulty:" + item["difficulty"]]
            yield key, item["title"], block, labels


def sync(gh, questions, ref, *, apply=False):
    issues = gh.api("/issues?state=all&per_page=100", pages=True)
    known = catalog_issues(issues)
    labels = {row["name"] for row in gh.api("/labels?per_page=100", pages=True)}
    writes = 0

    def write(path, method, data):
        nonlocal writes
        if writes:
            time.sleep(1)
        writes += 1
        return gh.api(path, method=method, data=data)

    for key, title, block, metadata in entries(questions, gh.repo, ref):
        issue = known.get(key)
        root, _, child = key.partition("/")
        parent = known.get(root) if child else None
        if issue:
            body = issue["body"]
            start = MARKER.search(body).start()
            end = body.index(END, start) + len(END)
            body = body[:start] + block + body[end:]
            if parent_number(issue) and (not parent or parent_number(issue) != parent["number"]):
                raise ValueError(f"Check the existing parent of #{issue['number']} before syncing {key}")
            if body != issue["body"] or title != issue["title"]:
                print("Update", key, flush=True)
                if apply:
                    write(f"/issues/{issue['number']}", "PATCH", {"title": title, "body": body})
        else:
            print("Create", key, flush=True)
            if not apply:
                continue
            issue = write("/issues", "POST", {"title": title, "body": block})
            known[key] = issue
        if child and not parent_number(issue):
            print("Link", key, flush=True)
            if apply:
                write(f"/issues/{parent['number']}/sub_issues", "POST", {"sub_issue_id": issue["id"]})
        current = tags(issue)
        desired = {tag for tag in current if not tag.startswith(("domain:", "difficulty:"))}
        # New catalog entries become available only after their parent relationship exists.
        if not any(tag.startswith("domain:") for tag in current) and issue["state"] == "open":
            desired.add("ready")
        desired.update(metadata)
        if desired != current:
            print("Label", key, flush=True)
            if apply:
                for name in sorted(desired - labels):
                    write("/labels", "POST", {"name": name, "color": "365B73"})
                    labels.add(name)
                write(f"/issues/{issue['number']}/labels", "PUT", {"labels": sorted(desired)})
    return writes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--ref", default="main", help="Published branch, tag or commit containing the catalog")
    parser.add_argument("--apply", action="store_true", help="Create and update issues. The default is a preview.")
    args = parser.parse_args()
    catalog = load_catalog(ROOT / "research")
    print(f"{len(catalog)} questions, {sum(len(q['tasks']) for q in catalog.values())} starter tasks")
    changes = sync(GitHub(args.repo), catalog, args.ref, apply=args.apply)
    print(f"{changes} GitHub writes")
