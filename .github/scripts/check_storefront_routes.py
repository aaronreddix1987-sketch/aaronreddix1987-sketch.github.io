"""Check exact links even when the overall storefront link count is high."""

import json
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

BASE = "https://aaronreddix1987-sketch.github.io/"
STRIPE = "https://buy.stripe.com/"
ORDER_FORM = ("https://docs.google.com/forms/d/e/"
              "1FAIpQLSe5EXmXIk7sONLZcnOLSlwPWcLmsJutjFEXeI0FXkxiGxu1cA/viewform")


class Links(HTMLParser):
    VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())

    def __init__(self, page, html):
        super().__init__()
        self.page = page
        self.open = []
        self.links = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href"):
            u = urlsplit(urljoin(urljoin(BASE, self.page), attrs["href"]))
            target = u._replace(query="").geturl()
            self.links.append((target, {section for _, section in self.open if section}))
        if tag not in self.VOID:
            self.open.append((tag, attrs.get("id")))

    def handle_endtag(self, tag):
        for i in range(len(self.open) - 1, -1, -1):
            if self.open[i][0] == tag:
                del self.open[i:]
                break

    def has(self, target, section=None):
        return any(u == target and (not section or section in parents)
                   for u, parents in self.links)


def main(directory):
    pages = {
        page: Links(page, (directory / page).read_text(encoding="utf-8"))
        for page in ("app.html", "contact.html", "ebooks.html", "front-office.html",
                     "kits.html", "thank-you.html", "website-intake.html")
    }
    tracker_download = "dl/4305cc5a51c3/index.html"
    pages[tracker_download] = Links(tracker_download, (directory / tracker_download).read_text(encoding="utf-8"))
    problems = []
    try:
        manifest = json.loads((directory / "manifest.webmanifest").read_text(encoding="utf-8"))
        if manifest.get("start_url") != "/app.html?source=pwa":
            problems.append("App manifest does not launch the expected storefront.")
    except (ValueError, AttributeError):
        problems.append("App manifest is not available as valid JSON.")

    for path in ("ebooks.html#lead-leak-calculator", "front-office.html", "kits.html"):
        if not pages["app.html"].has(BASE + path):
            problems.append(f"App home is missing a link to {path}.")

    offers = (
        ("ebooks.html", "lead-leak-calculator", "8x2bJ17JPeGZbyTdAYgEg2Q"),
        ("ebooks.html", "ai-front-desk-guide", "8x2bJ13tz42lcCXfJ6gEg1J"),
        ("front-office.html", "offer", "9B63cv7JPbuN6ez7cAgEg0a"),
        ("kits.html", "agency-complaint-playbook", "7sYbJ16FLaqJeL5dAYgEg2X"),
        ("kits.html", "credit-dispute-letter-kit", "aFa9AT0hn1UdbyT1SggEg2Y"),
        ("kits.html", "mortgage-auto-loan-problem-kit", "aFaaEX0hn1UdfP968wgEg2Z"),
        ("kits.html", "business-penalty-relief-kit", "8x24gz3tz42l8mH68wgEg30"),
        ("kits.html", "self-represented-court-starter-la", "3cIaEXe8d0Q97iD9kIgEg31"),
        ("kits.html", "credit-justice-self-help-library", "aFafZh9RXdCVgTd8gEgEg32"),
    )
    for page, section, payment_link in offers:
        if not pages[page].has(STRIPE + payment_link, section):
            problems.append(f"{page}#{section} does not link to its expected Stripe checkout.")

    if not pages["contact.html"].has(ORDER_FORM, "order-help"):
        problems.append("Order help does not open the dedicated TTI form.")
    for page in ("ebooks.html", "kits.html", "thank-you.html", "website-intake.html"):
        if not pages[page].has(BASE + "contact.html#order-help"):
            problems.append(f"{page} does not link to order help.")
    if not pages[tracker_download].has(BASE + "contact.html#order-help", "main"):
        problems.append("The $9 tracker download does not link to online order help.")

    if problems:
        print("\n".join(problems))
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))
