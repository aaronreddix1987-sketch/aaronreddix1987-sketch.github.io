"""Check the free kit and its opt-in routes, without contacting a buyer or form."""
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
import sys
from urllib.parse import urlsplit, parse_qs
from zipfile import BadZipFile, ZipFile


KIT = "/field-kit/"
BUNDLE = "tti-local-service-field-kit.zip"
REVIEW = "https://docs.google.com/forms/d/e/1FAIpQLSfFcQeT9CO8z6lH7MKFq6SOrwuEC948DP7dHGDuYSdMc6XMVQ/viewform"


class KitPage(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids, self.links, self.downloads = [], [], []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "article":
            self.ids.append(attrs.get("id"))
        if tag == "a" and "href" in attrs:
            self.links.append(attrs["href"])
            if "download" in attrs:
                self.downloads.append(attrs["href"])


def check(snapshot, root):
    page = KitPage((snapshot / "field-kit.html").read_text(encoding="utf-8"))
    expected = {p.name: p.read_bytes() for p in (root / "field-kit").glob("[0-9][0-9]-*") if p.is_file()}
    if len(expected) != 10 or page.ids != [f"tool-{i:02}" for i in range(1, 11)]:
        raise ValueError("Field Kit is missing one or more numbered products.")
    if sorted(page.downloads) != sorted(KIT + name for name in [*expected, BUNDLE]):
        raise ValueError("Field Kit download buttons do not match its ten products and bundle.")
    if REVIEW not in page.links or not any(
        urlsplit(link).scheme == "mailto" and urlsplit(link).path == "aaronreddix1987@gmail.com"
        and parse_qs(urlsplit(link).query).get("subject") == ["TTI Field Kit: business inquiry"]
        for link in page.links
    ):
        raise ValueError("Field Kit is missing its optional sales email or review form.")
    for entry in ("index.html", "start-here.html", "app.html", "news.html"):
        if "/field-kit.html" not in KitPage((snapshot / entry).read_text(encoding="utf-8")).links:
            raise ValueError(f"The Field Kit is no longer linked from {entry}.")
    with ZipFile(BytesIO((snapshot / "field-kit" / BUNDLE).read_bytes())) as archive:
        if sorted(archive.namelist()) != sorted(expected) or any(
            archive.getinfo(name).file_size != len(data) or archive.read(name) != data
            for name, data in expected.items()
        ):
            raise ValueError("Field Kit archive content does not match the ten original files.")


if __name__ == "__main__":
    try:
        check(Path(sys.argv[1]), Path(__file__).resolve().parents[2])
    except (BadZipFile, OSError, ValueError) as error:
        print(f"Field Kit check: {error}")
        sys.exit(1)
