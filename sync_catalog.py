#!/usr/bin/env python3
"""
Scans outfits/ and videos/ for product detail pages and cross-checks them
against products.json, the master catalog data file that products/index.html
renders from.

Usage in Claude Code:
    "Run sync_catalog.py"              (report only, default)
    "Run sync_catalog.py --append"     (also append missing records)

Why this exists: batches get built by hand-authoring outfit pages (there is
no script in this repo that generates them — parse_shein.py, classify.py,
fetch_images.py, and build_outfits.py only get you to a proposed grouping in
outfits.csv; someone still creates the actual directories, downloads photos,
writes the detail pages, and inserts category-page cards). It's easy for
that manual step to finish a batch without also updating products.json,
since nothing enforces it — that's exactly what happened to the Sept 15
business-casual, old-money, and streetwear batches. Run this as the last
step of every weekly batch, before committing, to catch it immediately
instead of leaving products silently invisible in the catalog.

This script deliberately does NOT try to publish new outfit pages itself —
see the "Two paths" note in the module docstring history / commit message
for why a narrower safety net was chosen over a full publisher.

Scope:
  - A "product detail page" is any outfits/<theme>/<campaign>/<slug>/index.html
    or videos/<category>/<campaign>/<slug>/index.html file (4 directories
    deep). The 20 legacy link-list campaign pages and the redirect-stub
    folders at the repo root are naturally excluded: legacy pages have no
    4-deep children, and the redirect stubs live outside outfits/ and
    videos/ entirely.

Report (always runs):
  1. Detail pages on disk with no products.json record.
  2. products.json records whose detail page no longer exists on disk,
     plus gift guide listings (gift_guide.py: products shown only on
     gift-guide/index.html) whose tile link is gone from the gift guide,
     that aren't hidden, have a price, lack their asin or merchant, or
     name a holiday pin image that's missing.
  3. products.json records whose thumbnail or thumbnail_webp file is
     missing on disk (or whose thumbnail_webp field isn't set).
  4. Product detail pages whose schema.org JSON-LD block is missing, stale,
     or present where it shouldn't be, or whose og:title / og:price:* /
     og:availability tags are out of line ("meta") (see
     add_product_schema.py; run it to fix whatever this flags).
  5. sitemap.xml drift: pages (from products.json and the outfits/ and
     videos/ walk) missing from sitemap.xml, sitemap.xml entries whose
     page no longer exists on disk, and entries that shouldn't be there
     (e.g. a page that became a redirect). See write_sitemap.py; run it
     to fix whatever this flags.
  6. Google Analytics and consent: pages whose consent-gated gtag /
     affiliate_click block or site footer (privacy link, "Cookie
     settings", affiliate disclosure) is missing, stale, or present where
     it shouldn't be; a missing privacy/index.html; any page loading
     googletagmanager.com outside the managed block (an ungated tag that
     would ignore the visitor's choice); and product detail pages with no
     outbound .shop link for the click handler to catch. See
     add_analytics.py; run it to fix whatever this flags (except an
     ungated tag, which has to be removed by hand).
  7. Open "PHOTO NEEDED" comments: every .html file (and line) carrying
     one. These mark campaign-level photo problems, like a campaign whose
     outfit-preview.jpg is wrong, that no products.json field tracks.
     No script can fix them (someone has to source a photo), so they
     don't block the "Clean" line for items 1-6, but the summary line
     names them on every run until the comment is removed.
  8. <picture> WebP sources on any page whose srcset doesn't resolve to a
     file (URL-decoded, relative to the page), contains an unencoded space,
     or shows a different picture than the <img> JPEG beside it (e.g. a
     replaced photo whose WebP wasn't regenerated), and <img> JPEG
     fallbacks inside a <picture> that don't resolve to a file (what
     browsers without WebP show). A missing WebP or fallback JPEG makes
     the script exit 1 (fails CI); a mismatch or space only warns. Unlike a
     slow image, a
     missing WebP <source> is a broken image in every WebP-capable browser:
     it never falls back to the <img> JPEG. Item 3 applies the same
     missing/mismatch checks to products.json's thumbnail_webp.
  9. Favicons: pages whose favicon / apple-touch-icon block is missing or
     stale, and icon files missing from assets/icons/. See
     add_favicons.py; run it to fix the pages.
 10. products/ page categories (categories.json, via categories.py):
     errors for any record whose item_type isn't in categories.json
     item_types (so it would have no tab), any record without a valid
     YYYY-MM-DD "added" date (the Newest sort), and any id in
     categories.json overrides / hidden / fan_gear include / exclude
     that isn't in products.json; warnings (don't fail) for a product
     that names a team with nothing showing it's licensed (kept out of
     Fan Gear until someone decides) and one that matches no sub-chip.
 11. Outfit generator (generator.json, via outfit_generator.py): errors
     for a campaign in products.json that generator.json doesn't list
     (under a theme or unthemed), a listed campaign that doesn't exist or
     is listed twice, slot / rule categories that aren't categories.json
     tabs or subs, unknown exclude ids or borrow targets, outfit-link
     code collisions, and a theme that can't build any outfit; warnings
     (don't fail) for a theme/slot with fewer than 5 products and for a
     data/dead_links.json entry whose id isn't in products.json. Pool
     sizes leave out products confirmed dead in data/dead_links.json.
 12. SHEIN sellers (sellers.py): errors for a SHEIN record with no
     "seller" or one that isn't shein / marketplace / unchecked, and for
     an Amazon/Awin record that has one; always prints how many SHEIN
     products are shein, marketplace and unchecked.
 13. Gift guide images loaded from another site: an <img>/<source> on
     gift-guide/index.html whose src, srcset or data-full is a remote URL
     is an error unless its card is in GIFT_GUIDE_REMOTE_ALLOWLIST, which
     is empty now that every gift guide photo is self-hosted, so any
     remote image fails. Warns about allowlisted cards that are no longer
     remote, so a temporary entry gets removed.
 14. Fonts (add_fonts.py): errors for a page whose self-hosted fonts
     block is missing or stale, any non-stub page that still references
     googleapis.com or gstatic.com (loading from Google sends the
     visitor's IP address there before any cookie choice), and any font
     file missing from assets/fonts/web/. Run add_fonts.py to fix pages.
 15. Blog (build_blog.py): errors for a published post missing its
     title, description, date or hero; a {{product <id>}} that isn't in
     products.json; a price typed next to an Amazon product card; a hero
     or photo whose -500 JPEG or WebP is missing or stale; a page that's
     out of date with its source in blog-src/ (or has no source left); a
     published post with noindex, or a draft in sitemap.xml; and a post
     without the affiliate disclosure. Run build_blog.py to fix whatever
     isn't a source error.
 16. Amazon tags: an error for every Amazon link in a tracked page or
     data file whose tag isn't in VALID_AMAZON_TAGS for its store (or
     that has no tag). amzn.to links are read through
     data/amazon_short_links.json; a short link not in it is resolved one
     hop (amzn.to only) and added, and one that won't resolve is an error.
     US-tag rule (AMAZON_US_RULE_FROM): an Amazon record whose week or
     added date is on or after 2026-11-16, and every Amazon gift guide
     listing (none existed before the rule), must link to amazon.com with
     tag thatfootbal01-20 and carry "amazon_store": "com", or carry
     "amazon_store": "ca-only" (checked: the ASIN isn't on amazon.com) and
     link to amazon.ca. An amazon.ca link without "ca-only", "com" on a
     link that isn't amazon.com + thatfootbal01-20, or a missing or unknown
     amazon_store on such a record is an error; so is amazon_store on a
     record that isn't Amazon. An older record that has amazon_store must
     match its link the same way. A tag from the other store's set (US
     tag on amazon.ca, CA tag on amazon.com) is called out as a mismatch.
     A link whose store contradicts data/amazon_asin_marketplace.json
     (amazon_us_links.py: amazon.ca for an ASIN that's on amazon.com, or
     amazon.com for one that isn't) is an error; ASINs not in that file
     are pending and not checked against it. Older records and page links may stay on
     amazon.ca: a WARNING line counts the amazon.com, amazon.ca, amzn.to and
     link.amazon links (unique URLs across tracked files) to track the move
     to US tags. link.amazon links are only counted, not tag-checked.
 17. Canonical and og:url (add_canonical.py): an error for a content
     page whose <!-- canonical:start/end --> block is missing or stale
     (its canonical or og:url isn't the page's own URL, trailing slash,
     no query string), a canonical or og:url left outside the block, a
     blog or Work with me page whose canonical is missing or wrong, and
     any sitemap <loc> that doesn't equal its page's canonical. Redirect
     pages (the root stubs) are never checked. Run add_canonical.py.
 18. Latest outfits row (write_latest_outfits.py): an error when the
     <!-- latest-outfits:start/end --> block on products/ is missing or
     doesn't list the newest campaign page in each category. Run
     write_latest_outfits.py.

Exit status: 1 when item 1, 2, 10, 11, 12, 13, 14, 15, 16, 17 or 18 has an error, or item 8
finds a missing <picture> file (report-only runs;
--append fixes item 1 and exits 0), else 0. The catalog-check GitHub
workflow runs the report on every push and pull request to main, so a
batch can't land with a page missing from products.json, a record whose
page is gone, or a product the products/ page can't put in a tab.

WebP (--fill-webp):
  Category-page tiles and the products/ grid serve each -424 thumbnail as a
  <picture> with a same-named .webp <source> and the JPEG <img> as fallback.
  --fill-webp generates any WebP that items 3 and 8 report missing (from
  the full-size original, 424 wide, quality 80, never upscaled) and sets
  thumbnail_webp on the records. --append does the same for new records.
  Hero banners, detail-page photos and og:image/twitter:image stay JPEG.

Append (--append only):
  For each detail page found in (1), build a record the same way the
  original catalog extraction did:
    - name from <h1>
    - price/currency: SHEIN, Awin and Fanatics from the page's own
      product:price:amount / product:price:currency meta tags (matches the
      page's own displayed price); Amazon by outbound link domain
      (amazon.ca -> CAD, amazon.com -> USD, amzn.to / link.amazon -> resolve
      the redirect to see which). Never falls back to a guess: if no signal exists for
      a field, that field is left null and the product is flagged in the
      report rather than silently included with made-up data.
    - retailer classified by the outbound link's domain, same rule as the
      original extraction (amazon.com/amazon.ca/amzn.to/link.amazon, onelink.shein.com,
      awin1.com/tidd.ly, and Impact's 93n6tx.net for Fanatics).
    - theme/campaign/source/slug derived from the folder path.
    - a 424px-wide thumbnail derivative generated at quality 85, matching
      the rest of the catalog (never upscaled), plus its WebP sibling.
    - added (the products/ page's Newest sort) from the campaign slug's
      date, e.g. gameday-oct-19 -> 2026-10-19 (the year nearest today), or
      today's date if the slug has none.
  item_type, data_new and (on SHEIN records) seller have no source
  anywhere outside human judgment — they are never inferred. Appended records get item_type: null and
  data_new: null, and are listed in the report as needing manual review
  before they'll filter correctly or show a "New This Week" badge.
  Appended SHEIN records get seller: null, which fails item 12 until
  set_seller.py records who sells it.
"""

