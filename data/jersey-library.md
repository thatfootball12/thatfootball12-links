# Jersey library

`jersey-library.csv` holds one pick per team (32 NFL, 32 NHL, 30 NBA) for building
game-day outfits and gift pins around a team jersey.

- `price_cad` is the regular Fanatics.ca price (promo codes not applied).
- `affiliate_url` is the Impact CA tracking link (media property footballguy121).
- `fanatics_ca_url` is the plain product page, `image_url` the product photo.
- `jersey_color` and `style` (home, icon, statement, captain-patch, rookie-draft, etc.)
  are outfit tags.
- Source of truth for notes and "verify pick" flags is the Jerseys sheet in the
  Claude workbook; regenerate this CSV from it when picks change.
