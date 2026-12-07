# CLAUDE.md

Guidance for Claude Code (and other agents) working in this repo.

## Repo root redirect stubs

The repo root contains ~70 folders whose names look like campaign slugs
(e.g. `casual-august1/`, `business-casual-aug-10/`, `eagles-broncos/`)
but sit outside both `outfits/` and `videos/`. **These are intentional
redirect stubs that keep pre-restructure Pinterest links working** —
they are not build leftovers, orphaned artifacts, or duplicates to clean
up. Do not delete, move, or modify them, in this task or in any later
cleanup pass, without explicit instruction to do so. The one sanctioned
edit is the `<!-- favicons:start/end -->` block that `add_favicons.py`
maintains in their `<head>` (added on explicit instruction); leave it
there.

## Weekly batch checklist

Run `python sync_catalog.py` as the last step of every weekly batch,
before committing. Nothing in the batch pipeline (`parse_shein.py` ->
`classify.py` -> `fetch_images.py` -> `build_outfits.py`) touches
`products.json` — those four scripts only get you to a proposed outfit
grouping in `outfits.csv`. Someone still hand-creates the actual outfit
directories, downloads photos, writes the detail pages, and inserts
category-page cards, and it's easy to finish that step without also
updating the catalog. That's exactly what happened to the Sept 15
business-casual, old-money, and streetwear batches — nine products with
complete, live pages that never appeared in the shop grid until caught
weeks later. `sync_catalog.py` scans `outfits/` and `videos/` for detail
pages missing a `products.json` record (plus the reverse: stale records
whose page no longer exists, and records with a missing thumbnail) and
reports them. Pass `--append` to add the missing records automatically —
it still flags `item_type` and `data_new` for manual review on every new
record, since neither has a reliable source outside human judgment.
New records get an `added` date from the campaign slug.
Items 1 and 2 (page with no record, record with no page) make the script
exit 1, and the `catalog-check.yml` workflow runs it on every push and
PR to main, so a batch that skips this step fails CI.
Item 8 also fails CI (exit 1) when a `<picture>` WebP or its fallback JPEG is missing.
Item 13 also fails CI: any remote image on `gift-guide/index.html` fails. Every gift guide photo is self-hosted in `gift-guide/img/`, and `GIFT_GUIDE_REMOTE_ALLOWLIST` in `sync_catalog.py` is deliberately empty.

**New item_type? Add it to `categories.json`.** The products page
(`products/`) puts every product in a tab (Outerwear, Tops, Bottoms,
Footwear, Accessories, Fan Gear) and a sub-chip using the rules in
`categories.json`: `item_types` maps each `item_type` to a tab, and
keywords in the product name pick the sub-chip. `sync_catalog.py`
report item 10 fails (exit 1, so CI fails) when any record's
`item_type` isn't listed in `item_types`, so a batch can't land with
products that have no tab. Item 10 also fails on a record with no valid
`added` date. `--append` sets `added` (YYYY-MM-DD, used by the Newest
sort) from the campaign slug's date, so check it on new records. Item 10
warns, without failing, about any product whose name has a team name
but nothing that shows it's licensed (add its id to `fan_gear.include`
or `fan_gear.exclude`), and about any product that matches no
sub-chip (add a keyword, or an `overrides` entry). Fan Gear is
officially licensed items only. To take a product off the products page
but keep its detail page live (old pins still work), add its id to
`hidden`. Run `py -3 categories.py` to see every tab and sub-chip with
its count.

**New campaign? Add it to `generator.json` themes.** The Random Outfit
Generator (`generator/`) only shuffles products from campaigns listed
under one of its themes (Gameday, Date Night, Business Casual,
Streetwear, Casual) or under `unthemed` (Theme = Any only).
`sync_catalog.py` report item 11 fails (exit 1, so CI fails) when a
campaign in `products.json` isn't listed, or `generator.json` names a
campaign, category or product that doesn't exist. The slot categories,
style rules, budget tiers and exclusions live in the same file. Run
`py -3 outfit_generator.py` to see each theme's pool sizes and which
budget tiers can build an outfit (the page greys out the rest).
Out-of-season categories go in `seasonal_off` (Shorts and Sandals &
Slides are off for the winter): delete an entry to bring it back.