import argparse
import datetime
import glob
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageChops, ImageStat

import add_product_schema
import write_sitemap
import add_analytics
import add_canonical
import write_latest_outfits
import add_favicons
import add_fonts
import build_blog
import categories
import outfit_generator
import sellers
import gift_guide

REPO = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_JSON = os.path.join(REPO, "products.json")
THUMB_TARGET_WIDTH = 424
THUMB_QUALITY = 85
# WebP's quality scale isn't comparable to JPEG's; 80 measured ~46% smaller
# than the quality-85 JPEG thumbnails across the catalog with no visible loss.
WEBP_QUALITY = 80
WEBP_MATCH_THRESHOLD = 15  # see webp_mismatch()

IMG_META_AMOUNT_RE = re.compile(r'<meta property="product:price:amount" content="([^"]*)"')
IMG_META_CURRENCY_RE = re.compile(r'<meta property="product:price:currency" content="([^"]*)"')
SHOP_LINK_RE = re.compile(r'<a class="shop" href="([^"]+)"')
H1_RE = re.compile(r'<h1>(.*?)</h1>', re.DOTALL)
IMG_TAG_RE = re.compile(r'<img src="([^"]+)"')
# (webp srcset, fallback <img> src) for each <picture>
WEBP_PICTURE_RE = re.compile(r'<source type="image/webp" srcset="([^"]*)">\s*<img[^>]*?\ssrc="([^"]*)"')

# Gift guide cards allowed to load their photo from another site (item 13).
# Empty on purpose: every gift guide photo is self-hosted in gift-guide/img/,
# so any remote image on the page fails CI. Kept so a card can be listed
# here temporarily if it ever has to point at a remote image again.
GIFT_GUIDE_REMOTE_ALLOWLIST = set()
GG_CARD_RE = re.compile(r'<article class="card-tile" data-id="([^"]+)".*?</article>', re.DOTALL)
GG_IMAGE_URL_RE = re.compile(r'<(?:img|source)\b[^>]*?\s(?:src|srcset|data-full)="(https?://[^"]+)"')

