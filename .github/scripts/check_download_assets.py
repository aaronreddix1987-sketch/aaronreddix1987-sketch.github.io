"""Keep paid return pages free of payloads and preserve the two free returns."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from check_storefront_routes import BASE, Links

FREE = {"d7417c1cc08d": "the-ai-company-map.pdf", "28c88d5f65aa": "ai-team-starter-kit.pdf"}
MARKER = 'data-tti-order-return="private-email"'
SAFE = {urljoin(BASE, path) for path in ("/", "/contact.html#order-help", "/download-shop.html")}


def paid_return(html):
    links = Links("/", html).links
    return MARKER in html and "<script" not in html.lower() and {link for link, _ in links} == SAFE


def fetch(base, path, *, pdf=False):
    headers = {"Range": "bytes=0-31"} if pdf else {}
    with urlopen(Request(urljoin(base, path), headers=headers), timeout=15) as response:
        if urlsplit(response.url).netloc != urlsplit(base).netloc:
            raise ValueError("unexpected host")
        return response.read(5 if pdf else 128_000)


def verify(root, page, base):
    slug = page.parent.name
    relative = page.parent.relative_to(root).as_posix() + "/"
    pdf = FREE.get(slug)
    expected = {"index.html", pdf} if pdf else {"index.html"}
    if {p.name for p in page.parent.iterdir()} != expected or any(
        not p.is_file() or p.is_symlink() for p in page.parent.iterdir()
    ):
        return "unexpected files beside the return page"

    def valid(html):
        if pdf:
            return MARKER not in html and Links(relative, html).has(urljoin(BASE, relative + pdf))
        return paid_return(html)

    if not valid(page.read_text()):
        return "unsafe or missing local return"
    if pdf:
        with (page.parent / pdf).open("rb") as f:
            if f.read(5) != b"%PDF-":
                return "free PDF is invalid"
    if not base:
        return None
    try:
        if not valid(fetch(base, relative).decode("utf-8")):
            return "unsafe or missing live return"
        if pdf and fetch(base, relative + pdf, pdf=True) != b"%PDF-":
            return "live free PDF is invalid"
    except (OSError, ValueError):
        return "live return path unreachable"
    return None


def scan(root, base):
    pages = sorted(root.glob("dl/*/index.html"))
    if (len(pages) != 76 or not FREE.keys() <= {page.parent.name for page in pages}
            or (root / "_build").exists() or not paid_return((root / "order-download.html").read_text())):
        print("Unexpected storefront route partition or template.")
        return 1
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda p: verify(root, p, base), pages))
    errors = sorted({result for result in results if result})
    if errors:
        print("Download protection check failed: " + ", ".join(errors))
        return 1
    print(f"{'Live' if base else 'Local'}: 74 paid return pages without files and 2 free downloads verified.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    raise SystemExit(scan(args.root, BASE if args.live else None))
