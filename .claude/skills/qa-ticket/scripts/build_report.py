#!/usr/bin/env python3
"""Checks results.json and builds report.html, one page with screenshots inside.

Usage: build_report.py reports/TRIP-1
"""
import base64, html, json, subprocess, sys, tempfile
from pathlib import Path

ROUTES = {"test": "Trusted the test", "qa": "QA'd on the phone", "person": "Needs a person"}
COVER = {"covered": "Covered", "partly": "Partly covered", "none": "Not covered"}
VERDICTS = {"pass": "Pass", "fail": "Fail", "person": "Needs a person", "blocked": "Blocked"}


def check(data, folder):
    problems = []
    for key in ("ticket", "title", "commit", "device", "summary", "criteria"):
        if not data.get(key):
            problems.append(f"missing '{key}'")
    for c in data.get("criteria", []):
        name = f"criterion {c.get('id')}"
        for key, allowed in (("coverage", COVER), ("route", ROUTES), ("verdict", VERDICTS)):
            if c.get(key) not in allowed:
                problems.append(f"{name}: '{key}' must be one of {', '.join(allowed)}")
        for screen in c.get("screens", []):
            if not (folder / screen).is_file():
                problems.append(f"{name}: screenshot {screen} not found")
        if c.get("route") == "qa" and c.get("verdict") in ("pass", "fail") and not c.get("screens"):
            problems.append(f"{name}: a QA verdict needs a screenshot")
        if c.get("verdict") == "blocked" and not c.get("found"):
            problems.append(f"{name}: say what blocked it, in 'found'")
        if c.get("route") == "test" and not c.get("evidence"):
            problems.append(f"{name}: say which test covers it")
        if c.get("verdict") == "fail" and not any(b.get("criterion") == c.get("id") for b in data.get("bugs", [])):
            problems.append(f"{name}: failed, but no bug describes it")
    return problems


def image(path):
    with tempfile.TemporaryDirectory() as tmp:
        small = Path(tmp) / "s.png"
        done = subprocess.run(["sips", "-Z", "900", str(path), "--out", str(small)], capture_output=True)
        raw = small.read_bytes() if done.returncode == 0 and small.exists() else path.read_bytes()
    return "data:image/png;base64," + base64.b64encode(raw).decode()


def build(data, folder):
    e = lambda v: html.escape(str(v or ""))
    items = lambda xs: "<ul>" + "".join(f"<li>{e(x)}</li>" for x in xs) + "</ul>" if xs else ""
    crit = data["criteria"]
    count = lambda v: sum(c["verdict"] == v for c in crit)
    tiles = "".join(f'<div class="tile {v}"><b>{count(v)}</b>{label}</div>' for v, label in VERDICTS.items() if count(v))

    cards = ""
    for c in crit:
        shots = "".join(
            f'<figure><img src="{image(folder / s)}" alt="{e(Path(s).stem)}"><figcaption>{e(Path(s).stem.split("-", 1)[-1].replace("-", " "))}</figcaption></figure>'
            for s in c.get("screens", []))
        tried = f"<h4>What QA tried</h4>{items(c['tried'])}" if c.get("tried") else ""
        found = f"<p>{e(c['found'])}</p>" if c.get("found") else ""
        cards += f"""<section class="card"><header><span class="pill {c['verdict']}">{VERDICTS[c['verdict']]}</span>
<h3>{e(c['id'])}. {e(c['text'])}</h3></header>
<p class="meta"><b>{COVER[c['coverage']]}</b> by tests. {e(c.get('evidence'))}<br><b>{ROUTES[c['route']]}</b></p>
{found}{tried}<div class="shots">{shots}</div></section>"""

    bugs = "".join(
        f"<section class='card'><h3>{e(b['title'])}</h3><p class='meta'>Criterion {e(b.get('criterion'))} · happened {e(b.get('how_often'))}</p>"
        f"<ol>{''.join(f'<li>{e(s)}</li>' for s in b.get('steps', []))}</ol>"
        f"<p><b>Expected:</b> {e(b.get('expected'))}<br><b>Actual:</b> {e(b.get('actual'))}</p></section>" for b in data.get("bugs", []))
    tests = items([f"Criterion {t['criterion']} ({t['level']}): {t['should_check']}" for t in data.get("tests_needed", [])])
    person = items([f"Criterion {p['criterion']}: {p['question']}" for p in data.get("for_a_person", [])])
    noticed = items(data.get("also_noticed", []))
    block = lambda title, body: f"<h2>{title}</h2>{body}" if body else ""

    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>QA report {e(data['ticket'])}</title><style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:960px;margin:40px auto;padding:0 20px;color:#1d1d24;background:#f6f6f9}}
h1{{margin:0}} h2{{margin-top:40px}} h3{{margin:0;font-size:18px}} h4{{margin:12px 0 0}} .meta{{color:#5a5a68}}
.tiles{{display:flex;gap:12px;flex-wrap:wrap;margin:20px 0}} .tile{{flex:1;min-width:120px;padding:14px;border-radius:12px;background:#fff;border-top:5px solid}}
.tile b{{display:block;font-size:30px}} .card{{background:#fff;border-radius:12px;padding:18px 20px;margin:14px 0}}
.card header{{display:flex;gap:12px;align-items:flex-start}} .pill{{padding:2px 10px;border-radius:99px;color:#fff;font-size:14px;white-space:nowrap}}
.tile.pass{{border-color:#1b7f4b}} .tile.fail{{border-color:#c0322b}} .tile.person{{border-color:#6741d9}} .tile.blocked{{border-color:#8a6d00}}
.pill.pass{{background:#1b7f4b}} .pill.fail{{background:#c0322b}} .pill.person{{background:#6741d9}} .pill.blocked{{background:#8a6d00}}
.shots{{display:flex;gap:14px;flex-wrap:wrap}} figure{{margin:8px 0;width:200px}} img{{width:100%;border:1px solid #ddd;border-radius:14px}} figcaption{{font-size:13px;color:#5a5a68}}
</style><h1>{e(data['ticket'])}: {e(data['title'])}</h1><p class="meta">Commit {e(data['commit'])} · {e(data['device'])}</p>
<p>{e(data['summary'])}</p><div class="tiles">{tiles}</div>
{block("Bugs", bugs)}{block("Tests the developer needs to add", tests)}{block("For a person to judge", person)}{block("Also noticed", noticed)}
<h2>Every criterion</h2>{cards}</html>"""


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    folder = Path(sys.argv[1])
    data = json.loads((folder / "results.json").read_text())
    problems = check(data, folder)
    if problems:
        sys.exit("results.json needs fixing:\n- " + "\n- ".join(problems))
    (folder / "report.html").write_text(build(data, folder))
    print(f"Built {folder / 'report.html'}")


if __name__ == "__main__":
    main()