# Amazon tracking IDs that pay Jesse, per store (item 16). Any other tag
# (thatfootbal05-20 was on 41 links until Nov 2026), or none, earns nothing.
VALID_AMAZON_TAGS = {
    "amazon.ca": {"thatfootballg-ca-20", "thatfootballg-us-20", "thatfootballg-20"},
    "amazon.com": {"thatfootbal01-20"},
}
# The US-tag rule (item 16): Amazon records from this date on (week or
# added), and every Amazon gift guide listing, must be amazon.com with the
# US tag ("amazon_store": "com"), or amazon.ca only when checked
# ("amazon_store": "ca-only": the ASIN isn't on amazon.com).
AMAZON_US_RULE_FROM = datetime.date(2026, 11, 16)
AMAZON_US_TAG = "thatfootbal01-20"
AMAZON_STORES = ("com", "ca-only")
# amzn.to short link -> the amazon URL it redirects to, so item 16 can read
# a short link's tag without the network. New short links are resolved one
# hop (amzn.to only, Amazon itself is never fetched) and added here.
AMAZON_SHORT_LINKS = os.path.join(REPO, "data", "amazon_short_links.json")
# ASIN -> {"marketplace": "com" | "ca", ...}, written by amazon_us_links.py
# check (#110). A link whose store contradicts its ASIN's result fails
# item 16. ASINs not in the file (pending) aren't checked against it.
AMAZON_ASIN_RESULTS = os.path.join(REPO, "data", "amazon_asin_marketplace.json")
# The before/after log of amazon_us_links.py apply: old URLs by design.
AMAZON_SWITCH_LOG = os.path.join(REPO, "data", "amazon_us_switch.csv")
AMAZON_ASIN_RE = re.compile(r"/(?:dp|gp/product|gp/aw/d)/([A-Z0-9]{10})(?=[/?#]|$)")
AMAZON_URL_RE = re.compile(r'''https?://(?:www\.)?(?:amzn\.to|amazon\.(?:ca|com))/[^\s"'<>)\],\\]*''', re.I)
LINK_AMAZON_URL_RE = re.compile(r'''https?://link\.amazon/[^\s"'<>)\],\\]*''', re.I)
AMAZON_SCAN_EXTS = (".html", ".json", ".md", ".csv", ".xml")
# A documented template such as amazon.ca/dp/<ASIN>?tag=... (CLAUDE.md) isn't a link.
AMAZON_TEMPLATE_RE = re.compile(r"<[A-Z][A-Z_]*>")


def find_detail_pages():
    pages = []
    for src in ("outfits", "videos"):
        pattern = os.path.join(REPO, src, "*", "*", "*", "index.html")
        for path in glob.glob(pattern):
            rel = os.path.relpath(path, REPO).replace(os.sep, "/")
            parts = rel.split("/")
            # src/theme/campaign/slug/index.html
            if len(parts) != 5:
                continue
            # A retired product page replaced by a meta-refresh redirect
            # (e.g. budget-outfit-oct-19/hoodie/, kept so old pins don't 404)
            # isn't a detail page and has no record.
            with open(path, encoding="utf-8") as f:
                if re.search(r'http-equiv="refresh"', f.read(), re.I):
                    continue
            pages.append(rel)
    return sorted(pages)


def load_products():
    with open(PRODUCTS_JSON, encoding="utf-8") as f:
        return json.load(f)


def save_products(products):
    with open(PRODUCTS_JSON, "w", encoding="utf-8") as f:
        json.dump(products, f, indent=2, ensure_ascii=False)


# Fanatics links go through Impact's tracking domain for the Fanatics
# program (never fanatics.com directly, which earns nothing).
FANATICS_HOSTS = ("93n6tx.net",)


def classify_retailer(url):
    if not url:
        return None
    u = url.lower()
    if "amazon.com" in u or "amazon.ca" in u or "amzn.to" in u or "://link.amazon/" in u:
        return "Amazon"
    if "shein.com" in u:
        return "SHEIN"
    if "awin1.com" in u or "tidd.ly" in u:
        return "Awin"
    if any(h in u for h in FANATICS_HOSTS):
        return "Fanatics"
    return "Other"


_redirect_cache = {}


def resolve_redirect(url):
    if url in _redirect_cache:
        return _redirect_cache[url]
    try:
        # GET, not HEAD: link.amazon's redirect hop (amzlinks.in) 404s on HEAD.
        req = urllib.request.Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            final = resp.geturl()
        _redirect_cache[url] = ("ok", final)
    except Exception as e:
        _redirect_cache[url] = ("error", f"{type(e).__name__}: {e}")
    time.sleep(1.5)
    return _redirect_cache[url]


def amazon_currency(url):
    """Returns (currency, source) or (None, reason) — never guesses."""
    u = url.lower()
    if "amazon.ca" in u:
        return "CAD", "link domain"
    if "amazon.com" in u:
        return "USD", "link domain"
    if "amzn.to" in u or "://link.amazon/" in u:
        status, val = resolve_redirect(url)
        if status != "ok":
            return None, f"unresolved redirect ({val})"
        vl = val.lower()
        if "amazon.ca" in vl:
            return "CAD", "resolved redirect"
        if "amazon.com" in vl:
            return "USD", "resolved redirect"
        return None, f"redirect landed on unrecognized domain ({val})"
    return None, "not an amazon.com/amazon.ca/amzn.to/link.amazon link"


