"""Check exact links even when the overall storefront link count is high."""

import hashlib
import json
import re
import sys
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, urljoin, urlsplit

BASE = "https://aaronreddix1987-sketch.github.io/"
STRIPE = "https://buy.stripe.com/"
PARTNER = "partner-implementation.html"
PARTNER_EMAIL = "mailto:aaronreddix1987@gmail.com"
ORDER_FORM = ("https://docs.google.com/forms/d/e/"
              "1FAIpQLSe5EXmXIk7sONLZcnOLSlwPWcLmsJutjFEXeI0FXkxiGxu1cA/viewform")
PILOT_REVIEW = BASE + "start-here.html#review-options"
SERVICE_REVIEW = BASE + "contact.html#service-review"
PILOT_FORM = ("https://docs.google.com/forms/d/e/"
              "1FAIpQLSfFcQeT9CO8z6lH7MKFq6SOrwuEC948DP7dHGDuYSdMc6XMVQ/viewform")
HELD_PAYMENTS = {"9B63cv7JPbuN6ez7cAgEg0a", "6oUeVd4xDcyR46rdAYgEg2x", "9B64gz0hn9mF8mHbsQgEg2L"}
# Hash of the approved 74 (accessible checkout label, exact checkout URL, displayed USD price) tuples.
CATALOG_SHA256 = "9207c753421d10c9b43aaff0b070aded984d27974aeda7f183db1a9f6949cb28"
REVIEW_PAGES = (
    "10x-recovery-meeting.html", "10x-recovery.html", "404.html", "academy.html", "auto-shops.html",
    "checklist.html", "cleaners.html", "contact.html", "dl/28c88d5f65aa/index.html",
    "dl/d7417c1cc08d/index.html", "electricians.html", "front-office.html", "hvac.html", "kits.html",
    "landscapers.html", "love-and-rehab.html", "movers.html", "platform.html", "plumbers.html",
    "press.html", "privacy.html", "real-estate-agents.html", "roofers.html", "salons.html",
    "services-website.html", "services.html", "start.html", "terms.html", "thank-you.html",
    "website-intake.html", "whiteboard.html", "workshop.html",
)
PUBLIC_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
                 "client_reference_id", "locale", "prefilled_promo_code"}


def public_stripe_route(u):
    """Public CTAs must open shareable links, not an individual buyer's checkout or portal."""
    if u.hostname not in {"buy.stripe.com", "billing.stripe.com", "invoice.stripe.com",
                          "checkout.stripe.com"}:
        return True
    if u.scheme != "https" or u.netloc.lower() != u.hostname or u.fragment:
        return False
    if u.hostname == "billing.stripe.com":
        return not u.query and bool(re.fullmatch(r"/p/login/[A-Za-z0-9]+/?", u.path))
    if u.hostname == "buy.stripe.com":
        return bool(re.fullmatch(r"/[A-Za-z0-9]+/?", u.path)) and all(
            k in PUBLIC_PARAMS and "@" not in v for k, v in parse_qsl(u.query, keep_blank_values=True))
    return False


class Links(HTMLParser):
    VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())

    def __init__(self, page, html):
        super().__init__()
        self.page = page
        self.open = []
        self.links = []
        self.service_review_hrefs = {}
        self.review_has_collection = False
        self.has_nonpublic_stripe_route = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        sections = {section for _, section in self.open if section}
        if "service-review" in sections and (tag in {"form", "input", "select", "textarea", "button",
                                                     "iframe", "img", "object", "embed", "script"}
                                             or attrs.keys() & {"src", "srcset"}
                                             or any(key.startswith("on") for key in attrs)):
            self.review_has_collection = True
        if tag == "a" and attrs.get("href"):
            u = urlsplit(urljoin(urljoin(BASE, self.page), attrs["href"]))
            if not public_stripe_route(u):
                self.has_nonpublic_stripe_route = True
            target = u._replace(query="").geturl()
            self.links.append((target, sections))
            for section in sections & {"review-options", "service-review"}:
                self.service_review_hrefs.setdefault(section, []).append(attrs["href"])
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


class PartnerReview(Links):
    def __init__(self, html):
        self.review_hrefs = []
        self.invalid = False
        super().__init__(PARTNER, html)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if (tag in {"form", "input", "select", "textarea", "button", "iframe", "img",
                    "script", "object", "embed"}
                or attributes.keys() & {"src", "srcset"}
                or any(key.startswith(("on", "data-tti")) for key in attributes)):
            self.invalid = True
        if tag == "a" and any(section == "partner-review" for _, section in self.open):
            self.review_hrefs.append((attributes.get("href", ""), attributes.get("aria-describedby")))
        super().handle_starttag(tag, attrs)


def partner_problems(app, platform, partner_html):
    """Share the release gate with the scheduled live watcher."""
    problems = []
    if not app.has(BASE + PARTNER):
        problems.append("App home is missing the partner implementation entry.")
    if not platform.has(BASE + PARTNER, "partner-implementation"):
        problems.append("Platform is missing the partner implementation entry.")
    partner = PartnerReview(partner_html)
    if (partner.invalid or len(partner.review_hrefs) != 1
            or [url for url, _ in partner.links] != [BASE + PARTNER + "#main",
                                                    BASE + "platform.html#partner-implementation",
                                                    PARTNER_EMAIL]):
        return problems + ["Partner review must be email-only, with no embedded collection or tracking."]
    href, warning = partner.review_hrefs[0]
    mail = urlsplit(href)
    if (warning != "partner-review-warning" or mail._replace(query="").geturl() != PARTNER_EMAIL
            or parse_qsl(mail.query) != [
                ("subject", "TTI Partner-Assisted Implementation Review"),
                ("body", "Business website:\r\nNumber of locations:\r\nYour business role:\r\n"
                         "Which office workflow needs implementation help?"),
            ]):
        problems.append("Partner review email lost the approved recipient or business-only draft.")
    return problems


