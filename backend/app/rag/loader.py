import re
from dataclasses import dataclass
from html.parser import HTMLParser

import httpx

from app.rag.sources import DOC_SOURCES


@dataclass
class DocumentationPage:
    title: str
    url: str
    text: str


class DocumentationParser(HTMLParser):
    SKIP_TAGS = {
        "nav",
        "header",
        "footer",
        "script",
        "style",
        "noscript",
        "svg",
        "form",
        "aside",
    }

    VOID_TAGS = {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }

    BLOCK_TAGS = {
        "h1",
        "h2",
        "h3",
        "h4",
        "p",
        "div",
        "section",
        "article",
        "pre",
        "ul",
        "ol",
        "li",
        "table",
        "tr",
    }

    def __init__(self):
        super().__init__()
        self.parts = []
        self.title_parts = []
        self.skip_depth = 0
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        if self.skip_depth:
            if tag not in self.VOID_TAGS:
                self.skip_depth += 1
            return

        if tag in self.SKIP_TAGS:
            if tag not in self.VOID_TAGS:
                self.skip_depth = 1
            return

        if tag == "title":
            self.in_title = True

        if tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self.skip_depth:
            if tag not in self.VOID_TAGS:
                self.skip_depth -= 1
            return

        if tag == "title":
            self.in_title = False

        if tag in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if self.skip_depth:
            return

        if self.in_title:
            self.title_parts.append(data)
        else:
            self.parts.append(data)


def parse_documentation_page(html, url):
    parser = DocumentationParser()
    parser.feed(html)

    title = " ".join(" ".join(parser.title_parts).split())
    raw_text = "".join(parser.parts)

    lines = []

    for line in raw_text.splitlines():
        line = re.sub(r"[ \t]+", " ", line).strip()

        if line:
            lines.append(line)

    text = "\n\n".join(lines)

    return DocumentationPage(
        title=title or url,
        url=url,
        text=text
    )


def fetch_documentation_pages(urls=None):
    urls = urls or DOC_SOURCES

    pages = []
    failures = []

    headers = {
        "User-Agent": "PyTraceAI-Documentation-Indexer/1.0"
    }

    with httpx.Client(
        timeout=30,
        follow_redirects=True,
        headers=headers
    ) as client:

        for url in urls:
            try:
                response = client.get(url)
                response.raise_for_status()

                page = parse_documentation_page(
                    response.text,
                    str(response.url)
                )

                if not page.text:
                    raise ValueError("No readable documentation text found")

                pages.append(page)

            except Exception as exc:
                failures.append({
                    "url": url,
                    "error": str(exc)
                })

    return pages, failures