def build_record(rel_path):
    """Returns (record_dict, flags_list). record_dict is None if the page
    couldn't be read at all; otherwise always returned even with some
    fields null/flagged, so the caller can decide what to do with it."""
    flags = []
    abs_path = os.path.join(REPO, rel_path.replace("/", os.sep))
    with open(abs_path, encoding="utf-8") as f:
        content = f.read()

    parts = rel_path.split("/")
    source, theme, campaign, slug = parts[0], parts[1], parts[2], parts[3]

    h1_m = H1_RE.search(content)
    name = html.unescape(h1_m.group(1).strip()) if h1_m else None
    if name is None:
        flags.append("no <h1> found — name could not be determined")

    shop_m = SHOP_LINK_RE.search(content)
    outbound_url = html.unescape(shop_m.group(1)) if shop_m else None
    if outbound_url is None:
        flags.append("no <a class=\"shop\"> link found — retailer/currency could not be determined")

    retailer = classify_retailer(outbound_url) if outbound_url else None
    if retailer == "Other":
        flags.append(f"outbound link domain not recognized as Amazon/SHEIN/Awin/Fanatics: {outbound_url}")

    price = None
    currency = None
    currency_source = None
    amount_m = IMG_META_AMOUNT_RE.search(content)
    if amount_m and amount_m.group(1):
        try:
            price = float(amount_m.group(1))
        except ValueError:
            flags.append(f"product:price:amount present but not a number: {amount_m.group(1)!r}")

    if retailer == "Amazon":
        if price is not None and outbound_url:
            currency, reason = amazon_currency(outbound_url)
            if currency is None:
                currency_source = None
                flags.append(f"Amazon price found but currency undetermined: {reason}")
            else:
                currency_source = reason
        elif price is None:
            flags.append("Amazon product shows no price on its own page (expected — compliance "
                         "template hides it); price/currency left null")
    elif retailer in ("SHEIN", "Awin", "Fanatics"):
        currency_m = IMG_META_CURRENCY_RE.search(content)
        if currency_m and currency_m.group(1):
            currency = currency_m.group(1)
            currency_source = "meta tag"
        elif price is not None:
            flags.append("price found but no product:price:currency meta tag — currency left null")
    elif retailer is None:
        pass  # already flagged above
    else:
        flags.append(f"retailer '{retailer}' not one of Amazon/SHEIN/Awin/Fanatics — currency not attempted")

    img_m = IMG_TAG_RE.search(content)
    image_pending = True
    image = None
    if img_m:
        src_val = img_m.group(1)
        img_path = os.path.join(os.path.dirname(abs_path), urllib.parse.unquote(src_val).replace("/", os.sep))
        if os.path.isfile(img_path):
            image = f"{source}/{theme}/{campaign}/{slug}/{src_val}"
            image_pending = False
        else:
            flags.append(f"<img> present but file missing on disk: {src_val}")
    else:
        flags.append("no <img> tag found on detail page")

    record = {
        "id": f"{theme}/{campaign}/{slug}",
        "slug": slug,
        "name": name,
        "item_type": None,
        "price": price,
        "currency": currency,
        "currency_source": currency_source,
        "retailer": retailer,
        **({"seller": None} if retailer == "SHEIN" else {}),
        "outbound_url": outbound_url,
        "image": image,
        "image_pending": image_pending,
        "detail_page_url": rel_path,
        "campaign": campaign,
        "theme": theme,
        "source": source,
        "data_new": None,
        "added": categories.added_from_campaign(campaign) or datetime.date.today().isoformat(),
        "discount_percent": None,
        "thumbnail": None,
        "thumbnail_webp": None,
    }

    if record["item_type"] is None:
        flags.append("item_type has no source outside human judgment — needs manual classification")
    if record["data_new"] is None:
        flags.append("data_new needs a human decision (is this part of this week's batch?)")
    if retailer == "SHEIN":
        flags.append("seller needs checking (sold by SHEIN or a marketplace store?): "
                     "py -3 set_seller.py <id> shein|marketplace")

    return record, flags


def generate_thumbnail(image_rel, width=THUMB_TARGET_WIDTH, out_rel=None):
    """image_rel is repo-root-relative, e.g. outfits/x/y/z/z.jpg. Returns
    the thumbnail's repo-root-relative path, or None if the source image
    doesn't exist. The thumbnail is <image>-<width>.<ext> next to the source
    unless out_rel names another path (the gift guide keeps its -500 page
    images in gift-guide/img/, away from the pin originals)."""
    decoded = urllib.parse.unquote(image_rel)
    src_path = os.path.join(REPO, decoded.replace("/", os.sep))
    if not os.path.isfile(src_path):
        return None
    root, ext = os.path.splitext(image_rel)
    thumb_rel = out_rel or f"{root}-{width}{ext}"
    decoded_thumb = urllib.parse.unquote(thumb_rel)
    thumb_path = os.path.join(REPO, decoded_thumb.replace("/", os.sep))

    with Image.open(src_path) as im:
        w, h = im.size
        if w <= width:
            shutil.copyfile(src_path, thumb_path)
        else:
            im = im.convert("RGB")
            new_h = round(h * width / w)
            im.resize((width, new_h), Image.LANCZOS).save(
                thumb_path, "JPEG", quality=THUMB_QUALITY
            )
    return thumb_rel


def webp_rel_for(thumb_rel):
    """x/y-424.jpg -> x/y-424.webp. Keeps the input's URL encoding (products.json
    and the pages store URL-encoded paths, e.g. Darnold%20Shirt-424.jpg)."""
    return os.path.splitext(thumb_rel)[0] + ".webp"


def _abs(rel):
    return os.path.join(REPO, urllib.parse.unquote(rel).replace("/", os.sep))


def _mean_diff(a, b):
    """Mean per-channel pixel difference (0-255) between two same-size RGB images."""
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3


def webp_mismatch(webp_abs, jpeg_abs):
    """None if the WebP shows the same picture as its JPEG, else why not.
    Same-picture pairs measured at most ~5 mean difference across the catalog
    (encoder noise); two different photos measure ~60+."""
    with Image.open(webp_abs) as w, Image.open(jpeg_abs) as j:
        if w.size != j.size:
            return f"doesn't match its JPEG ({w.width}x{w.height} vs {j.width}x{j.height})"
        d = _mean_diff(w.convert("RGB"), j.convert("RGB"))
    return f"doesn't match its JPEG (pixel difference {d:.0f})" if d > WEBP_MATCH_THRESHOLD else None


def generate_webp(thumb_rel, width=THUMB_TARGET_WIDTH, original_rel=None):
    """Writes the WebP sibling of a -424 thumbnail and returns its
    repo-root-relative path, or None if the -424 JPEG doesn't exist.
    For another width (the gift guide's -500 images) pass width, and
    original_rel when the original isn't the thumbnail's name without the
    -<width> suffix.

    Encoded from the full-size original (x/y.jpg for x/y-424.jpg), resized to
    424 wide the same way generate_thumbnail() does and never upscaled, so it
    isn't a re-compression of the JPEG thumbnail. But only when that resize
    reproduces the JPEG thumbnail: some -424 files are deliberately not a
    plain resize (gameday-july24's is a close-up crop so its tile differs
    from gameday-jaguars-july30's), and a WebP built from the original would
    silently swap in the other picture for every WebP-capable browser. Those
    are encoded from the -424 JPEG itself."""
    thumb_abs = _abs(thumb_rel)
    if not os.path.isfile(thumb_abs):
        return None
    root, ext = os.path.splitext(thumb_rel)
    original_abs = _abs(original_rel or re.sub(rf"-{width}$", "", root) + ext)
    with Image.open(thumb_abs) as t:
        thumb = t.convert("RGB")
    im = thumb
    if os.path.isfile(original_abs):
        with Image.open(original_abs) as o:
            o = o.convert("RGB")
            if o.width > width:
                o = o.resize((width, round(o.height * width / o.width)),
                             Image.LANCZOS)
        if o.size == thumb.size and _mean_diff(o, thumb) <= WEBP_MATCH_THRESHOLD:
            im = o
    webp_rel = webp_rel_for(thumb_rel)
    im.save(_abs(webp_rel), "WEBP", quality=WEBP_QUALITY, method=6)
    return webp_rel


