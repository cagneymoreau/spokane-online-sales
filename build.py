#!/usr/bin/env python3
"""Build the static site into _site/."""

from __future__ import annotations

import json
import os
import shutil
from datetime import date
from pathlib import Path

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"
PRODUCTS = ROOT / "products"
PAGES = ROOT / "pages"
ASSETS = ROOT / "assets"
OPEN = ROOT / "open"
VIEWER = ROOT / "viewer"
OUT = ROOT / "_site"


def load_yaml(path: Path):
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


# Wording shown above the title for each status. "available" shows nothing.
STATUS_LABELS = {
    "amazon": "Available on Amazon",
    "limited": "Available limited quantity",
    "coming_soon": "Coming soon",
    "sold_out": "Sold out",
    "future": "Future project",
}


def split_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return {}, text
    meta = yaml.safe_load(parts[1]) or {}
    return meta, parts[2]


def md_to_html(text: str) -> str:
    return markdown.markdown(text, extensions=["extra", "smarty"])


def url_join(baseurl: str, path: str) -> str:
    path = path if path.startswith("/") else f"/{path}"
    if not baseurl:
        return path
    return f"{baseurl.rstrip('/')}{path}"


def write(path: Path, html: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")


def load_products() -> list[dict]:
    items = []
    if not PRODUCTS.exists():
        return items
    for path in sorted(PRODUCTS.glob("*.md")):
        if path.name.startswith("_"):
            continue
        try:
            meta, body = split_frontmatter(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as exc:
            raise SystemExit(f"YAML error in {path}: {exc}") from exc
        slug = path.stem
        product = {
            **meta,
            "slug": slug,
            "url": f"/products/{slug}/",
            "body_html": md_to_html(body),
            "gallery": meta.get("gallery") or [],
            "files": meta.get("files") or [],
            "specs": meta.get("specs") or {},
            "status": meta.get("status") or "available",
            # Buy options, each with its own Stripe link (for example single loop and dual loop).
            "options": meta.get("options") or [],
        }
        # Pasting a Stripe link is all it takes: a coming-soon product with a link goes on sale.
        has_link = product.get("stripe_url") or product.get("payment_url") or product.get("shopify_url") \
            or any(o.get("stripe_url") for o in product["options"])
        if has_link and product["status"] == "coming_soon":
            product["status"] = "available"
        product["status_label"] = STATUS_LABELS.get(product["status"], "")
        product["on_sale"] = product["status"] in ("available", "amazon", "limited")
        items.append(product)
    # Front-matter `order` sets the card order (lowest first), then the title.
    items.sort(key=lambda p: (p.get("order", 999), p.get("title") or p["slug"]))
    return items


def ld(data: dict) -> str:
    """JSON-LD text that is safe inside a <script> tag."""
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def organization_ld(site: dict, absolute) -> dict:
    same_as = [u for u in (site.get("owner_url"), site.get("linkedin_url")) if u]
    data = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": site.get("title"),
        "legalName": site.get("legal_name"),
        "url": absolute("/"),
        "logo": absolute("/assets/images/logo-square.png"),
        "description": " ".join(str(site.get("description") or "").split()),
        "email": site.get("email"),
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "Spokane",
            "addressRegion": "WA",
            "addressCountry": "US",
        },
    }
    if site.get("owner_name"):
        data["founder"] = {"@type": "Person", "name": site["owner_name"], "url": site.get("owner_url")}
    if same_as:
        data["sameAs"] = same_as
    return data


def product_ld(product: dict, site: dict, absolute) -> dict:
    images = [product.get("image"), *product["gallery"]]
    data = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product.get("title"),
        "description": product.get("excerpt"),
        "category": product.get("category"),
        "url": absolute(product["url"]),
        "image": [absolute(i) for i in images if i],
        "brand": {"@type": "Brand", "name": site.get("title")},
        "manufacturer": {"@type": "Organization", "name": site.get("legal_name"), "url": absolute("/")},
        "additionalProperty": [
            {"@type": "PropertyValue", "name": str(k), "value": str(v)}
            for k, v in product["specs"].items()
        ],
    }
    # An offer is only stated once the product has a price and can be bought.
    money = lambda s: str(s or "").replace("$", "").replace(",", "").strip()
    sold = [o for o in product["options"] if o.get("stripe_url") and money(o.get("price"))]
    if sold and product["on_sale"]:
        data["offers"] = [
            {
                "@type": "Offer",
                "name": o.get("name"),
                "price": money(o["price"]),
                "priceCurrency": "USD",
                "availability": "https://schema.org/InStock",
                "url": absolute(product["url"]),
            }
            for o in sold
        ]
        return data
    price = money(product.get("price"))
    if price and not product["options"] and product["status"] == "available":
        data["offers"] = {
            "@type": "Offer",
            "price": price,
            "priceCurrency": "USD",
            "availability": "https://schema.org/InStock",
            "url": absolute(product["url"]),
        }
    return data


