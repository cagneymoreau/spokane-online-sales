---
title: Product name
# Subcategory heading on the Products page (optional)
category: ""
excerpt: One or two sentences for the catalog card.
price: "$0.00"
# available | amazon | limited | coming_soon | sold_out | future
status: coming_soon
# Path under the site root. Put photos in assets/images/products/
image: /assets/images/products/your-slug.jpg
# Extra photos (optional)
gallery:
  - /assets/images/products/your-slug-2.jpg
# Stripe Payment Link (Dashboard → Payment links). Paste the https://buy.stripe.com/... URL.
# A coming_soon product goes on sale by itself once a link is here.
stripe_url: ""
# Sold in versions? Use one link per option instead:
# options:
#   - name: Single loop
#     price: "$149"
#     stripe_url: ""
# Shown under the buy button, e.g. Free shipping
shipping: ""
featured: false
specs:
  SKU: ""
  Origin: Spokane, Washington
files:
  - name: Instruction manual
    path: /assets/files/your-slug/manual.pdf
    note: PDF
---

Write the sales page here in normal Markdown.

## Highlights

- Point one
- Point two

## In the box

- Item

## Using it

Instructions, safety, care.

Photos and PDFs are just files in this repo. GitHub Pages will serve them. Keep each file under 100 MB; keep the whole repo comfortably under about 1 GB.
