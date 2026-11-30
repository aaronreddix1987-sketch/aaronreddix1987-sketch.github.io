"""Verify the checked-out TTI funnel release on its existing GitHub Pages site."""

import argparse
import json
import subprocess
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import URLError
from urllib.parse import parse_qsl, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from check_storefront_routes import BASE, Links, STRIPE

ROOT = Path(__file__).resolve().parents[2]
REPO = "aaronreddix1987-sketch/aaronreddix1987-sketch.github.io"
RUNS = f"https://api.github.com/repos/{REPO}/actions/runs"
PAGES_WORKFLOW = "dynamic/pages/pages-build-deployment"
TRACKER = "lead-leak-calculator"
CHECKOUT = STRIPE + "8x2bJ17JPeGZbyTdAYgEg2Q"
REVIEW = "review-options"
FORM = ("https://docs.google.com/forms/d/e/"
        "1FAIpQLSfFcQeT9CO8z6lH7MKFq6SOrwuEC948DP7dHGDuYSdMc6XMVQ/viewform")
EMAIL = "mailto:aaronreddix1987@gmail.com"
DENTAL = "dental-operations.html"
DENTAL_WARNING = "Practice staff only. Do not send patient names, records, symptoms, or private information."
PARTNER = "partner-implementation.html"
FILES = (
    "start-here.html", "callback-demo.html", "missed-call-calculator.html", "ebooks.html",
    "app.html", "creative-desk.html", "platform.html", DENTAL, PARTNER, "manifest.webmanifest", "sw.js", "assets/site.css", "assets/site.js",
    "assets/tracker-campaign.js",
)


class DentalPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchors = []
        self.disallowed = []
        self.warning_seen = False
        self.warning_before_cta = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if (tag in {"form", "input", "textarea", "select", "iframe", "script", "img", "object", "embed"}
                or attrs.keys() & {"src", "srcset"}
                or any(key.startswith("on") for key in attrs)):
            self.disallowed.append(tag)
        if tag == "a":
            self.anchors.append(attrs.get("href"))
            if attrs.get("href", "").startswith("mailto:"):
                self.warning_before_cta = self.warning_seen and attrs.get("aria-describedby") == "review-warning"

    def handle_data(self, data):
        if data.strip() == DENTAL_WARNING:
            self.warning_seen = True


class PartnerReview(Links):
    def __init__(self, html):
        self.review_hrefs = []
        self.invalid = False
        super().__init__(PARTNER, html)

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if (tag in {"form", "input", "select", "textarea", "button", "iframe", "img", "script", "object", "embed"}
                or attributes.keys() & {"src", "srcset"}
                or any(key.startswith(("on", "data-tti")) for key in attributes)):
            self.invalid = True
        if tag == "a" and any(section == "partner-review" for _, section in self.open):
            self.review_hrefs.append((attributes.get("href", ""), attributes.get("aria-describedby")))
        super().handle_starttag(tag, attrs)


