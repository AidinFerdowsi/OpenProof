"""A small authenticated REST client backed by the volunteer's GitHub CLI."""
import json
import re
import subprocess


class GitHubError(RuntimeError):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


class GitHub:
    def __init__(self, repo):
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or ".." in repo:
            raise ValueError("Use an OWNER/REPO on github.com.")
        self.repo = repo
        self._login = None

    def api(self, path, *, method="GET", data=None, pages=False):
        endpoint = path if path == "/user" else f"/repos/{self.repo}{path}"
        return self._request(endpoint, method, data, pages)

    def review_decision(self, number):
        owner, name = self.repo.split("/")
        query = """query($owner:String!,$name:String!,$n:Int!) {
          repository(owner:$owner,name:$name) { pullRequest(number:$n) { reviewDecision } }
        }"""
        value = self._request("graphql", "POST", {"query": query, "variables": {
            "owner": owner, "name": name, "n": number}}, False)
        return value["data"]["repository"]["pullRequest"]["reviewDecision"]

    def _request(self, endpoint, method, data, pages):
        args = ["gh", "api", "--hostname", "github.com", "--method", method, endpoint]
        if pages:
            args.extend(["--paginate", "--slurp"])
        if data is not None:
            args.extend(["--input", "-"])
        try:
            result = subprocess.run(args, input=json.dumps(data) if data is not None else None,
                                    capture_output=True, text=True, timeout=120)
        except FileNotFoundError as err:
            raise GitHubError("Install GitHub CLI (gh) and run gh auth login.") from err
        if result.returncode:
            message = result.stderr.strip()
            match = re.search(r"HTTP (\d{3})", message)
            raise GitHubError(message, int(match[1]) if match else None)
        value = json.loads(result.stdout) if result.stdout.strip() else None
        return [item for page in value for item in page] if pages else value

    @property
    def login(self):
        if self._login is None:
            self._login = self.api("/user")["login"]
        return self._login
