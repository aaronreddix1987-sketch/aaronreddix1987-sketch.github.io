"""Audit download flows against an external live Stripe checkout projection.

Run from any directory with the path to the read-only preflight JSON.
The Stripe projection is private. Buyer files reside only under the existing
order return paths. This verifies file identity, not payment or delivery.
"""
import argparse
import hashlib
import io
import json
import re
import subprocess
import zipfile
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[2]
HOST = "aaronreddix1987-sketch.github.io"
FILES = {".pdf", ".zip", ".docx", ".xlsx", ".csv", ".mp3", ".mp4"}
BUY = re.compile(r"https://buy\.stripe\.com/[A-Za-z0-9]+")
PAGE = re.compile(r"/dl/[a-f0-9]{12}/")
SHEET = re.compile(r"https://docs\.google\.com/spreadsheets/d/([A-Za-z0-9_-]+)/(copy|export\?format=xlsx)")
PACKS = {
    "Lead Leak Calculator & Missed-Call Tracker": ("missed-call-tracker-offline.zip", "missed-call-tracker.xlsx", "0cf1c60f4729e5046dfcffc3300eefbed631003ae9816605e64735bc1b66addc"),
    "Tax Sale Due Diligence Workbook & Max-Bid Calculator": ("tax-sale-workbook-offline.zip", "tax-sale-calculator.xlsx", "b5a794cd141ef1ea613e6640eeb4448ff55f3b145658f29b344a63f6ea30aaa0"),
    "AI CEO One-Page Playbook (PDF workbook)": ("ai-ceo-playbook-and-scorecard.zip", "seven-day-handoff-scorecard.xlsx", "37cef53b5b2d0f93a753fdea91f14cd14f42f9040b54102ec91f8848cc3153b0"),
}


class Links(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.anchors = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.anchors.append(dict(attrs))


def verify(snapshot_path):
    snapshot = json.loads(snapshot_path.read_text())
    assert snapshot["live"] and snapshot["complete"]
    assert re.fullmatch(r"acct_[A-Za-z0-9]+", snapshot["account"])
    tracked = subprocess.check_output(["git", "ls-files", "-z", "*.html", "*.js"], cwd=ROOT).decode().split("\0")
    buy_links = set()
    for name in tracked:
        if name and name != "download-shop.html" and not name.startswith(("dl/", "_build/")):
            buy_links.update(BUY.findall((ROOT / name).read_text()))
    eligible = {}
    for entry in snapshot["links"]:
        if entry["url"] not in buy_links:
            continue
        assert entry["active"] and entry["items"] and not entry["items_more"]
        target = urlsplit((entry.get("after") or {}).get("redirect", {}).get("url", ""))
        if target.hostname == HOST and PAGE.fullmatch(target.path):
            assert not target.query and not target.fragment
            assert target.path not in eligible
            eligible[target.path] = entry
    checks = Counter()
    for path in eligible:
        directory = ROOT / path.lstrip("/")
        links = Links((directory / "index.html").read_text()).anchors
        local = []
        sheets = {}
        for link in links:
            href = link.get("href") or ""
            parsed = urlsplit(href)
            if href.startswith(path) and Path(parsed.path).suffix.lower() in FILES:
                file = ROOT / parsed.path.lstrip("/")
                assert not parsed.query and not parsed.fragment
                assert file.resolve().parent == directory.resolve()
                assert file.is_file() and file.stat().st_size > 0
                assert "download" in link
                local.append(file)
            elif parsed.hostname == "docs.google.com" and parsed.path.startswith("/spreadsheets/"):
                match = SHEET.fullmatch(href)
                assert match, "Unexpected spreadsheet link"
                assert match[2] not in sheets
                sheets[match[2]] = match[1]
                if match[2].startswith("export"):
                    assert "noreferrer" in link.get("rel", "").split()
        assert len(local)==len(set(local)), "duplicate local delivery"
        title = eligible[path]["items"][0]["title"]
        if title in PACKS:
            pack, sheet, digest=PACKS[title]
            archive, = (f for f in local if f.suffix==".zip")
            pdf, = (f for f in local if f.suffix==".pdf")
            assert archive.name==pack
            assert pdf.read_bytes().startswith(b"%PDF-")
            with zipfile.ZipFile(archive) as z:
                assert z.testzip() is None and sorted(z.namelist())==sorted((pdf.name,sheet)), "wrong, extra, duplicated or missing pack member"
                assert z.read(pdf.name)==pdf.read_bytes() and hashlib.sha256(z.read(sheet)).hexdigest()==digest
                with zipfile.ZipFile(io.BytesIO(z.read(sheet))) as book:
                    assert "xl/workbook.xml" in book.namelist() and not book.testzip()
            if not sheets:
                standalone,=(f for f in local if f.suffix==".xlsx")
                assert standalone.name==sheet and hashlib.sha256(standalone.read_bytes()).hexdigest()==digest
            assert len(local)==(2 if sheets else 3)
            checks["offline_pack"] += 1
        else:
            assert len(local)==1 and local[0].suffix==".pdf" and not sheets
            checks["direct_single_file"] += 1
        assert any(a.get("href") in {"/contact.html", "/contact.html#order-help"} for a in links), "Missing contact route"
        if sheets:
            assert any(a.get("href") == "/contact.html#order-help" for a in links)
            assert set(sheets) == {"copy", "export?format=xlsx"}
            assert sheets["copy"] == sheets["export?format=xlsx"], "Offline export points to a different workbook"
            checks["optional_online_sheet"] += 1
    assert len(eligible) == 74
    assert checks == {"direct_single_file":71, "offline_pack":3, "optional_online_sheet":2}
    public=(ROOT/"download-shop.html").read_text()
    assert BUY.findall(public) and set(BUY.findall(public))=={r["url"] for r in eligible.values()}
    assert not re.search(r"/dl/|docs\.google|drive\.google|\b(?:plink|price|acct|prod)_|cs_live",public)
    print("74 exact public checkouts and 74 mapped returns; 71 single PDFs, 3 ZIPs verified by content, 2 optional online Sheets. No payment initiated.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("snapshot", type=Path)
    verify(parser.parse_args().snapshot)
