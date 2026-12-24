#!/usr/bin/env python3
"""Reads tickets from a local Plane and posts QA results back to them.

  plane.py setup                          save your Plane address and API key (run this yourself)
  plane.py check                          is Plane connected?
  plane.py queue TRIP                     list the tickets waiting in the QA column
  plane.py pick TRIP-1                    print a ticket for QA, only if it's in the QA column
  plane.py read TRIP-1                    print a ticket, whichever column it's in
  plane.py post TRIP-1 reports/TRIP-1     show what would be posted
  plane.py post TRIP-1 reports/TRIP-1 --send   post the result and attach the screenshots

The key is kept outside the repo and is only ever sent to Plane on this machine.
"""
import getpass, html, json, os, re, struct, sys, urllib.error, urllib.request, uuid
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

CONFIG = Path(os.environ.get("PLANE_CONFIG", "~/.config/compass-demo/plane.json")).expanduser()
VERDICTS = {"pass": "Pass", "fail": "Fail", "person": "Needs a person", "blocked": "Blocked"}
MAX_FILE = 5 * 1024 * 1024
QA_COLUMN = "QA"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect)


def local(url):
    if urlparse(url).hostname not in ("127.0.0.1", "localhost", "::1"):
        sys.exit("Stopped: Plane must be on this machine, but the address was " + (urlparse(url).hostname or url))
    return url


def send(request):
    try:
        with OPENER.open(request, timeout=30) as r:
            body = r.read()
            return json.loads(body) if body[:1] in (b"{", b"[") else None
    except urllib.error.HTTPError as e:
        hint = {401: "the API key was refused", 403: "this key isn't allowed to do that", 404: "not found",
                429: "too many requests, wait a minute"}.get(e.code, e.read().decode(errors="replace")[:300])
        sys.exit(f"Plane answered {e.code}: {hint}")
    except OSError as e:
        sys.exit(f"Can't reach Plane ({e}). Is Docker running?")


class Plane:
    def __init__(self, config):
        self.base = local(config["url"])
        self.key = config["key"]
        self.space = f"/workspaces/{config['workspace']}"

    def call(self, method, path, data=None):
        body = None if data is None else json.dumps(data).encode()
        return send(urllib.request.Request(self.base + "/api/v1" + path, body, method=method,
                    headers={"X-Api-Key": self.key, "Content-Type": "application/json"}))

    def ticket(self, ticket_id):
        if not re.fullmatch(r"[A-Za-z0-9]+-\d+", ticket_id):
            sys.exit(f"'{ticket_id}' isn't a ticket id like TRIP-1")
        return self.call("GET", f"{self.space}/work-items/{ticket_id}/")

    def every(self, path):
        """All the rows of a list, however many pages it has."""
        rows, cursor = [], ""
        while True:
            page = self.call("GET", f"{path}?per_page=100{cursor}")
            if not isinstance(page, dict):
                return rows + (page or [])
            rows += page["results"]
            if not page.get("next_page_results"):
                return rows
            cursor = f"&cursor={page['next_cursor']}"

    def project_path(self, item):
        project = item["project"]["id"] if isinstance(item["project"], dict) else item["project"]
        return f"{self.space}/projects/{project}"

    def column(self, item):
        state = item["state"]["id"] if isinstance(item["state"], dict) else item["state"]
        return next((s["name"] for s in self.every(self.project_path(item) + "/states/") if s["id"] == state), "unknown")

    def queue(self, identifier):
        project = next((p for p in self.every(f"{self.space}/projects/") if p["identifier"].upper() == identifier.upper()), None)
        if not project:
            sys.exit(f"There's no project {identifier} in Plane.")
        path = f"{self.space}/projects/{project['id']}"
        waiting = {s["id"] for s in self.every(path + "/states/") if is_qa(s["name"])}
        if not waiting:
            sys.exit(f"The {project['name']} board has no {QA_COLUMN} column.")
        found = [i for i in self.every(path + "/work-items/") if (i["state"]["id"] if isinstance(i["state"], dict) else i["state"]) in waiting]
        return [f"{project['identifier']}-{i['sequence_id']}: {i['name']}" for i in sorted(found, key=lambda i: i["sequence_id"])]

    def item_path(self, item):
        return f"{self.project_path(item)}/work-items/{item['id']}"

    def attach(self, item, name, content):
        path = self.item_path(item) + "/attachments/"
        made = self.call("POST", path, {"name": name, "type": "image/png", "size": len(content)})
        upload, mark = made["upload_data"], uuid.uuid4().hex
        parts = b"".join(f'--{mark}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
                         for k, v in upload["fields"].items())
        parts += (f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
                  "Content-Type: image/png\r\n\r\n").encode() + content + f"\r\n--{mark}--\r\n".encode()
        send(urllib.request.Request(local(upload["url"]), parts, method="POST",
             headers={"Content-Type": f"multipart/form-data; boundary={mark}"}))
        self.call("PATCH", f"{path}{made['asset_id']}/", {"is_uploaded": True})
        return made["asset_id"]


