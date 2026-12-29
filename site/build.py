"""Generate the static GitHub Pages project site."""
import argparse
import json
from pathlib import Path
import shutil

from openproof.github import GitHub
from openproof.snapshot import snapshot

SITE = Path(__file__).resolve().parent


def render(data, output):
    template = (SITE / "templates/index.html").read_text()
    (output / "data").mkdir(parents=True, exist_ok=True)
    (output / "data/catalog.json").write_text(json.dumps(data, ensure_ascii=False))
    shutil.copytree(SITE / "assets", output / "assets", dirs_exist_ok=True)

    def page(path, name, slug=""):
        directory = output / path
        directory.mkdir(parents=True, exist_ok=True)
        base = "../" * len(Path(path).parts) or "./"
        html = template.replace("__PAGE__", name).replace("__BASE__", base).replace("__SLUG__", slug)
        (directory / "index.html").write_text(html)

    page("", "home")
    for section in ("research", "contributors", "activity", "get-started"):
        page(section, section)
    for question in data["questions"]:
        slug = question["slug"]
        page("research/" + slug, "detail", slug)
    print(f"Built {len(data['questions'])} question pages in {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default="AidinFerdowsi/OpenProof")
    parser.add_argument("--ref", default="main")
    parser.add_argument("--offline", action="store_true", help="Preview the catalog without GitHub activity")
    parser.add_argument("--output", type=Path, default=SITE.parent / "dist")
    args = parser.parse_args()
    render(snapshot(SITE.parent, GitHub(args.repo), args.ref, args.offline), args.output)