def main() -> None:
    site = load_yaml(ROOT / "site.yaml")
    baseurl = os.environ.get("BASEURL", site.get("baseurl") or "")
    site["baseurl"] = baseurl
    site["year"] = date.today().year
    # The Try it button and page appear once try_it.live is true in site.yaml. TRY_IT_KEY and TRY_IT_URL are for testing.
    try_it = site.setdefault("try_it", {})
    try_it["turnstile_key"] = os.environ.get("TRY_IT_KEY", try_it.get("turnstile_key") or "")
    try_it["signup_url"] = os.environ.get("TRY_IT_URL", try_it.get("signup_url") or "")
    site["try_it_on"] = bool((try_it.get("live") or "TRY_IT_KEY" in os.environ) and try_it["turnstile_key"] and try_it["signup_url"])

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATES)),
        autoescape=select_autoescape(["html"]),
    )
    env.globals["site"] = site
    env.globals["url"] = lambda path: url_join(baseurl, path)

    site_url = str(site.get("url") or "").rstrip("/")
    absolute = lambda path: f"{site_url}{url_join(baseurl, path)}"
    listed: list[str] = []  # page paths for sitemap.xml

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    (OUT / ".nojekyll").write_text("", encoding="utf-8")

    if ASSETS.exists():
        shutil.copytree(ASSETS, OUT / "assets")

    # Guest gate opener: a fixed, self-contained page that product invites link to.
    if OPEN.exists():
        shutil.copytree(OPEN, OUT / "open")

    # Unit file viewer: a fixed, self-contained page that reads a downloaded settings file in the browser only.
    if VIEWER.exists():
        shutil.copytree(VIEWER, OUT / "viewer")

    cname = ROOT / "CNAME"
    if cname.exists():
        shutil.copy2(cname, OUT / "CNAME")

    # Search engine ownership files (Google, Bing) must sit at the site root.
    for proof in [*ROOT.glob("google*.html"), *ROOT.glob("BingSiteAuth.xml")]:
        shutil.copy2(proof, OUT / proof.name)

    products = load_products()

    pages = {
        "index.html": (
            "home.html",
            {
                "products": products,
                "page": {"title": "Home", "url": "/"},
                "jsonld": ld(organization_ld(site, absolute)),
            },
        ),
        "products/index.html": (
            "catalog.html",
            {"products": products, "page": {"title": "Products", "url": "/products/"}},
        ),
        "404.html": ("404.html", {"page": {"title": "Page not found", "url": "/404.html"}}),
    }

    if site["try_it_on"]:
        pages["try/index.html"] = ("try.html", {"page": {"title": "Try it", "url": "/try/"}})

    for rel, (template_name, ctx) in pages.items():
        html = env.get_template(template_name).render(**ctx)
        write(OUT / rel, html)
        if rel != "404.html":
            listed.append(ctx["page"]["url"])

    for md_path in sorted(PAGES.glob("*.md")):
        meta, body = split_frontmatter(md_path.read_text(encoding="utf-8"))
        slug = str(meta.get("permalink") or md_path.stem).strip("/")
        body = env.from_string(body).render()
        page = {
            **meta,
            "url": f"/{slug}/",
            "body_html": md_to_html(body),
        }
        html = env.get_template("page.html").render(page=page)
        write(OUT / slug / "index.html", html)
        listed.append(page["url"])

    for product in products:
        html = env.get_template("product.html").render(
            page={**product, "title": product.get("title")},
            product=product,
            jsonld=ld(product_ld(product, site, absolute)),
        )
        write(OUT / "products" / product["slug"] / "index.html", html)
        listed.append(product["url"])

    # The unit file viewer is a public tool; the guest gate opener (/open/) is reached by invite only.
    if VIEWER.exists():
        listed.append("/viewer/")

    today = date.today().isoformat()
    entries = "".join(
        f"  <url><loc>{absolute(path)}</loc><lastmod>{today}</lastmod></url>\n" for path in listed
    )
    write(
        OUT / "sitemap.xml",
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}</urlset>\n",
    )
    write(OUT / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {absolute('/sitemap.xml')}\n")

    print(f"Built {OUT} ({len(products)} products)")


if __name__ == "__main__":
    main()
