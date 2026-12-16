"""Fill the Dec 16 image_pending products with their real photos.

Run on a machine that can reach the retailer image hosts (the sandbox that built
the batch could not). Reads dec16_pending_photos.csv (record_id, pin_no, page,
image_url). A row with a blank image_url, or a file named by `--local DIR`
(DIR/<slug>.jpg|png|jpeg|webp|gif|jfif), is taken from disk instead.

For each row: writes <slug>.jpg (max 1200px), <slug>-424.jpg and -424.webp next
to the page, swaps the "Photo Coming Soon" placeholder for an <img>, and sets
image / thumbnail / thumbnail_webp / image_pending=false in products.json.
Then re-run the CLAUDE.md checklist from add_product_schema.py onward and
make_product_pin.py --pick 20 --batch dec-16.   --dry-run lists what would change.
"""
import argparse, csv, io, json, os, re, sys, urllib.request
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("--local"); ap.add_argument("--dry-run", action="store_true")
a = ap.parse_args()
recs = json.load(open("products.json")); by = {r["id"]: r for r in recs}
done = miss = 0
for row in csv.DictReader(open("dec16_pending_photos.csv")):
    r = by.get(row["record_id"])
    if not r or not r.get("image_pending"): continue
    d = os.path.dirname(row["page"]); slug = r["slug"]; raw = None
    if a.local:
        for ext in ("jpg", "jpeg", "png", "webp", "gif", "jfif"):
            p = os.path.join(a.local, f"{row['record_id'].split('/')[1]}.{ext}")
            if os.path.exists(p): raw = open(p, "rb").read(); break
    if raw is None and row["image_url"]:
        try:
            raw = urllib.request.urlopen(urllib.request.Request(row["image_url"], headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read()
        except Exception as e:
            print("FAIL", slug, e)
    if raw is None: print("MISSING", row["record_id"]); miss += 1; continue
    if a.dry_run: print("would fill", row["record_id"]); continue
    im = Image.open(io.BytesIO(raw)).convert("RGB"); im.thumbnail((1200, 1200))
    base = os.path.join(d, slug); im.save(base + ".jpg", quality=88, optimize=True)
    t = im.copy(); t.thumbnail((424, 424)); t.save(base + "-424.jpg", quality=85); t.save(base + "-424.webp", quality=82)
    html = open(row["page"], encoding="utf-8").read()
    alt = r["name"].replace('"', "&quot;")
    img = f'<img src="{slug}.jpg" alt="{alt}" width="{im.width}" height="{im.height}" loading="eager" decoding="async">'
    html, n = re.subn(r'<div class="photo-placeholder".*?</div>', img, html, count=1, flags=re.S)
    if n:
        if 'property="og:image"' not in html:
            url = f"https://thatfootball12.github.io/thatfootball12-links/{d}/{slug}.jpg"
            html = html.replace('<meta property="og:type" content="product" />', '<meta property="og:type" content="product" />\n<meta property="og:image" content="' + url + '" />', 1)
            html = html.replace('<meta name="twitter:card" content="summary_large_image" />', '<meta name="twitter:card" content="summary_large_image" />\n<meta name="twitter:image" content="' + url + '" />', 1)
        open(row["page"], "w", encoding="utf-8").write(html)
    r.update(image=f"{d}/{slug}.jpg", thumbnail=f"{d}/{slug}-424.jpg", thumbnail_webp=f"{d}/{slug}-424.webp", image_pending=False)
    done += 1
if not a.dry_run: open("products.json", "w", encoding="utf-8").write(json.dumps(recs, indent=2, ensure_ascii=False) + "\n")
print(f"filled {done}, missing {miss}")
