"""Install the volunteer skill and user-scoped MCP server in a supported client."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib


REPO = "AidinFerdowsi/OpenProof"
SERVER = ["uvx", "--from", f"git+https://github.com/{REPO}.git@v0.2.0",
          "openproof-mcp", "--repo", REPO]


def skill_bytes():
    bundled = Path(__file__).with_name("SKILL.md")
    if bundled.is_file():
        return bundled.read_bytes()
    return (bundled.parents[2] / "skills/openproof/SKILL.md").read_bytes()


def client_settings(client):
    home = Path.home()
    if client == "codex":
        config = Path(os.getenv("CODEX_HOME", home / ".codex")) / "config.toml"
        settings = tomllib.loads(config.read_text(encoding="utf-8")) if config.exists() else {}
        return home / ".agents", settings.get("mcp_servers", {}).get("openproof")
    root = Path(os.getenv("CLAUDE_CONFIG_DIR", home / ".claude"))
    config = root / ".claude.json" if os.getenv("CLAUDE_CONFIG_DIR") else home / ".claude.json"
    settings = json.loads(config.read_text(encoding="utf-8")) if config.exists() else {}
    return root, settings.get("mcpServers", {}).get("openproof")


def install(client):
    missing = [program for program in ("git", "gh", "uvx", client) if not shutil.which(program)]
    if missing:
        raise ValueError("Install these commands and retry: " + ", ".join(missing))
    auth = subprocess.run(["gh", "api", "--hostname", "github.com", "user", "--jq", ".login"],
                          capture_output=True, text=True, timeout=30)
    if auth.returncode:
        raise ValueError("Check GitHub connectivity and run gh auth login --hostname github.com.")

    root, existing = client_settings(client)
    path = root / "skills/openproof/SKILL.md"
    content = skill_bytes()
    if path.exists() and path.read_bytes() != content:
        raise ValueError(f"An existing skill differs at {path}. Back it up or move it before installing.")
    if existing is None:
        options = ["--scope", "user", "--transport", "stdio"] if client == "claude" else []
        subprocess.run([client, "mcp", "add", *options, "openproof", "--", *SERVER], check=True, timeout=60)
    elif (existing.get("command") != SERVER[0] or existing.get("args", []) != SERVER[1:]
          or existing.get("enabled") is False):
        raise ValueError(f"Review the existing openproof server with {client} mcp get openproof before installing.")

    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(content)
    prompt = "$openproof" if client == "codex" else "/openproof"
    print(f"OpenProof installed at {path}. Start a fresh session and try {prompt} find one available task.")
    if sys.platform != "linux" or not all(shutil.which(tool) for tool in ("lake", "bwrap")):
        print("For Lean verification, use GitHub checks or Linux with Lake and bubblewrap.")
    if not shutil.which("docker"):
        print("For empirical reruns, use GitHub checks or install Docker.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=["codex", "claude"])
    try:
        install(parser.parse_args().client)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f"OpenProof installation failed: {error}\n")