def is_qa(name):
    return name.strip().lower() == QA_COLUMN.lower()


class ToText(HTMLParser):
    """Turns a ticket's description into plain text, keeping list numbers."""
    def __init__(self):
        super().__init__()
        self.out, self.lists = [], []

    def handle_starttag(self, tag, attrs):
        if tag in ("ol", "ul"):
            self.lists.append(int(dict(attrs).get("start") or 1) if tag == "ol" else None)
        elif tag == "li":
            n = self.lists[-1] if self.lists else None
            self.out.append("\n- " if n is None else f"\n{n}. ")
            if n is not None:
                self.lists[-1] += 1
        elif re.fullmatch(r"h[1-6]", tag):
            self.out.append("\n\n## ")
        elif tag == "br" or (tag in ("p", "div") and not self.lists):
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("ol", "ul") and self.lists:
            self.lists.pop()
            self.out.append("\n")

    def handle_data(self, data):
        self.out.append(data)

    @classmethod
    def convert(cls, source):
        parser = cls()
        parser.feed(source or "")
        return re.sub(r"\n{3,}", "\n\n", "".join(parser.out)).strip()


def text(value):
    """Safe text, with web addresses you can click."""
    return re.sub(r"https?://[^\s<>()]*[^\s<>().,;:]", lambda m: f'<a href="{m[0]}" target="_blank">{m[0]}</a>', html.escape(str(value or "")))


def caption(shot):
    """ac3-order-after-undo.png becomes 'Criterion 3: order after undo'."""
    found = re.match(r"ac(\d+)-(.+)", shot.stem)
    return f"Criterion {found[1]}: {found[2].replace('-', ' ')}" if found else shot.stem.replace("-", " ")


def picture(shot, asset):
    width, height = struct.unpack(">II", shot.read_bytes()[16:24])
    shown = 170  # three fit across a comment
    return (f'<image-component src="{asset}" id="{uuid.uuid4()}" width="{shown}px" height="{round(shown * height / width)}px" '
            f'aspectRatio="{width / height:.4f}" alignment="left" status="uploaded"></image-component>')


def table(rows, widths, head=None):
    row = lambda cells, tag: "<tr>" + "".join(f'<{tag} colwidth="{w}">{c}</{tag}>' for c, w in zip(cells, widths)) + "</tr>"
    return "<table><tbody>" + (row(head, "th") if head else "") + "".join(row(r, "td") for r in rows) + "</tbody></table>"


def comment(data, assets):
    """The report as one comment. assets maps each screenshot to its id in Plane."""
    e, p = text, lambda x: f"<p>{x}</p>"
    out = p(f"<strong>QA report</strong> by Claude, commit {e(data['commit'])}, {e(data['device'])}") + p(e(data["summary"]))
    out += table([(p(f"<strong>{VERDICTS[c['verdict']]}</strong>"), p(f"{e(c['id'])}. {e(c['text'])}"), p(e(c.get("found")))) for c in data["criteria"]],
                 (95, 195, 305), [p("Result"), p("Criterion"), p("What happened")])
    for n, b in enumerate(data.get("bugs", []), 1):
        out += p(f"<strong>Bug {n}: {e(b['title'])}</strong> ({e(b.get('how_often'))})")
        out += "<ol>" + "".join(f"<li>{p(e(x))}</li>" for x in b.get("steps", [])) + "</ol>"
        out += p(f"<strong>Expected:</strong> {e(b.get('expected'))}") + p(f"<strong>Actual:</strong> {e(b.get('actual'))}")
    for title, lines in (
        ("Tests the developer needs to add", [f"Criterion {e(t['criterion'])} ({e(t['level'])}): {e(t['should_check'])}" for t in data.get("tests_needed", [])]),
        ("For a person to judge", [f"Criterion {e(q['criterion'])}: {e(q['question'])}" for q in data.get("for_a_person", [])]),
        ("Also noticed", [e(x) for x in data.get("also_noticed", [])]),
    ):
        if lines:
            out += p(f"<strong>{title}</strong>") + "<ul>" + "".join(f"<li>{p(x)}</li>" for x in lines) + "</ul>"
    if assets:
        cells = [p(e(caption(s))) + picture(s, a) for s, a in assets.items()]
        out += p("<strong>Screenshots</strong>")
        out += table([cells[i:i + 3] + [p("")] * (3 - len(cells[i:i + 3])) for i in range(0, len(cells), 3)], (198, 198, 198))
    return out