def catalog_problems(html):
    rows = re.findall(
        r'<a aria-label="([^"]+)" href="(https://buy\.stripe\.com/[A-Za-z0-9]+)"'
        r' rel="noreferrer"><span>\$(\d+) <small>USD</small>', html)
    normalized = sorted((unescape(label), url, int(price)) for label, url, price in rows)
    digest = hashlib.sha256(json.dumps(normalized, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    card_count = len(re.findall(r'<article class="product"(?:\s|>)', html))
    catalog_routes = [url for url, sections in Links("download-shop.html", html).links
                      if "products" in sections and url.startswith(STRIPE)]
    if (card_count != 74 or len({url for _, url, _ in rows}) != 74 or digest != CATALOG_SHA256
            or sorted(catalog_routes) != sorted(url for _, url, _ in rows)
            or any(price <= 0 or not label.endswith(f": checkout for ${price} USD")
                   for label, _, price in normalized)):
        return ["Download Shop must retain all 74 approved paid product cards with exact checkout URLs and prices."]
    return []


def service_problems(pages, html):
    problems = []
    for page in REVIEW_PAGES:
        if not pages[page].has(PILOT_REVIEW):
            problems.append(f"{page} is missing the approved pilot review link.")
    for page, section, target in (("front-office.html", "offer", PILOT_REVIEW),
                                  ("platform.html", "pilot", PILOT_REVIEW),
                                  ("platform.html", "website", SERVICE_REVIEW),
                                  ("platform.html", "clip-batch", SERVICE_REVIEW),
                                  ("services.html", "front-office", PILOT_REVIEW),
                                  ("services.html", "clips", SERVICE_REVIEW),
                                  ("services-website.html", "main", SERVICE_REVIEW)):
        if not pages[page].has(target, section):
            problems.append(f"{page}#{section} is missing its approved no-payment review link.")
    pilot_hrefs = pages["start-here.html"].service_review_hrefs.get("review-options", [])
    pilot_mail = urlsplit(pilot_hrefs[0] if pilot_hrefs else "")
    if (len(pilot_hrefs) != 2 or pilot_hrefs[1] != PILOT_FORM
            or pilot_mail._replace(query="").geturl() != PARTNER_EMAIL
            or parse_qsl(pilot_mail.query) != [("subject", "TTI missed-call review"),
                                                ("body", "I'd like a free missed-call review for my business. "
                                                 "Please reply to this email.")]
            or "Optional · no payment" not in html["start-here.html"]):
        problems.append("The pilot review must retain its approved no-payment email and form.")
    contact = pages["contact.html"]
    mail = [urlsplit(href) for href in contact.service_review_hrefs.get("service-review", [])]
    if (contact.review_has_collection or len(mail) != 2
            or any(m._replace(query="").geturl() != PARTNER_EMAIL for m in mail)
            or [parse_qsl(m.query) for m in mail] != [[("subject", "TTI one-page website review")],
                                                      [("subject", "TTI video clip review")]]
            or "No payment. No card details, files or media links." not in html["contact.html"]):
        problems.append("Website and clip review must use two approved email drafts without collecting files or payment.")
    return problems


def main(directory):
    tracker_download = "dl/4305cc5a51c3/index.html"
    html = {page: (directory / page).read_text(encoding="utf-8") for page in
            set(REVIEW_PAGES) | {"app.html", "download-shop.html", "ebooks.html", "start-here.html", tracker_download}}
    pages = {page: Links(page, source) for page, source in html.items()}
    problems = partner_problems(pages["app.html"], pages["platform.html"],
                                (directory / PARTNER).read_text(encoding="utf-8"))
    problems += catalog_problems(html["download-shop.html"])
    problems += service_problems(pages, html)
    # Check each downloaded public page before stripping queries for the offer-route tests.
    for path in sorted(directory.rglob("*.html")):
        rel = path.relative_to(directory)
        if any(part.startswith((".", "_")) or part == "node_modules" for part in rel.parts):
            continue
        source = html.get(rel.as_posix())
        if source is None:
            source = path.read_text(encoding="utf-8")
        parsed = pages.get(rel.as_posix()) or Links(rel.as_posix(), source)
        if parsed.has_nonpublic_stripe_route:
            problems.append(f"{rel}: replace the personalized or non-reusable Stripe link. URL withheld.")
        if any(held in source for held in HELD_PAYMENTS):
            problems.append(f"{rel}: a paused service checkout link returned. URL withheld.")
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
    for page in ("download-shop.html", "ebooks.html", "kits.html", "thank-you.html", "website-intake.html"):
        if not pages[page].has(BASE + "contact.html#order-help"):
            problems.append(f"{page} does not link to order help.")
    if ("data-tti-order-return=\"private-email\"" not in (directory / tracker_download).read_text()
            or not pages[tracker_download].has(BASE + "contact.html#order-help", "main")):
        problems.append("The $9 tracker return does not explain private email delivery and order help.")

    if problems:
        print("\n".join(problems))
    else:
        print("74 approved paid checkout cards and 3 review-only services verified; prior route checks passed.")
    return bool(problems)


if __name__ == "__main__":
    if sys.argv[1:] == ["--review-pages"]:
        print("\n".join(REVIEW_PAGES))
    else:
        sys.exit(main(Path(sys.argv[1])))
