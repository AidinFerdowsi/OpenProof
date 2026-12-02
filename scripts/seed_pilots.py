"""Register the demonstration issues. Run after the reviewed specifications are on main."""
import argparse

from openproof.github import GitHub
from openproof.work import Hub


def seed(repo):
    gh = GitHub(repo)
    hub = Hub(gh)
    issues = [i for i in gh.api("/issues?state=all&per_page=100", pages=True) if "pull_request" not in i]
    numbers = {}
    tasks = [
        ("triple-six", "Demonstration: six divides the product of three consecutive naturals", None),
        ("triple-even", "Prove that the product contains a factor of two", "triple-six"),
        ("triple-three", "Prove that the product contains a factor of three", "triple-six"),
        ("triple-reduction", "Show that the two child claims imply divisibility by six", "triple-six"),
        ("pendulum", "Demonstration: compare the measured pendulum periods with the small-angle prediction", None),
    ]
    for slug, question, parent in tasks:
        marker = f"<!-- openproof:pilot {slug} -->"
        existing = next((i for i in issues if marker in (i["body"] or "")), None)
        if existing:
            numbers[slug] = existing["number"]
        else:
            source = f"https://github.com/{repo}/blob/main/research/{slug}/README.md"
            progress = ("Reproduce the measurements and interpret the result under the registered protocol."
                        if slug == "pendulum" else "A proof of the registered Lean statement accepted by the comparator.")
            numbers[slug] = hub.propose(question, question, progress, f"{source}\n\n{marker}",
                                       parent=numbers.get(parent))["number"]
    for slug, _, parent in tasks:
        number = numbers[slug]
        if gh.api(f"/issues/{number}")["state"] == "open":
            needs = [numbers[n] for n in ("triple-even", "triple-three", "triple-reduction")] if slug == "triple-six" else []
            hub.triage(number, slug, numbers.get(parent), needs)
        print(f"{slug}: https://github.com/{repo}/issues/{number}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True)
    seed(parser.parse_args().repo)
