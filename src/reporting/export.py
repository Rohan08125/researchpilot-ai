"""Export the same cited report as UTF-8 Markdown or printable PDF."""
import re
from io import BytesIO
from xml.sax.saxutils import escape, quoteattr

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

LINK = re.compile(r"(?<!\\)\[((?:\\.|[^\]\\])+)\]\((https?://[^\s)]+)\)")
MARKDOWN_ESCAPE = re.compile(r"\\([\\`*_{}\[\]<>#|~!])")


def printable(text: str) -> str:
    return escape(MARKDOWN_ESCAPE.sub(r"\1", text))


def pdf_bytes(markdown: str) -> bytes:
    stream = BytesIO()
    styles = getSampleStyleSheet()
    body = []
    for line in markdown.splitlines():
        if not line:
            body.append(Spacer(1, 5))
            continue
        if line.strip() == "| --- |":
            continue
        if line.startswith("| ") and line.endswith(" |"):
            line = line[2:-2]
        style = "BodyText"
        if line.startswith("# "):
            style, line = "Title", line[2:]
        elif line.startswith("## "):
            style, line = "Heading2", line[3:]
        pieces = []
        position = 0
        for match in LINK.finditer(line):
            pieces.append(printable(line[position:match.start()]))
            pieces.append(f"<a href={quoteattr(match[2])} color='#185780'>{printable(match[1])}</a>")
            position = match.end()
        pieces.append(printable(line[position:]))
        body.append(Paragraph("".join(pieces).replace("**", ""), styles[style]))
    SimpleDocTemplate(stream, title="ResearchPilot AI report").build(body)
    return stream.getvalue()
