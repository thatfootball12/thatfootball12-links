"""Switch stored Amazon links to the amazon.com US tag where the ASIN is on
amazon.com (Master Tracker #110).

Rule, for every Amazon link the site stores (pages, products.json, gift
guide, blog sources, working CSVs):
  - ASIN on amazon.com  -> https://www.amazon.com/dp/<ASIN>?tag=thatfootbal01-20
  - otherwise           -> https://www.amazon.ca/dp/<ASIN>?tag=thatfootballg-ca-20
The ASIN never changes. amzn.to links are read through
data/amazon_short_links.json (never fetched here). link.amazon short links
carry no ASIN and resolving one would count as a click, so they're left
alone and listed as unchecked.

  py -3 amazon_us_links.py scan     # list what's stored, nothing fetched
  py -3 amazon_us_links.py check    # check ASINs on amazon.com (paced)
  py -3 amazon_us_links.py apply    # rewrite links from the saved results

`check` fetches only the plain https://www.amazon.com/dp/<ASIN> page: no
tag, no affiliate link, so it's not a click. It waits 20-30 s between
requests and stops at the first CAPTCHA, 503 or other block. Results go to
data/amazon_asin_marketplace.json after every ASIN, so a re-run picks up
where it stopped and never re-checks an ASIN (--recheck ASIN to redo one).
An ASIN that only ever appears on an amazon.com link (or an amzn.to link
that lands on amazon.com) is recorded as "com" without a fetch.

`apply` rewrites every link whose ASIN has a result, sets amazon_store
("com" / "ca-only") on the matching products.json records, and writes the
before/after list to data/amazon_us_switch.csv.
"""
import argparse
import collections
import csv
import datetime
import html
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REPO = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(REPO, "data", "amazon_asin_marketplace.json")
SHORT_LINKS = os.path.join(REPO, "data", "amazon_short_links.json")
SWITCH_CSV = os.path.join(REPO, "data", "amazon_us_switch.csv")
PRODUCTS = os.path.join(REPO, "products.json")

US_TAG = "thatfootbal01-20"
CA_TAG = "thatfootballg-ca-20"
US_URL = "https://www.amazon.com/dp/{}?tag=" + US_TAG
CA_URL = "https://www.amazon.ca/dp/{}?tag=" + CA_TAG

URL_RE = re.compile(r'''https?://(?:www\.)?(?:amzn\.to|amazon\.(?:ca|com)|link\.amazon)/[^\s"'<>)\],\\]*''', re.I)
ASIN_RE = re.compile(r"/(?:dp|gp/product|gp/aw/d)/([A-Z0-9]{10})(?=[/?#]|$)")
TEMPLATE_RE = re.compile(r"<[A-Z][A-Z_]*>")
SCAN_EXTS = (".html", ".json", ".md", ".csv", ".xml")
# Docs, code, caches and generated output: never rewritten here. blog/ is
# rebuilt from blog-src/ by build_blog.py.
SKIP_FILES = {"CLAUDE.md", "data/amazon_short_links.json",
              "data/amazon_asin_marketplace.json", "data/amazon_us_switch.csv"}
SKIP_PREFIXES = ("blog/", "archive/")

DELAY = (20, 30)
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}
CAPTCHA_MARKERS = ("validateCaptcha", "Enter the characters you see below",
                   "Type the characters you see in this image",
                   "api-services-support@amazon.com", "To discuss automated access")
NOT_FOUND_MARKERS = ("Page Not Found", "Sorry! We couldn't find that page",
                     "Looking for something?")


def tracked_files():
    out = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True,
                         text=True, check=True).stdout.splitlines()
    return [f for f in out if f.endswith(SCAN_EXTS) and f not in SKIP_FILES
            and not f.startswith(SKIP_PREFIXES)]


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def host_of(url):
    return urllib.parse.urlsplit(url).netloc.lower().removeprefix("www.")


def scan():
    """Every Amazon link occurrence: dicts with file, start, end, raw, url,
    host, asin (None when unknown) and via (the URL the ASIN came from)."""
    short = load_json(SHORT_LINKS, {})
    occ = []
    for rel in tracked_files():
        try:
            with open(os.path.join(REPO, rel), encoding="utf-8", newline="") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        for m in URL_RE.finditer(text):
            if TEMPLATE_RE.match(text, m.end()):
                continue
            raw = m.group(0).rstrip(".;")
            url = html.unescape(raw)
            host = host_of(url)
            via = url
            if host == "amzn.to":
                via = short.get(url)
            elif host == "link.amazon":
                via = None
            a = ASIN_RE.search(urllib.parse.urlsplit(via).path) if via else None
            occ.append({"file": rel, "start": m.start(), "end": m.start() + len(raw),
                        "raw": raw, "url": url, "host": host,
                        "asin": a.group(1) if a else None,
                        "via_host": host_of(via) if via else None})
    return occ


def summarize(occ):
    hosts = collections.Counter(o["host"] for o in occ)
    print("Occurrences by host:", dict(hosts))
    files = collections.Counter(o["file"].split("/")[0] for o in occ)
    print("Files by top folder:", dict(files.most_common()))
    asins = collections.defaultdict(set)
    for o in occ:
        if o["asin"]:
            asins[o["asin"]].add(o["via_host"])
    print(f"ASINs: {len(asins)}")
    unknown = sorted({(o['file'], o['url']) for o in occ if not o["asin"]})
    print(f"Links with no readable ASIN: {len(unknown)}")
    for f, u in unknown:
        print(f"  {f}: {u}")
    return asins


