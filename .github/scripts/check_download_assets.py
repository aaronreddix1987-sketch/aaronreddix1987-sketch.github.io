"""Keep the storefront's two delivery classes honest.

The site has two kinds of /dl/<token>/ pages:

* return pages - after a paid order the buyer lands here and TTI emails the file;
  they must carry no payload and only the safe return links.
* delivery pages - they hand the buyer the file directly from /dl/f/ (PDF) or
  /dl/v/ (video); every payload they link must actually exist and open.

The two free returns keep their PDF beside the page and must not turn into a
paid return page.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from check_storefront_routes import BASE, Links

FREE = {"d7417c1cc08d": "the-ai-company-map.pdf", "28c88d5f65aa": "ai-team-starter-kit.pdf"}
MARKER = 'data-tti-order-return="private-email"'
SAFE = {urljoin(BASE, path) for path in ("/", "/contact.html#order-help", "/download-shop.html")}
PAYLOAD_PREFIXES = ("dl/f/", "dl/v/")
MAGIC = {"dl/f/": b"%PDF-", "dl/v/": b"ftyp"}


def paid_return(html):
    links = Links("/", html).links
    return MARKER in html and "<script" not in html.lower() and {link for link, _ in links} == SAFE


def payload_links(html):
    links = {link for link, _ in Links("/", html).links}
    return {path for path in (link[len(BASE):] for link in links if link.startswith(BASE))
            if path.startswith(PAYLOAD_PREFIXES)}


def fetch(base, path, *, partial=0):
    headers = {"Range": f"bytes=0-{partial - 1}"} if partial else {}
    with urlopen(Request(urljoin(base, path), headers=headers), timeout=30) as response:
        if urlsplit(response.url).netloc != urlsplit(base).netloc:
            raise ValueError("unexpected host")
        return response.read(partial or 128_000)


def verify(root, page, base):
    slug = page.parent.name
    relative = page.parent.relative_to(root).as_posix() + "/"
    pdf = FREE.get(slug)
    expected = {"index.html", pdf} if pdf else {"index.html"}
    if {p.name for p in page.parent.iterdir()} != expected or any(
        not p.is_file() or p.is_symlink() for p in page.parent.iterdir()
    ):
        return "unexpected files beside the return page"

    html = page.read_text()
    if pdf:
        if MARKER in html or not Links(relative, html).has(urljoin(BASE, relative + pdf)):
            return "free return page no longer links its own PDF"
        with (page.parent / pdf).open("rb") as f:
            if f.read(5) != b"%PDF-":
                return "free PDF is invalid"
        if base and fetch(base, relative + pdf, partial=5) != b"%PDF-":
            return "live free PDF is invalid"
        return None

    if paid_return(html):
        return None

    payloads = payload_links(html)
    if not payloads or "<script" in html.lower():
        return "neither a paid return page nor a delivery page"
    for payload in sorted(payloads):
        local = root / payload
        magic = MAGIC[next(prefix for prefix in MAGIC if payload.startswith(prefix))]
        if not local.is_file() or local.is_symlink():
            return "delivery payload is missing from the repo"
        with local.open("rb") as f:
            if magic not in f.read(64):
                return "delivery payload is not a real file"
        if base and magic not in fetch(base, payload, partial=64):
            return "live delivery payload is unreadable"
    return None


def scan(root, base):
    pages = sorted(root.glob("dl/*/index.html"))
    slugs = {page.parent.name for page in pages}
    if (len(pages) < 76 or not FREE.keys() <= slugs
            or (root / "_build").exists() or not paid_return((root / "order-download.html").read_text())):
        print("Unexpected storefront route partition or template.")
        return 1
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda p: verify(root, p, base), pages))
    errors = sorted({result for result in results if result})
    if errors:
        print("Download protection check failed: " + ", ".join(errors))
        return 1
    returns = sum(1 for page in pages if page.parent.name not in FREE and paid_return(page.read_text()))
    deliveries = len(pages) - returns - len(FREE)
    print(f"{'Live' if base else 'Local'}: {returns} paid return pages without files, "
          f"{deliveries} delivery pages with verified payloads, {len(FREE)} free downloads.")
    return 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default=".")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    raise SystemExit(scan(Path(args.root).resolve(), BASE if args.live else None))


if __name__ == "__main__":
    main()