**`data/dead_links.json` is machine-written: don't edit it in a batch.**
The weekly `affiliate-link-check.yml` workflow runs
`check_affiliate_links.py`, which checks each SHEIN product by its plain
ca.shein.com page from `goods_id` (never the affiliate link: fetching
one counts as a click), and commits the file to main ("Update dead
links [skip ci]") when it changes. A product dead in 2 weekly runs is
`confirmed`, and the generator (page and `outfit_generator.py`) leaves
it out of every pool. SHEIN's bot check, 403/429 and timeouts are
`unknown` and never count. `sync_catalog.py` item 11 warns, without
failing, about an entry whose id is gone from `products.json` (deleting
that entry by hand is safe). The one hand edit: a product that's still
listed but SOLD OUT reads as ok to the script, so to keep it out of the
generator add a `confirmed` entry (`consecutive` 2) whose `note` starts
with `manual:`. Runs never change or remove a `manual:` entry, so delete
it by hand when the product is back in stock. Hide it from the products
page too (`categories.json` `hidden`), and take it out of both places
together. A product gone for good with no replacement yet gets the same
two entries plus `"discontinued": true` on its record: its page's
button reads "See the full outfit" and links to `../` (the outfit
page), its price line says it's no longer available, and
`add_analytics.py` gives that page the tag only, with no
`affiliate_click` (so item 6 doesn't ask for an outbound `.shop` link).
Currently discontinued: `gameday/gameday-oct-5-2/tee` (Ja'Marr Chase
tee), off Amazon. (The Bijan Robinson jersey, `gameday/gameday-oct-5-4/jersey`,
was replaced in place by the black Nike Game jersey from Fanatics in Dec 2026.) Swapping in a replacement means a new link and record
values, and removing all three markers. Currently sold out (remove from both `data/dead_links.json` and
`hidden` when it's back): `trending-products/trending-products-nov-2-2/yellow-wash-jeans`,
`trending-products/trending-products-oct-26-2/lace-up-boots`.

**The weekly lychee check must never open an affiliate link.** Each
request counts as a click. `link-check.yml` reads its excludes from
`.github/lychee.toml`, then lists the links without requesting them and
stops the job if any host isn't on its `ALLOWED_HOSTS` list. So a new
retailer or affiliate network fails the check until you add it: to the
excludes if a request could count as a click, else to `ALLOWED_HOSTS`.
Don't add `--verbose`: it prints every excluded URL in the log.
Fanatics links (Impact's `93n6tx.net`) are in the excludes.

**Amazon links must carry one of Jesse's tags.** amazon.ca:
`thatfootballg-ca-20`, `thatfootballg-us-20` or `thatfootballg-20`;
amazon.com: `thatfootbal01-20`. Any other tag (41 links had
`thatfootbal05-20` until Nov 2026), or none, earns nothing.
**US-tag rule (Nov 16 batch on):** write new links as
`https://www.amazon.com/dp/<ASIN>?tag=thatfootbal01-20` and give the
record `"amazon_store": "com"`. Only when you've checked that the ASIN
isn't on amazon.com, link `https://www.amazon.ca/dp/<ASIN>?tag=thatfootballg-ca-20`
and set `"amazon_store": "ca-only"`. `amazon_store` goes on Amazon
records only, and `--append` doesn't set it.
`sync_catalog.py` report item 16 fails (exit 1, so CI fails) on any
Amazon link in a tracked page or data file with another tag or none
(`VALID_AMAZON_TAGS`), and on any Amazon record whose `week` or `added`
is 2026-11-16 or later (`AMAZON_US_RULE_FROM`), or that is a gift guide
listing, when its `amazon_store` is missing, its link is amazon.ca
without `ca-only`, or it says `com` but the link isn't amazon.com with
`thatfootbal01-20`. Older records and page links on amazon.ca still
pass: item 16 just prints one WARNING line counting amazon.com,
amazon.ca, amzn.to and link.amazon links, to track the switch (action
item #110).
**Older links (#110): `amazon_us_links.py`.** `check` loads the plain
`amazon.com/dp/<ASIN>` page (no tag, so not a click) 20–30 s apart, stops at
the first CAPTCHA or block, and saves each result to
`data/amazon_asin_marketplace.json` (`com` / `ca`), so it resumes without
re-checking. `apply` rewrites every link whose ASIN has a result, sets
`amazon_store`, and appends the before/after rows to
`data/amazon_us_switch.csv`. Item 16 fails on a link whose store
contradicts that file, on a tag from the other store, and on any record
whose `amazon_store` doesn't match its link. The first run (Dec 1 2026)
hit a CAPTCHA at once: the ASINs still to check are in
`data/amazon_us_pending.csv`. Don't retry from a blocked machine in a
loop, and never use third-party ASIN checkers or proxies (Associates
terms). `link.amazon` links carry no ASIN and resolving one counts as a
click, so those 16 products need their ASIN from Associates Central.
It reads amzn.to links through
`data/amazon_short_links.json`, resolving and adding any new one (one
redirect hop, Amazon itself is never fetched), so commit that file when
it changes.

**SHEIN "From CA$X" prices.** When a SHEIN listing shows a "From CA$X" price
(the price varies by size or colour), store and display the price of size M
(size L if M isn't offered), default colour, before any coupon or "Estimated"
discount. That is the `price` in `products.json`, on the page and on the pin.
Never use the "From" figure or a coupon price.

**New SHEIN product? Set its seller during sourcing.** Every SHEIN
record in `products.json` carries `seller`: `"shein"` (sold by SHEIN
itself), `"marketplace"` (a third-party store on SHEIN's marketplace),
or `"unchecked"` (nobody has looked yet; only the records that predate
the field start out this way). Amazon and Awin records have no
`seller`. When sourcing a batch, check who sells each SHEIN product on
its SHEIN page and record it with `py -3 set_seller.py <id>
shein|marketplace` (or many at once with `--from <file>`, one
`<id> ... <value>` per line). Don't leave new products `unchecked`.
`--append` gives new SHEIN records `seller: null`, and
`sync_catalog.py` report item 12 fails (exit 1, so CI fails) on any
SHEIN record whose `seller` is missing or not one of the three values,
or any Amazon/Awin record that has one; it also prints the shein /
marketplace / unchecked counts. Marketplace products never get a pin:
`make_product_pin.py` refuses them (and warns on unchecked ones), and
`make_pinterest_csv.py` blocks any product pin of one and lists
unchecked ones in its report. `set_seller.py` rewrites
`unchecked_sellers.txt` (unchecked ids, goods ids and plain SHEIN product URLs, never affiliate links, newest
batch first) on every run, so working down that file is the backlog;
`py -3 set_seller.py --list` just refreshes it. The shared rules live
in `sellers.py`, for any future pin script to import.

**Gift guide listings.** Products that appear only on the holiday gift
guide (`gift-guide/index.html`) have no detail page, but they're in
`products.json` so the seller gates, the link and tag checks and CI
cover them. They can be SHEIN, Amazon, Awin or Fanatics (Impact link,
tile tagged `retailer fanatics`, no extra field). `--append` can't make
them (it only reads detail pages), so write the record by hand:
`detail_page_url` is `gift-guide/index.html`, `outbound_url` and `image`
are the tile's link and photo, `price` is null, and the id is listed in
`categories.json` `hidden` (campaign `holiday-2026` sits in
`generator.json` `unthemed`). Amazon listings carry `asin`, Awin ones
`merchant`, SHEIN ones `goods_id` and `seller`. `holiday_pin` (`S02`
etc.) is optional: add it once `holiday-2026/pins/<pin>_holiday.png`
exists, since pins can come later. `gift_guide.py` holds the rule; the
page-based scripts skip these records, and `sync_catalog.py` report item
2 fails if a listing's tile leaves the gift guide, it isn't hidden, it
has a price, its `asin` or `merchant` is missing, or a pin it names has
no image. A gift guide product whose goods_id is already in the catalog
keeps that record and just gets `holiday_pin` added. Don't create a
second record for it.

**Fanatics jerseys (Impact).** Fanatics products link through the
Impact tracking domain only (`https://fanatics.93n6tx.net/...`), never
to fanatics.com or fanatics.ca directly (those earn nothing), and never
open an Impact link to check it (it counts as a click).
`sync_catalog.py` classifies them as retailer `"Fanatics"`
(`FANATICS_HOSTS`). The record's `price` is the regular Fanatics.ca CAD
price (never a promo-code or sale price), `currency` `"CAD"`, and the
detail page shows it with `product:price:amount` / `product:price:currency`
meta tags like a SHEIN page. Fanatics records have no `seller`, no
schema block and no product pin (`make_product_pin.py` is SHEIN-only).
The photo is the Fanatics product photo (`"ai_image": false`). Add a
licensed jersey whose name doesn't show it's licensed to
`categories.json` `fan_gear.include`. The site footer
(`add_analytics.DISCLOSURE`) names Fanatics, and a pin with a Fanatics
item gets a disclosure naming only the partners in it, built from
`disclosure_template` and `disclosure_partner_names` in
`pin_settings.json` (e.g. "As an Amazon Associate and Fanatics
affiliate, I earn from qualifying purchases. Prices may change.").

Then run `python add_product_schema.py` (after any `--append`, since it
reads `products.json`). It writes the schema.org Product JSON-LD block
into every SHEIN detail page's `<head>` between
`<!-- product-schema:start/end -->` markers, and refreshes any block
whose price, description, or link has changed. Amazon and Awin pages
deliberately get no block (no price is shown on them, so there's nothing
to mark up), and neither do `image_pending` pages until their photo
exists (Google treats a Product without `image` as an invalid merchant
listing). The offer's `availability` is OutOfStock for any product
confirmed in `data/dead_links.json` (manual SOLD OUT entries
included), else InStock. The same script keeps three Rich Pin meta
tags in line on every product page: `og:title` is the short `<title>`
(without " • ThatFootball12", with a brand from `KNOWN_BRANDS` put
in front when the full name has one, e.g. "New Era 9FORTY Adjustable
Hat"), and on SHEIN pages `og:price:amount` /
`og:price:currency` copy the `product:price:*` tags and
`og:availability` follows the same sold-out rule. Don't hand-edit
those. `sync_catalog.py`'s report item 4 flags any page whose
block or those tags are missing or stale, so a clean `sync_catalog.py`
run means the schema is current too. Rerun it after a dead-links
change.

Then run `python add_analytics.py`. It writes the Google Analytics 4 tag
(`G-E3HV1TFPEN`) into every site page's `<head>`, right after
`<meta charset>`, between `<!-- analytics:start/end -->` markers. On
product detail pages it adds `affiliate_click` tracking for the `.shop`
link, with parameters from the page's `products.json` record (value and
currency for SHEIN only). On legacy link-list campaign pages and the
homepage it tracks the `.link-card`/`.affiliate-banner` links from their
domain and text. New batch pages and changed product records get picked
up automatically. It deliberately leaves out `archive/`, the root
redirect stubs, and the `googlec…html` Search Console file.
The tag uses Google Consent Mode v2 (since Nov 30 2026): gtag.js loads
for every visitor with all four consent signals defaulted to denied, so
visitors who decline are still counted as cookieless pings, and a stored
or clicked Accept grants `analytics_storage` only (ad signals stay
denied). `affiliate_click` fires in both states. The Moosehill/Awin
banner still loads only after Accept. The same script writes a site footer
(`<!-- site-footer:start/end -->`, before `</body>`) with the affiliate
disclosure, a link to `privacy/`, and a "Cookie settings" button to
change the choice. Never paste a raw Google tag into a page: it would
skip the consent default, and report item 6 flags it.
If `privacy/index.html` changes materially, bump `CONSENT_VERSION` in
`add_analytics.py` so every visitor gets asked again. It is 3 (since the
Nov 30 2026 Consent Mode switch): a stored `tf12_consent` with any other
`v` counts as no choice, so the banner shows and consent stays denied.
`sync_catalog.py`'s report item 6 flags any page whose block is missing
or stale, and any detail page with no outbound `.shop` link.

Then run `python add_favicons.py`. It writes the favicon and
apple-touch-icon `<link>` tags (icons in `assets/icons/`, relative
hrefs) right before `</head>` on every page, root redirect stubs and
`archive/` included, between `<!-- favicons:start/end -->` markers. A
new page copied from an existing one already carries the block, and the
script corrects its relative path if the new page sits at a different
depth. `sync_catalog.py`'s report item 9 flags any page whose block is
missing or stale.

Then run `python add_fonts.py`. The site's fonts (Anton, Oswald,
Poppins) are self-hosted in `assets/fonts/web/` (latin WOFF2 files,
OFL licences in `assets/fonts/`), so no page contacts Google before a
cookie choice. The script writes a `<!-- fonts:start/end -->` block
(preloads plus inline `@font-face` rules, relative paths) into every
page except the redirect pages, and removes any Google Fonts `<link>`
or preconnect tag. A new page copied from an existing one already
carries the block, and the script corrects its relative paths. Never
paste a Google Fonts link into a page: `sync_catalog.py`'s report item
14 fails (exit 1, so CI fails) on any `googleapis.com` or `gstatic.com`
reference on a non-stub page, any page missing the block or with a
stale one, and any missing font file. `--check` reports without
changing anything.

Then run `python add_canonical.py`. It writes a self-referencing
`<link rel="canonical">` and a matching `og:url` (the page's own
absolute URL, trailing slash, no query string, the same URL the sitemap
lists) between `<!-- canonical:start/end -->` markers on the homepage,
`products/`, `generator/`, `gift-guide/`, `privacy/` and every page
under `outfits/` and `videos/`. Pins carry UTM tags, so without it
Google can index each `?utm_...` URL as its own page. A new page copied
from an existing one carries the old page's block (and maybe its old
`og:url`): the script points it at the new page and removes any
canonical or `og:url` outside the block. Never type either tag by hand.
It leaves redirect pages (the root stubs keep their canonical to the
real page), `blog/` (`build_blog.py` writes its own), `work-with-me/`
and `archive/` alone. `sync_catalog.py`'s report item 17 fails (exit 1,
so CI fails) on any page whose canonical or `og:url` isn't its own URL,
and on any sitemap `<loc>` that doesn't equal its page's canonical.
`--check` reports without changing anything.

Then run `py -3 write_latest_outfits.py`. It writes the "Latest outfits"
row on `products/` (between `<!-- latest-outfits:start/end -->` markers):
the newest campaign page in each outfit category, newest first, 5 of
them (`LATEST_COUNT`), by the date in the folder name (base page when a
category has `-2`, `-3`, ... pages for the same date; same-date ties in
`CATEGORY_ORDER`). Never type that row by hand. `sync_catalog.py`'s
report item 18 fails (exit 1, so CI fails) when the row is missing or
stale. `--check` reports without changing anything.

Then run `python write_sitemap.py` and commit the regenerated
`sitemap.xml` and `sitemap-*.xml` files with the batch. `sitemap.xml` is
a sitemap index (the URL submitted in Search Console) pointing to
`sitemap-pages.xml`, `sitemap-outfits.xml`, `sitemap-products.xml` and
`sitemap-blog.xml`. Together they list the homepage, the shop grid,
every category and campaign page, and every product detail page in
`products.json`, and leaves out redirect pages (the root redirect
stubs and retired campaign pages, detected by their meta refresh) and
`archive/`. `<lastmod>` comes from each file's last git commit, with
today's date for anything not committed yet, so running it right before
the batch commit gives new pages the batch date. `sync_catalog.py`'s
report item 5 flags pages missing from `sitemap.xml`, entries whose
page is gone, and out-of-date `<lastmod>` dates.

So the order is: `sync_catalog.py` (plus `--append` if needed, then set
`item_type`/`data_new`, set each new SHEIN `seller`, check `added`, and add any new item_type to
`categories.json` and any new campaign to `generator.json`), then
`add_product_schema.py`, then `build_blog.py` (see Blog below: product
cards read `products.json`, so a changed record changes posts), then
`add_analytics.py`, then
`add_favicons.py`, then `add_fonts.py`, then `add_canonical.py`, then
`write_latest_outfits.py`, then
`write_sitemap.py` last among the writers (the scripts before it,
`add_fonts.py`, `add_canonical.py` and `write_latest_outfits.py` included, edit
pages, and each edit moves that page's `<lastmod>`), then
`sync_catalog.py` once more to confirm it's clean.

Once the batch's outfit photos are wired up (and its `products.json`
records exist, since the price comes from there), run
`py -3 make_outfit_pin.py --batch <date>` (e.g. `--batch oct-12`, which
also covers `-oct-12-2`, `-oct-12-3`, ...). It writes the Pinterest pin
image `outfit-pin.jpg` into each campaign folder from its
`outfit-preview.*`, with the price overlay that used to be added by hand
in Gemini: "UNDER CA$X!" from the outfit's total rounded up to the next
$5 (CA$ when every item is CAD, as SHEIN prices are), or "FULL FIT ↓"
when any item has no stored price (Amazon, Awin), under "SHOP THE LOOK" ("ON SALE NOW" if any item has a discount, unless
you pass `--no-sale-line`, as the Oct 26 / Nov 2 batch did). The
site keeps using the plain `outfit-preview`, which the script never
modifies. It prints one line per pin naming the path it took:
`overlay` (text in a fade over the photo's own floor) or `shrink` (photo
shrunk onto a 2:3 canvas with the text in new space below it).
`outfit-preview` must be the clean Gemini photo with NO text on it: the
script adds its own, so a preview with a baked-in price ends up with two
(most oct-5 and oct-12 previews have one). New Gemini photos should be
2:3, full body, head to shoes, filling about 85–90% of the image
height. That framing leaves no floor for the text, so these pins take
the `shrink` path.
Commit the `outfit-pin.jpg` files with the batch: their URLs on the
live site are the public Media URLs for the Pinterest bulk upload.

**Required for every batch:** once the batch is wired up (product
photos in place and `products.json` records written, since the price
comes from there), run
`py -3 make_product_pin.py --pick 20 --batch <date>` (e.g.
`--batch oct-12`, which also covers `-oct-12-2`, `-oct-12-3`, ...), and
commit the images with the batch, before any pin CSV is built. Skipping
it means every product pin goes out as the plain photo with no price
tag (the Nov 2 batch did, and had to be fixed after the fact), so
`make_pinterest_csv.py` refuses a batch where none of the SHEIN
product pins has a `product-pin.jpg`. It
picks the batch's 20 best SHEIN deals (any with `discount_percent` of
20 or more first, biggest discount first, then the rest cheapest first;
smaller discounts don't count), prints the list, and writes the
Pinterest pin `product-pin.jpg` into each product's folder: a 1000x1500
pin with the product photo above "SHOP NOW" / "UNDER CA$X!" (the price
rounded up: to the next dollar under $10, else to the next $5). Amazon
and Awin products, products with no price, and `image_pending` products
are skipped. The product's own photo is never modified. Add `--dry-run`
to see the list without writing anything. `--no-inflated` leaves out
records with `inflated_original: true`, `--max-price X` anything over
$X, and `--skip <id>` (repeatable) one record; records with
`reserve: true` never get a pin, and `--pick` leaves out anything
confirmed dead or sold out in `data/dead_links.json`. Oct 26 and
Nov 2 used `--no-inflated`. Since the Oct 26 batch, new records
also carry `week` (the pin week, e.g. `oct-26`), `inflated_original`
and `goods_id` (SHEIN's product id, one per colour). Check a new batch's
goods ids against `products.json` to find repeats. Commit the `product-pin.jpg`
files with the batch: their URLs on the live site are the public Media
URLs for the Pinterest bulk upload.

Once the batch (with its `outfit-pin.jpg` and `product-pin.jpg` files,
both required) is merged and live, write the pin copy into
`pinterest/pins_<date>.json` and run
`py -3 make_pinterest_csv.py <date>` (e.g. `oct-19`). It builds
`pinterest/pinterest_bulk_<date>.csv` in Pinterest's bulk-upload
template layout (split into `_1`, `_2`, ... over Pinterest's 200-row
limit) plus `pinterest_bulk_<date>_report.md`. The description is the
copy + the disclosure from `pinterest/pin_settings.json` (the
SHEIN-only wording when every item in the pin is SHEIN, a House of
Blanks line naming only the partners present when any item is Awin, else
the SHEIN + Amazon one) (+ "Image created with AI." on every outfit pin and
Amazon product pin) + the hashtags. Pins are scheduled across the batch week (Mon–Sun), 2 outfit
pins a day with gameday first (over 14 outfits spread evenly across all
7 days), product and gift pins filling the days evenly,
10:00–23:00 Atlantic (9 am–10 pm Eastern; `DAY_START_H, DAY_END_H` in
`make_pinterest_csv.py`, with the end hour kept below 24 so nothing
lands on the next day's 00:00), written as UTC (Pinterest reads Publish
date as UTC). **Every pin follows that window**, including gift guide
and holiday pins scheduled by hand or by any other script: nothing
before 10:00 or after 23:00 Atlantic (the overnight Oct 20 gift pins
were hand-scheduled). It validates everything first and writes no CSV if anything
fails: every Link and Media URL must return 200 on the live site (so
the pin images must be pushed first), titles ≤ 100 and full
descriptions ≤ 500 characters, no duplicates, no past publish times,
no "$" in the copy of a pin with an Amazon item, no bare "$" (not
"CA$") in the title, description or alt text of a pin with a SHEIN
item (a report warning for batches before Nov 9), no retailer the
disclosures don't cover (the Awin wording names House of Blanks, so another
Awin merchant needs its own first), and every board and
section must be listed in `pin_settings.json`. Keep that list identical
to the Pinterest account, emojis included: Pinterest silently creates
any board or section it doesn't recognise. The CSV has no column for
alt text or the AI-modified label, so the report lists both to add by
hand after upload. An Amazon gift guide card with no product page gets a
`"type": "gift"` pin (id = the card's data-id): its image comes from
`holiday-2026/pins/` (`<id>_gift.jpg`, else `<id>_holiday.png`, else
`<id>_ai.jpg`, all AI, never the Amazon photo; `make_gift_pin.py` makes
the `_gift.jpg` headline pins, with no price or deal wording). The one
exception is a card whose record has `"ai_image": false` (the
team-licensed N184 mug and N189 coasters, real photo with the logo, on
Jesse's call): its pin is `<id>_photo.jpg` (`make_gift_pin.py --real
--photo <file>`) and gets no AI line or AI-modified label and it links to the card's own anchor
(`gift-guide/#<id>`), or to a product page when the pin names one in `"page"`. A pin batch that doesn't start on a Monday sets `start_date`. `--dry-run` validates and prints the report without
writing anything.
**Thin-section routing (Nov 30 batch on).** `pin_settings.json`
`routing` (applied by `pin_routing.py`, called from
`make_pinterest_csv.py`) can move a pin's hand-set board/section.
Price tiers: Fall Casual and Stadium Streetwear pins go by price (an
outfit's summed item total, a product's `price`), Under $50 meaning
strictly below CA$50.00 and Splurge Worthy ($50+) CA$50.00 and up. A pin
with no total (any Amazon/Awin item) gets no price rule. Streetwear /
Motor Streetwear outfits and streetwear jackets/sneakers at $50+ go to
Men's Fall Streetwear 2026 › Splurge Worthy ($50+). Basics under $20 go
to Under $20, and sweat/fleece/lounge/gym shorts to Shorts. Running
products go to Men's Gym & Training Outfits › Running. Every 3rd Game Day
outfit outside Hockey Night / Basketball / Pink Out / Cold Weather /
Jersey Styling moves to Men's Stadium Streetwear (Off Duty when it has a
licensed item, else Team Colours), and so does the weekly Stadium
Streetwear Outfit Check pin (`"outfit_check": true`). When a pin
qualifies for several sections, the thin one with the fewest pins wins
until it reaches `thin.target` (10). `thin.counts` holds the counts as
of `thin.counted_batches`; later CSVs are added automatically, but pins
moved by hand on Pinterest aren't, so update the counts after a
backfill. The report lists every move and the per-section counts.
`"section_locked": true` keeps a pin where you put it. Weekly sourcing
should include 2–3 running products: `classify.py` prints the count, and
the pin report warns below 2. `py -3 pin_routing.py` rewrites
`pinterest/thin_section_backfill.md`, the list of past pins to move by hand.

**UTM tags (Nov 23 batch on).** Every pin Link on the hub gets UTM tags
from the script; never type them into `pins_<date>.json`:
`utm_source=pinterest`, `utm_medium=social`, `utm_campaign=<batch start
date>` (`week_start`, or `start_date`, e.g. `2026-11-23`),
`utm_content=<campaign slug>-<item slug>` for a product pin
(`trending-products-nov-23-depot-jacket`), `<campaign slug>-outfit` for an
outfit pin (`gameday-nov-23-outfit`) and `gift-guide-<card id>` for a gift
pin (`gift-guide-n163`; the `#N163` fragment stays after the query), all
lowercase with hyphens only, and `utm_term=<pin type>` (outfit, product,
gift). A link that leaves the site (Amazon, SHEIN, Awin) never gets them.
The validation fails the batch on a hub Link without the right tags or
any off-site Link carrying `utm_*`, and the Link-returns-200 check runs
on the tagged URL. Batches starting before `UTM_FROM` (2026-11-23) are
already scheduled on Pinterest and keep their plain links if rebuilt:
don't move `UTM_FROM` back. `test_make_pinterest_csv.py` covers the
rules (`py -3 -m unittest test_make_pinterest_csv`; CI runs it). Never
point a pin at a root redirect stub: its meta refresh drops the query
string, so the visit loses its UTMs (and stubs carry no GA tag).
To read the results in GA4: **Reports > Acquisition > Traffic
acquisition**, primary dimension *Session source / medium*, row
`pinterest / social` (it sits in the Organic Social channel group); add
*Session campaign* as a secondary dimension to split by batch week, and
pick `affiliate_click` in the key events / event count column (if it's a
key event). For per-pin results, **Explore > Free form**: dimensions
*Session manual ad content* (utm_content), *Session campaign*, *Session
manual term* (utm_term) and *Event name*; metrics *Event count* and
*Sessions*; rows *Session manual ad content*, values *Event count*;
filters *Event name* exactly matches `affiliate_click` and *Session
source / medium* exactly matches `pinterest / social`. Drop the event
filter and use *Sessions* to see which pins drive visits. Only visitors
who accept the cookie banner are counted, and new data takes 24–48 hours
to show.

When a page needs a photo that has to be sourced by hand at the
campaign level (e.g. a wrong or missing `outfit-preview.jpg`, which no
`products.json` field tracks), leave an HTML comment containing
`PHOTO NEEDED` at the spot. `sync_catalog.py` report item 7 lists every
one, and its summary line keeps naming them until the comment is
removed along with the fix.

Working-file commits (`batch.txt`, `parsed_products.csv`,
`classified_products.csv`, `outfits.csv`) must blank the `price` of
every Amazon row and the `total_price` of any outfit that includes an
Amazon item. The repo is the live Pages site, so those CSVs are public.

## Blog

The blog (`blog/`) is built from `blog-src/` by `py -3 build_blog.py`.
Never edit anything under `blog/` by hand: every page there carries a
"generated by build_blog.py" comment and is rewritten (or removed) on
the next build. `blog-src/` stays off the live site (`_config.yml`
excludes it from GitHub Pages' Jekyll build, which would otherwise
publish each `post.md` as an unstyled page).

**Adding a post.**
1. Make `blog-src/<slug>/` (lowercase, digits, hyphens; the folder name
   is the URL, `blog/<slug>/`; `drafts` is reserved) and put the post's
   photos in it as JPEGs (the originals: the build makes the 500px
   copies).
2. Write `blog-src/<slug>/post.md`: front matter, then the body (see
   the `build_blog.py` docstring for the full syntax).
3. Start with `draft: true`, run `py -3 build_blog.py`, and check the
   page at `blog/drafts/<slug>/` on the local server.
4. To publish, set `draft: false` and set `date` and `updated` to the
   publish date, then run, in order:
   `py -3 build_blog.py` (moves the post to `blog/<slug>/`, removes the
   draft copy, adds it to the listing), `py -3 add_analytics.py`,
   `py -3 add_fonts.py`, `py -3 add_favicons.py` (each should report no
   changes, since the build writes those blocks itself),
   `py -3 write_sitemap.py` (adds the post), and
   `py -3 sync_catalog.py`, which must end clean (item 15 included).
5. Check `blog/<slug>/` and `blog/` on the local server, then commit
   `blog-src/<slug>/`, `blog/`, `sitemap.xml` and `sitemap-blog.xml`
   together.

**Front matter** (between `---` lines): `title`, `description` (the meta
description), `date` and `updated` (YYYY-MM-DD), `category` (label on
the post and listing), `search_phrase` (the one phrase it targets; a
warning if it's in neither title nor description), `hero` (photo
filename; also og:image and twitter:image), `hero_alt`, `draft`
(true/false), `related` (list of site paths for "Explore more", e.g.
`outfits/gameday/`).

**Body.** Markdown subset: `##`/`###` headings, paragraphs, `-` and `1.`
lists, `| a | b |` tables, `**bold**`, `*italic*`, links (site pages as `/outfits/gameday/`;
they become relative and must exist), `![alt](photo.jpg "Caption")` on
its own line, and `{{product <products.json id>}}` on its own line for a
product card (name, photo, retailer and affiliate link all come from
`products.json`; consecutive lines make one grid). `{{price <id>}}`
prints a SHEIN price inline. A `## FAQ` section with `###` questions
gets FAQPage JSON-LD. Four or more `##` headings add a table of
contents.

**Awin product cards.** The tag and button ("Shop <merchant>") use the
record's `merchant` field (`--append` doesn't set it, so add it to a new
Awin record, or the card falls back to "Shop on Awin").

**Prices.** Never type a price. SHEIN prices come from `products.json`
(the card shows it; `{{price <id>}}` inline). Amazon and Awin products
never show one: a price typed in the block before or after an Amazon
card fails the build. Affiliate links in the text get
`rel="nofollow sponsored noopener"` automatically.

**Drafts** build to `blog/drafts/<slug>/` with `noindex`, are linked from
nowhere, and stay out of the sitemap. `_config.yml` also excludes
`blog/drafts/` from the Jekyll build, so drafts 404 on the live site:
preview them on the local server. `blog-src/sample-post/` is a
permanent draft that uses every feature: it's the template's test page,
so keep it a draft.

`build_blog.py --check` reports without changing anything (exit 1 on
anything stale). `sync_catalog.py` report item 15 fails CI on a
published post missing title, description, date or hero; an unknown
`{{product}}` id; a price next to an Amazon card; a missing or stale
-500 JPEG/WebP; a page out of date with its source; a published post
with `noindex` or a draft in the sitemap; and a post without the
affiliate disclosure. The build writes the analytics/consent, footer,
fonts and favicon blocks itself, and `add_analytics.py`,
`add_fonts.py` and `add_favicons.py` keep them current like every
other page.

## Jersey library

`data/jersey-library.md` is the readable list of one Fanatics jersey per NFL/NHL/NBA team
(player, jersey, colour, style, price, Impact affiliate link); `data/jersey-library.csv` has the same
rows plus photo and product-page URLs. Use these as the centerpiece when building game-day
outfits and gift pins. Prices are regular prices with no promo codes (codes change weekly).
Two NBA picks (Clippers, Bucks) exist only on Fanatics.com and are in USD.
