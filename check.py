#!/usr/bin/env python3
"""Runs every case on every Blood release that hasn't been tested yet, then writes docs/index.html.

  python3 check.py            test new releases (Linux x86-64), then build the page
  python3 check.py --page     only build the page from results.json

It reads from Blood's repository and never writes to it.
"""
import datetime, html, json, os, re, shutil, signal, subprocess, sys, tempfile, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BLOOD = "anomalyco/blood"
COLUMNS = 10  # releases to test and show
LIMIT = 300  # seconds for one case
WORDS = {"broken": "Broken", "fixed": "Works", "unknown": "Couldn't run"}


def classify(case, output):
    """broken or fixed only when the output says so and doesn't also say the opposite."""
    broken = re.search(case["broken"], output, re.M) is not None
    fixed = re.search(case["fixed"], output, re.M) is not None
    if broken == fixed:
        return "unknown"
    return "broken" if broken else "fixed"


def load_cases():
    return [json.loads(p.read_text()) for p in sorted(ROOT.glob("cases/*/case.json"), key=lambda p: int(p.parent.name))]


def api(path):
    request = urllib.request.Request(f"https://api.github.com/repos/{BLOOD}/{path}", headers={"Accept": "application/vnd.github+json"})
    if os.environ.get("GITHUB_TOKEN"):
        request.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
    with urllib.request.urlopen(request, timeout=60) as r:
        return json.load(r)


def newest_releases():
    found = [r for r in api("releases?per_page=30") if not r["draft"] and re.fullmatch(r"v\d+\.\d+\.\d+", r["tag_name"])]
    found.sort(key=lambda r: tuple(map(int, r["tag_name"][1:].split("."))))
    return [(r["tag_name"][1:], r["published_at"][:10]) for r in found[-COLUMNS:]]


def install(version, root):
    script = root / "install.sh"
    urllib.request.urlretrieve(f"https://raw.githubusercontent.com/{BLOOD}/v{version}/tools/install/install.sh", script)
    # Blood's installer checks the download against the release's SHA-256 list.
    subprocess.run(["sh", str(script), "--version", version, "--root", str(root / "blood")], check=True, env=clean_env(root))
    return root / "blood" / "bin"


def clean_env(home, path=None):
    """What a case can see: no tokens, and a home folder of its own."""
    return {"PATH": f"{path}:{os.environ['PATH']}" if path else os.environ["PATH"], "HOME": str(home), "LANG": "C.UTF-8"}


def run_case(case, env, work):
    folder = work / str(case["issue"])
    shutil.copytree(ROOT / "cases" / str(case["issue"]), folder)
    p = subprocess.Popen(["sh", "run.sh"], cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, start_new_session=True)
    try:
        out = p.communicate(timeout=LIMIT)[0]
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        return {"state": "unknown", "output": f"Stopped after {LIMIT} seconds."}
    text = out.decode("utf-8", "replace").replace(str(folder), ".")
    return {"state": classify(case, text), "output": "\n".join(line[:240] for line in text.strip().splitlines()[:14])}


def test_release(version, cases):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        env = clean_env(root, install(version, root))
        said = subprocess.run(["blood", "--version"], env=env, capture_output=True, text=True, check=True).stdout.strip()
        if not said.startswith(f"blood {version} "):
            raise RuntimeError(f"asked for {version}, got: {said}")
        return {str(c["issue"]): run_case(c, env, root) for c in cases}


def main():
    cases = load_cases()
    path = ROOT / "results.json"
    results = json.loads(path.read_text()) if path.exists() else {"releases": {}, "closed": []}
    if "--page" not in sys.argv:
        failed = []
        for version, date in newest_releases():
            done = results["releases"].setdefault(version, {"date": date, "cases": {}})["cases"]
            missing = [c for c in cases if str(c["issue"]) not in done]
            if not missing:
                continue
            print(f"Testing Blood {version}", flush=True)
            try:
                done.update(test_release(version, missing))
            except Exception as e:  # try this release again next time
                print(f"  could not test {version}: {e}", flush=True)
                failed.append(version)
            for c in missing:
                print(f"  #{c['issue']}: {done.get(str(c['issue']), {}).get('state', 'not tested')}", flush=True)
        results["releases"] = {v: r for v, r in results["releases"].items() if r["cases"]}
        results["closed"] = [c["issue"] for c in cases if api(f"issues/{c['issue']}")["state"] == "closed"]
        path.write_text(json.dumps(results, indent=1, sort_keys=True) + "\n")
        if failed:
            print(f"::warning::Not tested: {', '.join(failed)}")
    (ROOT / "docs/index.html").write_text(page(cases, results))


def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def order(results):
    return sorted(results["releases"], key=lambda v: tuple(map(int, v.split("."))))[-COLUMNS:]


def headline(cases, latest):
    count = {s: sum(latest["cases"].get(str(c["issue"]), {}).get("state", "unknown") == s for c in cases) for s in WORDS}
    n = len(cases)
    if count["broken"] == n:
        return f"All {n} are still broken"
    if count["broken"] == 0:
        return f"All {n} are fixed" if count["fixed"] == n else f"{count['fixed']} of {n} are fixed"
    return f"{count['broken']} of {n} {'is' if count['broken'] == 1 else 'are'} still broken"


def page(cases, results):
    e = html.escape
    versions = order(results)
    if not versions:
        raise SystemExit("no results yet")
    newest = versions[-1]
    latest = results["releases"][newest]
    rows = []
    for c in cases:
        n = str(c["issue"])
        cells = "".join(
            f'<li class="{s}"><span class="v">{e(v)}</span> <span class="s">{WORDS[s]}</span></li>'
            for v in versions for s in [results["releases"][v]["cases"].get(n, {}).get("state", "unknown")])
        now = latest["cases"].get(n, {"state": "unknown", "output": ""})
        closed = "Closed on GitHub" if c["issue"] in results["closed"] else "Open on GitHub"
        rows.append(f"""<article>
<h2>{e(c['title'])}</h2>
<p>{e(c['summary'])}</p>
<p><strong>Should be:</strong> {e(c['expected'])}</p>
<ol class="runs">{cells}</ol>
<p class="links"><a href="https://github.com/{BLOOD}/issues/{n}">Report #{n}</a> ({closed}) <a href="https://github.com/rajprasad19/still-broken/tree/main/cases/{n}">Test program</a></p>
<details><summary>What Blood {e(newest)} printed</summary><pre tabindex="0">{e(now['output']) or 'Nothing.'}</pre></details>
</article>""")
    template = (ROOT / "page.html").read_text()
    for key, value in {"HEADLINE": e(headline(cases, latest)), "NEWEST": e(newest), "DATE": e(nice_date(latest["date"])), "ROWS": "\n".join(rows)}.items():
        template = template.replace("{{" + key + "}}", value)
    return template


if __name__ == "__main__":
    main()
