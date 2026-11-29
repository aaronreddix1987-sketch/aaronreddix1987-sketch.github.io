"""Check every versioned download page and PDF without printing access paths."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

from check_storefront_routes import BASE, Links


def check_pair(root, page, base):
    folder = page.parent
    relative = folder.relative_to(root).as_posix() + "/"
    pdfs = sorted(folder.glob("*.pdf"))
    if not pdfs:
        return "missing local PDF"

    def verify_links(data):
        parser = Links(relative, data)
        return all(parser.has(urljoin(BASE, relative + pdf.name)) for pdf in pdfs)

    if not verify_links(page.read_text(encoding="utf-8")):
        return "wrong or missing local PDF link"
    for pdf in pdfs:
        with pdf.open("rb") as data:
            if data.read(5) != b"%PDF-":
                return "invalid local PDF"

    if not base:
        return None
    expected_host = urlsplit(base).netloc
    try:
        with urlopen(urljoin(base, relative), timeout=12) as response:
            if urlsplit(response.url).netloc != expected_host or not verify_links(
                response.read(512_000).decode("utf-8")
            ):
                return "wrong or missing live PDF link"
        for pdf in pdfs:
            request = Request(
                urljoin(base, relative + pdf.name), headers={"Range": "bytes=0-1023"}
            )
            with urlopen(request, timeout=12) as response:
                if urlsplit(response.url).netloc != expected_host or response.read(5) != b"%PDF-":
                    return "invalid live PDF"
    except (OSError, ValueError):
        return "download path unreachable"
    return None


def scan(root, base):
    pages = sorted(root.glob("dl/*/index.html"))
    if not pages:
        print("No download pages found.")
        return 1
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda p: check_pair(root, p, base), pages))
    failures = {}
    for result in results:
        if result:
            failures[result] = failures.get(result, 0) + 1
    if failures:
        print(f"Download assets: {sum(failures.values())}/{len(pages)} failed: " +
              ", ".join(f"{count} {reason}" for reason, count in sorted(failures.items())))
    else:
        print(f"Download assets: {len(pages)} pages and their {'live' if base else 'local'} PDFs verified.")
    return int(bool(failures))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    raise SystemExit(scan(args.root, BASE if args.live else None))
