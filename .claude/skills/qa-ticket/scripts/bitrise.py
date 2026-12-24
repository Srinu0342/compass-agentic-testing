#!/usr/bin/env python3
"""Runs tests on an iPhone simulator at Bitrise and brings the results back.

  bitrise.py setup                                 save your Bitrise token (run this yourself)
  bitrise.py check                                 is Bitrise connected?
  bitrise.py tests --branch NAME                   run the integration tests on a branch
  bitrise.py explore FLOWS OUT [--branch NAME]     run the QA flows in folder FLOWS, save results in OUT
  bitrise.py fetch BUILD OUT                       wait for a build that was already started

Each run uses Bitrise credits. The token is kept outside the repo and is only sent to Bitrise.
"""
import argparse, base64, getpass, io, json, os, re, sys, tarfile, time, urllib.error, urllib.request
from pathlib import Path

API = "https://api.bitrise.io/v0.1"
CONFIG = Path(os.environ.get("BITRISE_CONFIG", "~/.config/compass-demo/bitrise.json")).expanduser()
STATUS = {0: "running", 1: "passed", 2: "failed", 3: "stopped", 4: "stopped"}
MAX_FLOWS = 15000  # Bitrise limits the size of a value sent with a build
MAX_MINUTES = 25


def request(url, token=None, data=None):
    # Download links are signed, so they refuse a request with extra headers.
    headers = {} if data is None else {"Content-Type": "application/json"}
    if token:
        if not url.startswith(API + "/"):
            sys.exit("Stopped: the token may only be sent to Bitrise.")
        headers["Authorization"] = token
    body = None if data is None else json.dumps(data).encode()
    with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=60) as r:
        return r.read()


class Bitrise:
    def __init__(self, config):
        self.token, self.app = config["token"], config["app"]

    def call(self, path="", data=None):
        try:
            return json.loads(request(f"{API}/apps/{self.app}{path}", self.token, data))
        except urllib.error.HTTPError as e:
            hint = {401: "the token was refused", 403: "this token isn't allowed to do that", 404: "not found"}
            sys.exit(f"Bitrise answered {e.code}: {hint.get(e.code) or e.read().decode(errors='replace')[:300]}")

    def start(self, workflow, branch, env=None):
        params = {"branch": branch, "workflow_id": workflow}
        if env:
            params["environments"] = [{"key": k, "value": v, "is_expand": False} for k, v in env.items()]
        answer = self.call("/builds", {"hook_info": {"type": "bitrise"}, "build_params": params})
        build = (answer.get("results") or [answer])[0]
        if not build.get("build_slug"):
            sys.exit(f"Bitrise didn't start the build: {build.get('message') or answer.get('message')}")
        print(f"Started {workflow} on {branch}: {build['build_url']}\nBuild id: {build['build_slug']}", flush=True)
        return build["build_slug"]

    def finish(self, slug, out):
        """Waits for a build and downloads what it saved."""
        started = time.time()
        while True:
            try:
                build = self.call(f"/builds/{slug}")["data"]
            except OSError as e:  # a brief network problem shouldn't lose the build
                print(f"  can't reach Bitrise ({e}), trying again", flush=True)
                build = {"status": 0}
            if build["status"] != 0:
                break
            if time.time() - started > MAX_MINUTES * 60:
                sys.exit(f"Still running after {MAX_MINUTES} minutes. Later, run: bitrise.py fetch {slug} {out}")
            time.sleep(10)
        out.mkdir(parents=True, exist_ok=True)
        files, page = [], ""
        while True:
            answer = self.call(f"/builds/{slug}/artifacts?limit=50{page}")
            files += answer["data"]
            following = (answer.get("paging") or {}).get("next")
            if not following:
                break
            page = f"&next={following}"
        for f in files:
            name = re.sub(r"[^\w. -]", "_", Path(f["title"]).name)
            detail = self.call(f"/builds/{slug}/artifacts/{f['slug']}")["data"]
            (out / name).write_bytes(request(detail["expiring_download_url"]))
        info = {"build": build.get("build_number"), "url": f"https://app.bitrise.io/build/{slug}",
                "status": STATUS.get(build["status"], "unknown"), "branch": build.get("branch"),
                "commit": (build.get("commit_hash") or "")[:7], "credits": build.get("credit_cost"),
                "minutes": round((time.time() - started) / 60, 1), "files": sorted(p.name for p in out.iterdir())}
        (out / "build.json").write_text(json.dumps(info, indent=2))
        print(json.dumps(info, indent=2))
        return info["status"] == "passed"


def load():
    if not CONFIG.is_file():
        sys.exit("Bitrise isn't connected. Run the setup command yourself: bitrise.py setup")
    return Bitrise(json.loads(CONFIG.read_text()))


def setup():
    if not sys.stdin.isatty():
        sys.exit("Run setup yourself in a terminal, so your token stays private.")
    found = re.search(r"/app/([0-9a-f-]{16,})", input("Paste the address of your project's page on Bitrise: "))
    if not found:
        sys.exit("That address should look like https://app.bitrise.io/app/...")
    config = {"app": found[1], "token": getpass.getpass("Paste your access token (it stays hidden): ").strip()}
    name = Bitrise(config).call()["data"]["title"]
    CONFIG.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with os.fdopen(os.open(CONFIG, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(config, f)
    CONFIG.chmod(0o600)
    print(f"Connected to '{name}'.")


def pack(folder):
    flows = sorted(folder.glob("*.yaml"))
    if not flows:
        sys.exit(f"No .yaml flows in {folder}")
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for flow in flows:
            if not re.fullmatch(r"[a-z0-9-]+\.yaml", flow.name) or flow.is_symlink():
                sys.exit(f"{flow.name}: use only small letters, numbers and dashes in flow names")
            if "\n---" not in flow.read_text():
                sys.exit(f"{flow.name}: a flow needs a header with appId, then a line with ---")
            tar.add(flow, arcname=flow.name)
    packed = base64.b64encode(buffer.getvalue()).decode()
    if len(packed) > MAX_FLOWS:
        sys.exit("These flows are too big to send together. Use fewer or shorter ones.")
    print(f"Sending {len(flows)} flows: " + ", ".join(f.stem for f in flows))
    return packed


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("setup")
    sub.add_parser("check")
    tests = sub.add_parser("tests")
    tests.add_argument("--branch", required=True)
    tests.add_argument("--out", type=Path, default=Path("reports/bitrise-tests"))
    explore = sub.add_parser("explore")
    explore.add_argument("flows", type=Path)
    explore.add_argument("out", type=Path)
    explore.add_argument("--branch", default="main")
    fetch = sub.add_parser("fetch")
    fetch.add_argument("build")
    fetch.add_argument("out", type=Path)
    args = parser.parse_args()

    if args.command == "setup":
        return setup()
    if args.command == "check":
        print(f"Connected to '{load().call()['data']['title']}'.")
        return
    if args.command == "explore":
        flows = pack(args.flows)  # check the flows before anything is spent
        bitrise = load()
        slug = bitrise.start("qa-explore", args.branch, {"QA_FLOWS": flows})
    elif args.command == "tests":
        bitrise = load()
        slug = bitrise.start("ios-integration-tests", args.branch)
    else:
        bitrise, slug = load(), args.build
        if not re.fullmatch(r"[0-9a-f-]{16,}", slug):
            sys.exit("That isn't a build id.")
    if not bitrise.finish(slug, args.out):
        sys.exit(1)


if __name__ == "__main__":
    main()