def gift_guide_remote_images():
    """(errors, warnings) for item 13: an image on gift-guide/index.html (or
    valentines-guide/index.html, which follows the same rule with no
    allowlist) loaded from another site is an error unless its card is in
    GIFT_GUIDE_REMOTE_ALLOWLIST. An allowlisted card that no longer has a
    remote image (or no longer exists) is a warning: take it off the list."""
    errors, warnings = [], []
    for rel in gift_guide.PAGES:
        page = os.path.join(REPO, rel.replace("/", os.sep))
        if not os.path.isfile(page):
            continue
        with open(page, encoding="utf-8") as f:
            content = f.read()
        main = rel == gift_guide.PAGE
        allow = GIFT_GUIDE_REMOTE_ALLOWLIST if main else set()
        prefix = "" if main else rel.split("/")[0] + " "
        remote_cards = set()
        for card in GG_CARD_RE.finditer(content):
            urls = GG_IMAGE_URL_RE.findall(card.group(0))
            if not urls:
                continue
            remote_cards.add(card.group(1))
            if card.group(1) not in allow:
                errors += [f"{prefix}{card.group(1)}: {u}" for u in urls]
        outside = GG_IMAGE_URL_RE.findall(GG_CARD_RE.sub("", content))
        errors += [f"{prefix}(not in a card): {u}" for u in outside]
        if main:
            warnings = [f"{cid}: on the allowlist but its image is no longer remote; remove it"
                        for cid in sorted(GIFT_GUIDE_REMOTE_ALLOWLIST - remote_cards)]
    return errors, warnings


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def resolve_short_link(url):
    """The Location an amzn.to link redirects to (one hop), or None."""
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
    for _ in range(3):
        try:
            opener.open(req, timeout=15)
            return None
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308):
                return e.headers.get("Location")
            return None
        except Exception:
            time.sleep(2)
    return None


def amazon_tag_issues():
    """Errors for item 16: every Amazon link in a tracked page or data file
    (direct, or amzn.to resolved through AMAZON_SHORT_LINKS) must carry a
    tag from VALID_AMAZON_TAGS for its store. Short links missing from the
    cache are resolved and written to it. Returns (errors, counts): counts
    maps "amazon.com" / "amazon.ca" / "amzn.to" / "link.amazon" to the number of unique
    links of each kind, for the US-tag progress warning."""
    try:
        files = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True,
                               text=True, check=True).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        files = [os.path.relpath(os.path.join(d, f), REPO).replace(os.sep, "/")
                 for d, _, fs in os.walk(REPO) if ".git" not in d for f in fs]
    cache_rel = os.path.relpath(AMAZON_SHORT_LINKS, REPO).replace(os.sep, "/")
    try:
        with open(AMAZON_SHORT_LINKS, encoding="utf-8") as f:
            cache = json.load(f)
    except (OSError, ValueError):
        cache = {}
    switch_rel = os.path.relpath(AMAZON_SWITCH_LOG, REPO).replace(os.sep, "/")
    results_rel = os.path.relpath(AMAZON_ASIN_RESULTS, REPO).replace(os.sep, "/")
    try:
        with open(AMAZON_ASIN_RESULTS, encoding="utf-8") as f:
            asin_results = json.load(f)
    except (OSError, ValueError):
        asin_results = {}
    errors, resolved_new = [], False
    seen = {"amazon.com": set(), "amazon.ca": set(), "amzn.to": set(), "link.amazon": set()}
    for rel in sorted(files):
        if not rel.endswith(AMAZON_SCAN_EXTS) or rel in (cache_rel, switch_rel):
            continue
        try:
            with open(os.path.join(REPO, rel), encoding="utf-8") as f:
                content = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        urls = {m.group(0) for m in AMAZON_URL_RE.finditer(content)
                if not AMAZON_TEMPLATE_RE.match(content, m.end())}
        # link.amazon short links are only counted for the US-tag warning;
        # their tag isn't checked (they never were).
        seen["link.amazon"].update(html.unescape(m.group(0)).rstrip(".;")
                                   for m in LINK_AMAZON_URL_RE.finditer(content))
        for url in sorted(urls):
            url = html.unescape(url).rstrip(".;")
            host = urllib.parse.urlparse(url).netloc.lower().removeprefix("www.")
            if host in seen:
                seen[host].add(url)
            final = url
            if "amzn.to" in url.lower():
                final = cache.get(url)
                if final is None:
                    final = resolve_short_link(url)
                    if final is None:
                        errors.append(f"{rel}: {url} (couldn't resolve; check it by hand)")
                        continue
                    cache[url] = final
                    resolved_new = True
            parsed = urllib.parse.urlparse(final)
            store = parsed.netloc.lower().removeprefix("www.")
            tag = urllib.parse.parse_qs(parsed.query).get("tag", [None])[0]
            if store not in VALID_AMAZON_TAGS:
                errors.append(f"{rel}: {url} -> {store} (not amazon.ca or amazon.com)")
            elif tag not in VALID_AMAZON_TAGS[store]:
                shown = f" -> {final}" if final != url else ""
                other = next((s for s, tags in VALID_AMAZON_TAGS.items()
                              if s != store and tag in tags), None)
                why = (f"tag {tag} is the {other} tag, not valid on {store}" if other
                       else f"tag {tag or 'missing'}")
                errors.append(f"{rel}: {url}{shown} ({why})")
            else:
                a = AMAZON_ASIN_RE.search(parsed.path)
                mkt = asin_results.get(a.group(1), {}).get("marketplace") if a else None
                if mkt == "com" and store == "amazon.ca":
                    errors.append(f"{rel}: {url} is amazon.ca but {a.group(1)} is on amazon.com "
                                  f"({results_rel}): use https://www.amazon.com/dp/{a.group(1)}"
                                  f"?tag={AMAZON_US_TAG}")
                elif mkt == "ca" and store == "amazon.com":
                    errors.append(f"{rel}: {url} is amazon.com but {a.group(1)} isn't on "
                                  f"amazon.com ({results_rel}): use amazon.ca")
    if resolved_new:
        with open(AMAZON_SHORT_LINKS, "w", encoding="utf-8", newline="\n") as f:
            json.dump(dict(sorted(cache.items())), f, indent=1)
            f.write("\n")
    return errors, {k: len(v) for k, v in seen.items()}


def _record_date(p):
    """The later of a record's added date and its pin week (e.g. "nov-16",
    read in the added year, else this year), or None if neither parses."""
    dates = []
    try:
        dates.append(datetime.date.fromisoformat(p.get("added") or ""))
    except ValueError:
        pass
    week = p.get("week")
    if week:
        year = dates[0].year if dates else datetime.date.today().year
        try:
            dates.append(datetime.datetime.strptime(f"{week}-{year}", "%b-%d-%Y").date())
        except ValueError:
            pass
    return max(dates) if dates else None


def amazon_us_rule_applies(p):
    """True for an Amazon record under the US-tag rule (item 16)."""
    if p.get("retailer") != "Amazon":
        return False
    if gift_guide.listing_only(p):
        return True
    d = _record_date(p)
    return d is not None and d >= AMAZON_US_RULE_FROM