def load():
    if not CONFIG.is_file():
        sys.exit("Plane isn't connected. Run the setup command yourself: plane.py setup")
    return Plane(json.loads(CONFIG.read_text()))


def setup():
    if not sys.stdin.isatty():
        sys.exit("Run setup yourself in a terminal, so your key stays private.")
    page = urlparse(local(input("Paste the address of any page in your Plane workspace: ").strip()))
    workspace = page.path.strip("/").split("/")[0]
    if not workspace:
        sys.exit("That address has no workspace in it. Open a project first, then copy the address.")
    config = {"url": f"{page.scheme}://{page.netloc}", "workspace": workspace,
              "key": getpass.getpass("Paste your API key (it stays hidden): ").strip()}
    Plane(config).call("GET", f"/workspaces/{workspace}/projects/")
    CONFIG.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with os.fdopen(os.open(CONFIG, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(config, f)
    CONFIG.chmod(0o600)
    print(f"Connected to workspace '{workspace}'.")


def main():
    args = [a for a in sys.argv[1:] if a != "--send"]
    if args == ["setup"]:
        setup()
    elif args == ["check"]:
        plane = load()
        found = plane.call("GET", f"{plane.space}/projects/")
        found = found.get("results", found) if isinstance(found, dict) else found
        print("Connected. Projects: " + (", ".join(f"{p['name']} ({p['identifier']})" for p in found) or "none yet"))
    elif len(args) == 2 and args[0] == "queue":
        print("\n".join(load().queue(args[1])) or f"Nothing is waiting in {QA_COLUMN}.")
    elif len(args) == 2 and args[0] in ("read", "pick"):
        plane = load()
        item = plane.ticket(args[1])
        if args[0] == "pick" and not is_qa(column := plane.column(item)):
            sys.exit(f"Stopped: {args[1].upper()} is in '{column}', not '{QA_COLUMN}'. Move it to {QA_COLUMN} on the board when it's ready to test.")
        print(f"# {args[1].upper()}: {item['name']}\n\n{ToText.convert(item.get('description_html'))}")
    elif len(args) == 3 and args[0] == "post":
        folder = Path(args[2])
        data = json.loads((folder / "results.json").read_text())
        if data["ticket"].upper() != args[1].upper():
            sys.exit(f"That report is for {data['ticket']}, not {args[1]}")
        screens = list(dict.fromkeys(folder / s for c in data["criteria"] for s in c.get("screens", [])))
        for s in screens:
            if folder.resolve() not in s.resolve().parents or s.read_bytes()[:4] != b"\x89PNG" or s.stat().st_size > MAX_FILE:
                sys.exit(f"{s} must be a PNG under 5 MB inside {folder}")
        plane = load()
        item = plane.ticket(args[1])
        print(f"Ticket: {args[1].upper()}: {item['name']}\n\n{ToText.convert(comment(data, {}))}\n\nScreenshots: " + ", ".join(s.name for s in screens))
        if "--send" not in sys.argv:
            print("\nNothing was sent. Add --send to post it.")
            return
        assets = {s: plane.attach(item, s.name, s.read_bytes()) for s in screens}
        plane.call("POST", plane.item_path(item) + "/comments/", {"comment_html": comment(data, assets)})
        print(f"\nPosted, with {len(screens)} screenshots.")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