def classify(body, status):
    """'com', 'ca' (not on amazon.com), or ('stop', reason)."""
    if status == 404:
        return "ca", "404"
    if status in (503, 429, 403):
        return "stop", f"HTTP {status}"
    if any(m in body for m in CAPTCHA_MARKERS):
        return "stop", "CAPTCHA page"
    if 'id="productTitle"' in body:
        if re.search(r'id="availability"[^>]*>\s*<span[^>]*>\s*Currently unavailable', body):
            return "com", "on amazon.com (currently unavailable)"
        return "com", "on amazon.com"
    if any(m in body for m in NOT_FOUND_MARKERS):
        return "ca", "not-found page"
    return "stop", f"unrecognised page (HTTP {status}, {len(body)} bytes)"


def fetch(asin):
    url = f"https://www.amazon.com/dp/{asin}"
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read().decode("utf-8", "replace"), resp.geturl()
    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8", "replace")
        except Exception:
            body = ""
        return e.code, body, url


def save_results(results):
    with open(RESULTS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(dict(sorted(results.items())), f, indent=1)
        f.write("\n")


def cmd_check(args):
    occ = scan()
    asins = summarize(occ)
    results = load_json(RESULTS, {})
    today = datetime.date.today().isoformat()
    for a in args.recheck or []:
        results.pop(a, None)
    # Already linked on amazon.com: nothing to check.
    for a, via in sorted(asins.items()):
        if a not in results and via == {"amazon.com"}:
            results[a] = {"marketplace": "com", "note": "already linked on amazon.com",
                          "checked": today, "source": "existing link"}
    save_results(results)
    todo = sorted(a for a in asins if a not in results)
    if args.limit:
        todo = todo[:args.limit]
    print(f"\nTo check on amazon.com: {len(todo)} (about "
          f"{len(todo) * sum(DELAY) / 2 / 60:.0f} min at {DELAY[0]}-{DELAY[1]} s apart)")
    for i, a in enumerate(todo, 1):
        status, body, final = fetch(a)
        verdict, note = classify(body, status)
        if verdict == "stop":
            print(f"[{i}/{len(todo)}] {a}: STOPPED - {note}. {len(todo) - i + 1} ASINs left "
                  "unchecked; results so far are saved. Re-run later to continue.")
            save_results(results)
            return 2
        fa = ASIN_RE.search(urllib.parse.urlsplit(final).path)
        if verdict == "com" and fa and fa.group(1) != a:
            note += f" (amazon.com redirected to {fa.group(1)})"
        results[a] = {"marketplace": verdict, "note": note, "checked": today,
                      "source": "amazon.com fetch"}
        save_results(results)
        print(f"[{i}/{len(todo)}] {a}: {verdict} - {note}", flush=True)
        if i < len(todo):
            time.sleep(random.uniform(*DELAY))
    print("Done.")
    return 0


def new_url(asin, result):
    if result["marketplace"] == "com" and not result["note"].endswith("(currently unavailable)"):
        return US_URL.format(asin), "com"
    return CA_URL.format(asin), "ca"


def cmd_apply(args):
    occ = scan()
    results = load_json(RESULTS, {})
    by_file = collections.defaultdict(list)
    rows, unchecked = [], collections.Counter()
    for o in occ:
        r = results.get(o["asin"]) if o["asin"] else None
        if not r:
            unchecked[(o["asin"] or o["url"])] += 1
            continue
        url, mkt = new_url(o["asin"], r)
        if url != o["url"]:
            by_file[o["file"]].append((o, url))
            rows.append((o["file"], o["url"], url, mkt, r["note"]))
    for rel, edits in by_file.items():
        path = os.path.join(REPO, rel)
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
        for o, url in sorted(edits, key=lambda e: -e[0]["start"]):
            assert text[o["start"]:o["end"]] == o["raw"], (rel, o["raw"])
            text = text[:o["start"]] + url + text[o["end"]:]
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
    # amazon_store on every Amazon record with a checked ASIN.
    with open(PRODUCTS, encoding="utf-8") as f:
        products = json.load(f)
    stores = collections.Counter()
    for p in products:
        if p.get("retailer") != "Amazon":
            continue
        a = ASIN_RE.search(urllib.parse.urlsplit(p.get("outbound_url") or "").path)
        if not a or a.group(1) not in results:
            continue
        store = "com" if host_of(p["outbound_url"]) == "amazon.com" else "ca-only"
        if p.get("amazon_store") != store:
            p["amazon_store"] = store
            stores[store] += 1
    with open(PRODUCTS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(products, f, indent=2, ensure_ascii=False)
        f.write("\n")
    # Before/after list, appended to across runs (one row per changed occurrence).
    new_file = not os.path.exists(SWITCH_CSV)
    with open(SWITCH_CSV, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new_file:
            w.writerow(["file", "old_url", "new_url", "marketplace", "check_result"])
        w.writerows(sorted(rows))
    mk = collections.Counter(r[3] for r in rows)
    print(f"Rewrote {len(rows)} link occurrences in {len(by_file)} files: "
          f"{mk['com']} to amazon.com (US tag), {mk['ca']} to amazon.ca (CA tag).")
    print(f"amazon_store set on {sum(stores.values())} records: {dict(stores)}")
    print(f"Left alone (no ASIN result): {sum(unchecked.values())} occurrences, "
          f"{len(unchecked)} distinct: {sorted(unchecked)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("scan")
    c = sub.add_parser("check")
    c.add_argument("--limit", type=int, help="check at most N ASINs this run")
    c.add_argument("--recheck", action="append", metavar="ASIN")
    sub.add_parser("apply")
    args = ap.parse_args()
    if args.cmd == "scan":
        summarize(scan())
        return 0
    return cmd_check(args) if args.cmd == "check" else cmd_apply(args)


if __name__ == "__main__":
    sys.exit(main())