def amazon_store_issues(products):
    """Errors for item 16's US-tag rule, one per products.json record."""
    try:
        with open(AMAZON_SHORT_LINKS, encoding="utf-8") as f:
            cache = json.load(f)
    except (OSError, ValueError):
        cache = {}
    errors = []
    for p in products:
        store_field = p.get("amazon_store")
        if p.get("retailer") != "Amazon":
            if "amazon_store" in p:
                errors.append(f"{p['id']}: amazon_store on a {p.get('retailer')} record (Amazon only)")
            continue
        # Older records may go without amazon_store (pending #110), but one
        # that has it must match its link like a record under the rule.
        if not amazon_us_rule_applies(p) and "amazon_store" not in p:
            continue
        url = p.get("outbound_url") or ""
        final = cache.get(url, url) if "amzn.to" in url.lower() else url
        parsed = urllib.parse.urlparse(final)
        host = parsed.netloc.lower().removeprefix("www.")
        tag = urllib.parse.parse_qs(parsed.query).get("tag", [None])[0]
        if store_field not in AMAZON_STORES:
            shown = "missing" if store_field is None else repr(store_field)
            errors.append(f"{p['id']}: amazon_store {shown} (set \"com\", or \"ca-only\" once "
                          "you've checked the ASIN isn't on amazon.com)")
        elif host == "amazon.ca" and store_field != "ca-only":
            errors.append(f"{p['id']}: {url} is amazon.ca but amazon_store is \"{store_field}\" "
                          f"(use https://www.amazon.com/dp/<ASIN>?tag={AMAZON_US_TAG}, "
                          "or set \"ca-only\" if it isn't on amazon.com)")
        elif store_field == "com" and (host != "amazon.com" or tag != AMAZON_US_TAG):
            errors.append(f"{p['id']}: amazon_store \"com\" but {url} isn't amazon.com with "
                          f"tag {AMAZON_US_TAG}")
        elif store_field == "ca-only" and host != "amazon.ca":
            errors.append(f"{p['id']}: amazon_store \"ca-only\" but {url} isn't an amazon.ca link")
    return errors


def webp_source_issues():
    """Every <source type="image/webp"> on a page must resolve to a file. A
    browser that supports WebP uses the <source> and never falls back to the
    <img> JPEG when it 404s, so a missing file is a broken image, not a
    slower one. The srcset value is resolved the way a browser would:
    relative to the page, URL-decoded. A literal space (not %20) is flagged
    separately: srcset splits candidates on whitespace, so the part after the
    space is read as a size descriptor and the URL is wrong. The WebP must
    also show the same picture as the <img> fallback beside it, or a photo
    replaced without regenerating its WebP keeps showing the old one. The
    <img> fallback must exist too: browsers without WebP show only it."""
    issues = []
    for rel in add_analytics.all_html():
        page = os.path.join(REPO, rel.replace("/", os.sep))
        with open(page, encoding="utf-8", errors="replace") as f:
            content = f.read()
        for src, fallback in WEBP_PICTURE_RE.findall(content):
            if re.search(r"\s", src.strip()):
                issues.append((rel, src, "unencoded whitespace in srcset (use %20)"))
                continue
            target = os.path.join(os.path.dirname(page), urllib.parse.unquote(src).replace("/", os.sep))
            if not os.path.isfile(target):
                issues.append((rel, src, "file missing"))
                continue
            jpeg = os.path.join(os.path.dirname(page), urllib.parse.unquote(fallback).replace("/", os.sep))
            if not os.path.isfile(jpeg):
                issues.append((rel, fallback, "fallback JPEG missing"))
                continue
            why = webp_mismatch(target, jpeg)
            if why:
                issues.append((rel, src, why))
    return issues