class NoRedirect(HTTPRedirectHandler):
    """Do not follow an unexpected redirect away from verification targets."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def get(url, timeout):
    request = Request(url, headers={"User-Agent": "TTI-Pages-release-proof",
                                    "Cache-Control": "no-cache"})
    with build_opener(NoRedirect()).open(request, timeout=timeout) as response:
        data = response.read(2_000_001)
        if len(data) > 2_000_000:
            raise ValueError("verification response exceeded 2 MB")
        return data


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def verify_routes(files):
    """Match the intended CTA in its lane, not any link anywhere on the page."""
    def require(condition, description):
        if not condition:
            raise ValueError(description)

    pages = {name: Links(name, files[name].decode()) for name in FILES if name.endswith(".html")}
    for name, page in pages.items():
        require(not page.has_nonpublic_stripe_route, f"{name}: unsafe Stripe URL")

    for target in ("callback-demo.html", "missed-call-calculator.html", f"ebooks.html#{TRACKER}"):
        require(pages["start-here.html"].has(BASE + target), f"Start Here lost {target}")
    for target in ("start-here.html", f"start-here.html#{REVIEW}", f"ebooks.html#{TRACKER}", "creative-desk.html", DENTAL, PARTNER):
        require(pages["app.html"].has(BASE + target), f"App navigation lost {target}")
    require(pages["callback-demo.html"].has(BASE + "app.html#callback-demo"),
            "The example lost its app return")
    for target in ("app.html", f"start-here.html#{REVIEW}", f"ebooks.html#{TRACKER}"):
        require(pages["creative-desk.html"].has(BASE + target), f"Creative Desk lost {target}")
    platform = pages["platform.html"]
    for section, target in (("agency-creative", "creative-desk.html"), ("local-services", "start-here.html"),
                            ("dental-operations", DENTAL), ("partner-implementation", PARTNER)):
        require(platform.has(BASE + target, section), f"Platform {section} lost {target}")
    for anchor in ("ai-team-pack", "local-services", "dental-operations"):
        require(platform.has(BASE + f"platform.html#{anchor}"), f"Platform lost its {anchor} jump link")

    service = {url for url, ids in pages["start-here.html"].links if REVIEW in ids}
    require(service == {EMAIL, FORM}, "Service-review lane must contain only the approved email and form")
    digital = {url for url, ids in pages["ebooks.html"].links if TRACKER in ids}
    require(digital == {CHECKOUT}, "Digital tracker lane must contain only the approved Stripe link")

    dental = DentalPage()
    dental.feed(files[DENTAL].decode())
    require(not dental.disallowed and dental.warning_before_cta,
            "Dental lane must show the privacy warning before its CTA and not collect data")
    require(len(dental.anchors) == 3 and dental.anchors[:2] == ["#main", "/platform.html#dental-operations"],
            "Dental lane has unexpected links or multiple CTAs")
    mail = urlsplit(dental.anchors[2] or "")
    require(mail._replace(query="").geturl() == EMAIL and parse_qsl(mail.query) == [
        ("subject", "TTI Dental Operations Review"),
        ("body", "Practice website:\r\nLocations:\r\nYour business role:\r\nWhich office workflow needs a review?"),
    ], "Dental email must use the approved recipient and exact business-only draft")

    partner = PartnerReview(files[PARTNER].decode())
    require(not partner.invalid and len(partner.review_hrefs) == 1
            and [url for url, _ in partner.links] == [BASE + PARTNER + "#main",
                                                     BASE + "platform.html#partner-implementation", EMAIL],
            "Partner review must be email-only, with no embedded collection or tracking")
    href, warning = partner.review_hrefs[0]
    mail = urlsplit(href)
    require(warning == "partner-review-warning" and mail._replace(query="").geturl() == EMAIL
            and parse_qsl(mail.query) == [
                ("subject", "TTI Partner-Assisted Implementation Review"),
                ("body", "Business website:\r\nNumber of locations:\r\nYour business role:\r\n"
                         "Which office workflow needs implementation help?"),
            ], "Partner review email must use the approved TTI recipient and business-only draft")

    manifest = json.loads(files["manifest.webmanifest"])
    require(manifest.get("start_url") == "/app.html?source=pwa", "App manifest lost its launch route")
    for path in ("app.html", "start-here.html", "callback-demo.html", "missed-call-calculator.html", "creative-desk.html", DENTAL):
        require(f'"/{path}"'.encode() in files["sw.js"], f"Service worker shell lost {path}")


def wait_for_public_release(sha, files):
    deadline = time.monotonic() + 180
    last = "No Pages run found for this commit on main"

    def fetch(url):
        timeout = min(10, deadline - time.monotonic())
        if timeout <= 0:
            raise TimeoutError("public release verification timed out")
        return get(url, timeout)

    while time.monotonic() < deadline:
        try:
            runs = json.loads(fetch(f"{RUNS}?head_sha={sha}&per_page=20"))["workflow_runs"]
            pages_run = next((run for run in runs if run["path"] == PAGES_WORKFLOW
                              and run["head_sha"] == sha and run["head_branch"] == "main"), None)
            if pages_run and pages_run["status"] == "completed":
                if pages_run["conclusion"] != "success":
                    raise RuntimeError(f"GitHub Pages deploy {pages_run['id']} did not succeed")
                stale = [path for path in FILES if fetch(f"{BASE}{path}?tti_release={sha}") != files[path]]
                if not stale:
                    return f"https://github.com/{REPO}/actions/runs/{int(pages_run['id'])}"
                last = f"Live files are not yet from the approved commit: {', '.join(stale)}"
            elif pages_run:
                last = f"GitHub Pages deploy {pages_run['id']} is {pages_run['status']}"
        except (URLError, TimeoutError, OSError, ValueError, KeyError) as error:
            last = f"Could not confirm public deployment: {error}"
        remaining = deadline - time.monotonic()
        if remaining > 0:
            time.sleep(min(6, remaining))
    raise RuntimeError(last)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-only", action="store_true",
                        help="validate the committed files without using the network")
    args = parser.parse_args()
    sha = git("rev-parse", "--verify", "HEAD^{commit}").decode().strip()
    files = {path: git("show", f"{sha}:{path}") for path in FILES}
    verify_routes(files)
    if args.local_only:
        print(f"Local funnel routes passed for {sha}; no public deployment checked.")
        return

    run = wait_for_public_release(sha, files)
    print(json.dumps({
        "verified_commit": sha,
        "github_pages_run": run,
        "start_here": BASE + "start-here.html",
        "app": BASE + "app.html?source=pwa",
        "creative_desk": BASE + "creative-desk.html",
        "dental_operations": BASE + DENTAL,
        "partner_review": BASE + PARTNER,
        "platform_paths": {"agencies": BASE + "platform.html#ai-team-pack",
                           "local_services": BASE + "platform.html#local-services"},
        "digital_product": {"product": BASE + f"ebooks.html#{TRACKER}", "stripe_checkout": CHECKOUT},
        "service_lead": {"review_options": BASE + f"start-here.html#{REVIEW}",
                         "example": BASE + "callback-demo.html",
                         "calculator": BASE + "missed-call-calculator.html"},
        "verification_scope": "Owned public pages and allowed CTA destinations; no email, checkout, or lead submission.",
    }, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"Funnel release was not verified: {error}")
