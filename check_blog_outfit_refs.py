"""Check a blog post's {{product}} cards against the outfit pages they describe.

    py -3 check_blog_outfit_refs.py                       (the jersey outfits draft)
    py -3 check_blog_outfit_refs.py blog-src/<slug>/post.md

Each run of consecutive {{product <id>}} lines in the post is one outfit. Its
outfit page is the folder that holds the first card's detail page (e.g.
gameday/gameday-nov-30-2/jersey -> outfits/gameday/gameday-nov-30-2/), so
put the outfit's own piece (the jersey) first.

For every card the script resolves the products.json record and its key
(ASIN, SHEIN goods_id, else the outbound link: older Amazon records and
Awin ones have no id field), then reads the outfit page's cards, resolves
each href to its record the same way, and pairs them by slot (item_type
tab: tops/outerwear, bottoms, footwear, accessories). It prints one row per
card and exits 1 on any mismatch: a blog card whose product isn't on the
page, a page piece the post leaves out, or the same slot pointing at
different products. Read-only.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_POST = "blog-src/nhl-nba-jersey-outfits-2026/post.md"
PRODUCT_RE = re.compile(r"^\{\{product\s+(\S+)\}\}\s*$")
CARD_RE = re.compile(r'<a class="card" href="([^"]+)">\s*<div class="card-title">(.*?)</div>', re.S)


def load():
    with open(os.path.join(ROOT, "products.json"), encoding="utf-8") as f:
        recs = json.load(f)
    cats = json.load(open(os.path.join(ROOT, "categories.json"), encoding="utf-8"))
    return {r["id"]: r for r in recs}, cats.get("item_types", {})


def key(r):
    if r.get("asin"):
        return f"ASIN {r['asin']}"
    if r.get("goods_id"):
        return f"goods_id {r['goods_id']}"
    url = r.get("outbound_url") or ""
    m = re.search(r"amazon\.[a-z.]+/dp/([A-Z0-9]{10})", url)
    if m:
        return f"ASIN {m.group(1)}"
    return url


def slot(r, item_types):
    tab = item_types.get(r.get("item_type"), r.get("item_type"))
    if isinstance(tab, dict):
        tab = tab.get("tab")
    return {"outerwear": "top/outer", "tops": "top/outer"}.get(tab, tab)


def groups(post):
    out, cur, prev = [], [], None
    for n, line in enumerate(open(post, encoding="utf-8"), 1):
        m = PRODUCT_RE.match(line.strip())
        if m:
            if not cur or prev != n - 1:
                cur = []
                out.append(cur)
            cur.append((n, m.group(1)))
            prev = n
    return out


def page_pieces(page, by_page):
    html = open(page, encoding="utf-8").read()
    d = os.path.dirname(page)
    pieces = []
    for href, title in CARD_RE.findall(html):
        t = os.path.normpath(os.path.join(d, href, "index.html"))
        pieces.append((by_page.get(t), href, re.sub(r"\s+", " ", title)))
    return pieces


def main():
    post = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_POST
    os.chdir(ROOT)
    by_id, item_types = load()
    by_page = {os.path.normpath(r["detail_page_url"]): r["id"] for r in by_id.values()}
    bad = 0
    rows = []
    for g in groups(post):
        first = by_id.get(g[0][1])
        if not first:
            print(f"post.md:{g[0][0]}: unknown product {g[0][1]}")
            bad += 1
            continue
        page = os.path.join(os.path.dirname(os.path.dirname(first["detail_page_url"])), "index.html")
        pieces = page_pieces(page, by_page)
        page_keys = {}
        for pid, href, title in pieces:
            if pid is None:
                rows.append((page, "-", "-", f"page card {href} has no products.json record", "MISMATCH"))
                bad += 1
                continue
            page_keys[key(by_id[pid])] = pid
        seen = set()
        for n, pid in g:
            r = by_id.get(pid)
            if not r:
                rows.append((page, f"post.md:{n}", pid, "unknown product id", "MISMATCH"))
                bad += 1
                continue
            k = key(r)
            s = slot(r, item_types)
            if k in page_keys:
                seen.add(k)
                same = page_keys[k] == pid
                rows.append((page, f"post.md:{n}", pid, f"{s}: {k}" + ("" if same else f" (page card: {page_keys[k]})"), "ok"))
            else:
                on_page = [p for p in page_keys.values() if slot(by_id[p], item_types) == s and key(by_id[p]) not in seen]
                rows.append((page, f"post.md:{n}", pid, f"{s}: {k} not on page" + (f"; page has {on_page[0]} ({key(by_id[on_page[0]])})" if on_page else ""), "MISMATCH"))
                bad += 1
        for k, pid in page_keys.items():
            if k not in seen and not any(row[2] == pid for row in rows):
                rows.append((page, "-", pid, f"{slot(by_id[pid], item_types)}: {k} on page but not in the post", "MISMATCH"))
                bad += 1
    w = max(len(r[2]) for r in rows) if rows else 10
    last = None
    for page, line, pid, info, status in rows:
        if page != last:
            print(f"\n{page.replace(os.sep, '/')}")
            last = page
        print(f"  {status:8} {line:12} {pid:{w}}  {info}")
    print(f"\n{len(rows)} card(s) checked, {bad} mismatch(es).")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