def fill_webp(products):
    """--fill-webp: give every record with a thumbnail a WebP sibling and a
    thumbnail_webp field, and (re)generate the file behind any page's
    <source> that is missing or no longer matches its <img> JPEG."""
    print("=== Filling WebP thumbnails ===\n")
    made = 0
    for p in products:
        if p["image_pending"] or not p.get("thumbnail"):
            continue
        webp = p.get("thumbnail_webp")
        if (webp and os.path.isfile(_abs(webp)) and os.path.isfile(_abs(p["thumbnail"]))
                and not webp_mismatch(_abs(webp), _abs(p["thumbnail"]))):
            continue
        webp = generate_webp(p["thumbnail"])
        if webp:
            p["thumbnail_webp"] = webp
            made += 1
        else:
            print(f"   could not generate WebP for {p['id']} (no source image)")
    if made:
        save_products(products)
    print(f"products.json records: {made} WebP thumbnail(s) generated")

    pages = 0
    for rel, src, why in webp_source_issues():
        if why.startswith("unencoded whitespace") or why == "fallback JPEG missing":
            continue
        page_dir = os.path.dirname(rel)
        stem = os.path.splitext(src)[0]
        for ext in (".jpg", ".jpeg"):
            thumb_rel = f"{page_dir}/{stem}{ext}"
            if os.path.isfile(_abs(thumb_rel)):
                generate_webp(thumb_rel)
                pages += 1
                break
        else:
            print(f"   {rel}: no -424 JPEG next to {src} to build it from")
    print(f"page <source> files: {pages} WebP thumbnail(s) generated\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--append", action="store_true",
                         help="Append missing records to products.json (default: report only)")
    parser.add_argument("--fill-webp", action="store_true",
                         help="Generate missing WebP thumbnails for products.json records and "
                              "set their thumbnail_webp field (default: report only)")
    args = parser.parse_args()

    products = load_products()

    if args.fill_webp:
        fill_webp(products)

    # Gift guide listings have no detail page of their own (gift_guide.py).
    by_detail_url = {p["detail_page_url"]: p for p in products if not gift_guide.listing_only(p)}

    fs_pages = set(find_detail_pages())
    catalog_pages = set(by_detail_url.keys())

    missing_from_catalog = sorted(fs_pages - catalog_pages)
    orphaned_records = sorted(catalog_pages - fs_pages)
    listing_issues = gift_guide.audit(products)

    missing_thumbnails = []
    for p in products:
        if p["image_pending"] or gift_guide.listing_only(p):
            continue
        if not p.get("thumbnail"):
            missing_thumbnails.append((p["id"], "no thumbnail field set"))
            continue
        thumb_path = os.path.join(REPO, urllib.parse.unquote(p["thumbnail"]).replace("/", os.sep))
        if not os.path.isfile(thumb_path):
            missing_thumbnails.append((p["id"], p["thumbnail"]))
        if not p.get("thumbnail_webp"):
            missing_thumbnails.append((p["id"], "no thumbnail_webp field set"))
        elif not os.path.isfile(_abs(p["thumbnail_webp"])):
            missing_thumbnails.append((p["id"], p["thumbnail_webp"]))
        elif os.path.isfile(thumb_path):
            why = webp_mismatch(_abs(p["thumbnail_webp"]), thumb_path)
            if why:
                missing_thumbnails.append((p["id"], f"{p['thumbnail_webp']} {why}"))

    webp_issues = webp_source_issues()
    remote_image_errors, remote_image_warnings = gift_guide_remote_images()
    favicon_issues = add_favicons.audit()
    favicon_issues += [(path, "icon file missing") for path in add_favicons.missing_icons()]
    font_issues = add_fonts.audit()
    font_issues += [(path, "font file missing") for path in add_fonts.missing_fonts()]
    blog_issues = build_blog.audit()
    amazon_tag_errors, amazon_link_counts = amazon_tag_issues()
    amazon_tag_errors += amazon_store_issues(products)
    canonical_issues = add_canonical.audit()
    latest_issues = write_latest_outfits.audit()

    schema_issues = []
    for p in products:
        if gift_guide.listing_only(p):
            continue  # no detail page to carry a block
        page = os.path.join(REPO, p["detail_page_url"].replace("/", os.sep))
        if not os.path.isfile(page):
            continue  # already reported in (2)
        st = add_product_schema.status(p, add_product_schema.read_page(page))
        if st != "ok":
            schema_issues.append((p["id"], st))

    sitemap_issues = []
    in_sitemap = write_sitemap.sitemap_urls()
    if in_sitemap is None:
        sitemap_issues.append(("sitemap.xml does not exist", ""))
    else:
        expected = [u for u, _ in write_sitemap.expected_urls()]
        expected_set, sitemap_set = set(expected), set(in_sitemap)
        for url in expected:
            if url not in sitemap_set:
                sitemap_issues.append(("missing from sitemap.xml", url))
        for url in in_sitemap:
            if url in expected_set:
                continue
            page = write_sitemap.page_for(url)
            if page is None or not os.path.isfile(os.path.join(REPO, page.replace("/", os.sep))):
                sitemap_issues.append(("in sitemap.xml but page no longer exists", url))
            else:
                sitemap_issues.append(("in sitemap.xml but shouldn't be (redirect or excluded page)", url))
        if not sitemap_issues and write_sitemap.is_stale():
            sitemap_issues.append(("sitemap.xml has out-of-date <lastmod> dates", ""))

    analytics_issues = list(add_analytics.audit())
    if not os.path.isfile(os.path.join(REPO, add_analytics.PRIVACY_PAGE.replace("/", os.sep))):
        analytics_issues.append((add_analytics.PRIVACY_PAGE, "privacy page missing; banner and footer link to it"))
    analytics_issues += [(rel, "googletagmanager.com loaded outside the consent gate; remove by hand")
                         for rel in add_analytics.ungated_tags()]
    analytics_issues += [(rel, "no outbound .shop link for the click handler")
                         for rel in add_analytics.untracked_links()]

    category_errors, category_warnings = categories.audit(products, categories.load())
    generator_errors, generator_warnings = ([], []) if category_errors else outfit_generator.audit(products)
    seller_errors, seller_counts = sellers.audit(products)

    photo_needed = []
    for rel in add_analytics.all_html():
        with open(os.path.join(REPO, rel.replace("/", os.sep)), encoding="utf-8", errors="replace") as f:
            for lineno, line in enumerate(f, 1):
                if "PHOTO NEEDED" in line:
                    photo_needed.append((rel, lineno))

    print("=== sync_catalog.py report ===\n")
    print(f"Detail pages scanned on disk: {len(fs_pages)}")
    print(f"Records in products.json: {len(products)}\n")

    print(f"1. Detail pages with NO products.json record: {len(missing_from_catalog)}")
    for rel in missing_from_catalog:
        print(f"   {rel}")
    print()

    print(f"2. products.json records whose detail page no longer exists on disk, or gift guide "
          f"listings whose tile or pin is gone: {len(orphaned_records) + len(listing_issues)}")
    for rel in orphaned_records:
        p = by_detail_url[rel]
        print(f"   {p['id']} -> {rel}")
    for msg in listing_issues:
        print(f"   {msg}")
    print()

    print(f"3. products.json records with a missing thumbnail or WebP thumbnail file: "
          f"{len(missing_thumbnails)}")
    for pid, thumb in missing_thumbnails:
        print(f"   {pid} -> {thumb}")
    if missing_thumbnails:
        print("   Run: python sync_catalog.py --fill-webp  (fixes WebP entries only)")
    print()

    print(f"4. Detail pages with a missing/stale product schema block or meta tags: {len(schema_issues)}")
    for pid, st in schema_issues:
        print(f"   {pid} ({st})")
    if schema_issues:
        print("   Run: python add_product_schema.py")
    print()

    print(f"5. sitemap.xml entries missing, stale, or unwanted: {len(sitemap_issues)}")
    for why, url in sitemap_issues:
        print(f"   {why}: {url}" if url else f"   {why}")
    if sitemap_issues:
        print("   Run: python write_sitemap.py")
    print()

    print(f"6. Pages with a missing/stale consent-gated analytics block or site footer, "
          f"ungated Google tag, or untracked .shop link: "
          f"{len(analytics_issues)}")
    for rel, why in analytics_issues:
        print(f"   {rel} ({why})")
    if analytics_issues:
        print("   Run: python add_analytics.py")
    print()

    print(f"7. Open PHOTO NEEDED comments (a photo has to be sourced by hand): {len(photo_needed)}")
    for rel, lineno in photo_needed:
        print(f"   {rel}:{lineno}")
    print()

    print(f"8. <picture> WebP sources that won't load or don't match their JPEG "
          f"(browsers don't fall back to the JPEG): {len(webp_issues)}")
    for rel, src, why in webp_issues:
        print(f"   {rel}: {src} ({why})")
    if any(not why.startswith("unencoded whitespace") and why != "fallback JPEG missing"
           for _, _, why in webp_issues):
        print("   Run: python sync_catalog.py --fill-webp  (regenerates missing or mismatched "
              "files; fix unencoded spaces and missing fallback JPEGs by hand)")
    print()

    print(f"9. Pages with a missing/stale favicon block, or missing icon files: {len(favicon_issues)}")
    for rel, why in favicon_issues:
        print(f"   {rel} ({why})")
    if any(why != "icon file missing" for _, why in favicon_issues):
        print("   Run: python add_favicons.py")
    print()

    print(f"10. products/ page category errors: {len(category_errors)} "
          f"(warnings: {len(category_warnings)})")
    for e in category_errors:
        print(f"   ERROR {e}")
    for w in category_warnings:
        print(f"   warn  {w}")
    if category_errors:
        print("   New item_type? Add it to categories.json item_types (and any sub-chip keywords). "
              "Missing added? Set it to the batch date (YYYY-MM-DD).")
    print()

    print(f"11. Outfit generator (generator.json) errors: {len(generator_errors)} "
          f"(warnings: {len(generator_warnings)})")
    if category_errors:
        print("   Skipped until item 10 is clean (the generator builds on categories.json).")
    for e in generator_errors:
        print(f"   ERROR {e}")
    for w in generator_warnings:
        print(f"   warn  {w}")
    if generator_errors:
        print("   New campaign? Add it to a theme's campaigns (or unthemed) in generator.json.")
    print()

    print(f"12. SHEIN seller errors: {len(seller_errors)} "
          f"(shein: {seller_counts['shein']}, marketplace: {seller_counts['marketplace']}, "
          f"unchecked: {seller_counts['unchecked']})")
    for e in seller_errors:
        print(f"   ERROR {e}")
    if seller_errors:
        print("   Record who sells it: py -3 set_seller.py <id> shein|marketplace "
              "(Amazon/Awin records take no seller field).")
    print()

    print(f"13. Gift guide images loaded from another site: {len(remote_image_errors)} "
          f"(allowlisted cards still remote: {len(GIFT_GUIDE_REMOTE_ALLOWLIST) - len(remote_image_warnings)}, "
          f"warnings: {len(remote_image_warnings)})")
    for e in remote_image_errors:
        print(f"   ERROR {e}")
    for w in remote_image_warnings:
        print(f"   warn  {w}")
    if remote_image_errors:
        print("   Self-host the photo in gift-guide/img/ (see GIFT_GUIDE_REMOTE_ALLOWLIST).")
    print()

    print(f"14. Pages with a missing/stale fonts block or a Google Fonts reference, "
          f"or missing font files: {len(font_issues)}")
    for rel, why in font_issues:
        print(f"   ERROR {rel} ({why})")
    if any(why not in ("font file missing", "google reference on redirect page") for _, why in font_issues):
        print("   Run: python add_fonts.py")
    print()

    print(f"15. Blog posts with errors or out-of-date pages: {len(blog_issues)}")
    for where, why in blog_issues:
        print(f"   ERROR {where}: {why}")
    if blog_issues:
        print("   Fix the post's source in blog-src/, then run: py -3 build_blog.py")
    print()

    print(f"16. Amazon links with a tag that doesn't pay ThatFootball12, or that break the "
          f"US-tag rule: {len(amazon_tag_errors)}")
    for e in amazon_tag_errors:
        print(f"   ERROR {e}")
    if amazon_tag_errors:
        print(f"   New links: https://www.amazon.com/dp/<ASIN>?tag={AMAZON_US_TAG} with "
              "\"amazon_store\": \"com\" (valid tags: VALID_AMAZON_TAGS).")
    c = amazon_link_counts
    if c["amazon.ca"] or c["amzn.to"] or c["link.amazon"]:
        print(f"   WARNING Amazon links: {c['amazon.com']} amazon.com (US tag), "
              f"{c['amazon.ca']} amazon.ca, {c['amzn.to']} amzn.to short links, "
              f"{c['link.amazon']} link.amazon short links")
    print()

    print(f"17. Pages whose canonical or og:url isn't their own URL, or sitemap entries that "
          f"don't match a canonical: {len(canonical_issues)}")
    for rel, why in canonical_issues:
        print(f"   ERROR {rel} ({why})")
    if canonical_issues:
        print("   Run: python add_canonical.py  (blog pages: py -3 build_blog.py)")
    print()

    print(f"18. products/ Latest outfits row missing or out of date: {len(latest_issues)}")
    for why in latest_issues:
        print(f"   ERROR {why}")
    print()

    if (not missing_from_catalog and not orphaned_records and not listing_issues
            and not missing_thumbnails
            and not schema_issues and not sitemap_issues and not analytics_issues
            and not webp_issues and not favicon_issues and not category_errors
            and not generator_errors and not seller_errors and not remote_image_errors
            and not font_issues and not blog_issues and not amazon_tag_errors
            and not canonical_issues and not latest_issues):
        print("Clean — every detail page on disk has a catalog record, every catalog record's "
              "detail page, thumbnail and WebP thumbnail exist, every schema block is current, "
              "sitemap.xml matches the pages on disk, every page has current consent-gated "
              "analytics tracking and site footer, every <picture> WebP source loads, every "
              "page has a current favicon block and self-hosted fonts, every product has a "
              "products/ page tab, "
              "generator.json covers every campaign, every SHEIN product has a seller, "
              "every blog page is current with its source, "
              "every Amazon link carries a valid tag, "
              "every page's canonical and og:url are its own URL, "
              "and the products/ Latest outfits row lists the newest outfits.")
        if photo_needed:
            files = len({rel for rel, _ in photo_needed})
            print(f"Still open: {len(photo_needed)} PHOTO NEEDED comment(s) in {files} file(s) "
                  "— see item 7.")
        print()

    if not args.append:
        if missing_from_catalog:
            print("Run with --append to add the missing records (item_type and data_new will "
                  "still need manual review afterward — see per-record flags).")
        # Items 1, 2, 10, 11 and 12 fail the run (and the catalog-check CI workflow):
        # a page missing from products.json is invisible in the shop grid,
        # and so is a product whose item_type has no tab in categories.json.
        # Item 8 fails it too when a <picture> file is missing: a missing WebP
        # is a broken image in every WebP browser, a missing fallback JPEG in
        # every other one. (Mismatches and unencoded spaces only warn.)
        missing_picture_files = [i for i in webp_issues
                                 if i[2] in ("file missing", "fallback JPEG missing")]
        # Item 13 fails it when a gift guide image comes from another site
        # and its card isn't on GIFT_GUIDE_REMOTE_ALLOWLIST. Item 14 fails it
        # when a page loads fonts from Google or a font file is missing.
        # Item 15 fails it on any blog error or stale blog page, item 16 on
        # any Amazon link whose tag isn't in VALID_AMAZON_TAGS or any record
        # that breaks the US-tag rule (the link-count warning never fails it),
        # item 17 on a page whose canonical or og:url isn't its own URL,
        # item 18 when the products/ Latest outfits row is stale.
        if (missing_from_catalog or orphaned_records or listing_issues or category_errors
                or generator_errors or seller_errors or missing_picture_files
                or remote_image_errors or font_issues or blog_issues or amazon_tag_errors
                or canonical_issues or latest_issues):
            sys.exit(1)
        return

    if not missing_from_catalog:
        print("Nothing to append.")
        return

    print("\n=== Appending ===\n")
    appended = 0
    for rel in missing_from_catalog:
        record, flags = build_record(rel)
        if record["image"]:
            thumb = generate_thumbnail(record["image"])
            if thumb:
                record["thumbnail"] = thumb
                record["thumbnail_webp"] = generate_webp(thumb)
            else:
                flags.append("thumbnail generation failed — source image missing")
        products.append(record)
        appended += 1
        print(f"+ {record['id']}")
        for fl in flags:
            print(f"    FLAG: {fl}")

    save_products(products)
    print(f"\nAppended {appended} record(s). Total products.json entries: {len(products)}")
    print("Review the FLAG lines above before this batch is considered done — "
          "item_type and data_new need a human decision on every new record, seller on every "
          "new SHEIN record, and a new item_type needs adding to categories.json.")


if __name__ == "__main__":
    main()
