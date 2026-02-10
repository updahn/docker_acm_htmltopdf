# -*- coding: utf-8 -*-
"""
Conversion module for text format transformations.
Handles markdown to HTML conversion and pandoc-based conversions.
"""

import re
import subprocess
import logging

from bs4 import BeautifulSoup, NavigableString, Tag

from .i18n import get_i18n_text
from .image import convert_image_to_base64

logger = logging.getLogger(__name__)


def convert_with_pandoc(
    input_text: str, from_format: str = "markdown", to_format: str = "html"
) -> str:
    """
    Convert text from one format to another using pandoc.

    Args:
        input_text: The input text to convert
        from_format: Source format (default: markdown)
        to_format: Target format (default: html)

    Returns:
        Converted text as string, or error message if conversion fails
    """
    try:
        result = subprocess.run(
            ["pandoc", "--from", from_format, "--to", to_format, "--mathml"],
            input=input_text.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if result.returncode == 0:
            output = result.stdout.decode("utf-8")
            return re.sub(r"^<p>(.*?)</p>$", r"\1", output, flags=re.DOTALL)
        return f"Pandoc error: {result.stderr.decode('utf-8')}"
    except Exception as e:
        return f"Pandoc error: {str(e)}"


def convert_markdown_content(markdown: str) -> str:
    """
    Convert markdown content to HTML with special processing.
    Handles code blocks, mathematical expressions, and content formatting.

    Args:
        markdown: The markdown text to convert

    Returns:
        Processed HTML content as string
    """
    code_blocks = re.findall(r"```(.*?)```", markdown, re.DOTALL)
    placeholders = [f"CODE_CODE_{i}" for i in range(len(code_blocks))]
    for i, block in enumerate(code_blocks):
        markdown = markdown.replace(f"```{block}```", placeholders[i])

    markdown = re.sub(r"\${2,}([^$]+?)\${2,}", r"$\1$", markdown)
    markdown = re.sub(
        r"<s\s*>", '<span style="text-decoration: line-through">', markdown
    )
    markdown = re.sub(r"</s>", "</span>", markdown)

    soup = BeautifulSoup(markdown, features="html.parser")

    def process_text_nodes(node):
        """Process text nodes and convert them to HTML."""
        to_replace = []

        def traverse(node):
            if isinstance(node, NavigableString) and not node.find_parent(
                "span", class_="katex"
            ):
                converted_html = convert_with_pandoc(
                    node.string.replace("\n", "<br>"), "markdown", "html"
                )
                to_replace.append(
                    (node, BeautifulSoup(converted_html, features="html.parser"))
                )
            elif isinstance(node, Tag) and not (
                node.get("class") and "katex" in node["class"]
            ):
                for child in node.children:
                    traverse(child)

        traverse(node)
        for old_node, new_node in to_replace:
            old_node.replace_with(new_node)

    process_text_nodes(soup)

    # Remove unwanted KaTeX and figure tags
    for tag in soup.find_all(
        ["span", "annotation"],
        class_=lambda x: x and ("katex-html" in x or x == "annotation"),
    ):
        tag.decompose()
    for tag in soup.find_all(["figcaption", "figure"]):
        tag.decompose() if tag.name == "figcaption" else tag.unwrap()

    # Process soup content for images and alignment
    process_soup_content(soup)

    html_content = str(soup)
    for i, block in enumerate(code_blocks):
        html_content = html_content.replace(
            placeholders[i], convert_with_pandoc(f"```{block}```", "markdown", "html")
        )
    return html_content


def process_soup_content(soup: BeautifulSoup) -> None:
    """
    Process BeautifulSoup content for HTML rendering.
    Handles image conversion, alignment, and content formatting.

    Args:
        soup: BeautifulSoup object to process (modified in-place)
    """
    images_to_remove = []
    for img in soup.find_all("img"):
        src = img.get("src")
        if src and (src.startswith("http") or not src.startswith("data:")):
            base64_data_uri = convert_image_to_base64(src)
            if base64_data_uri:
                img["src"] = base64_data_uri
                img["data-converted"] = "true"
                if not img.parent or img.parent.name != "p":
                    img.wrap(soup.new_tag("p"))
                img.attrs.pop("alt", None)
            else:
                images_to_remove.append(img)
    for img in images_to_remove:
        img.decompose()

    alignment_map = {
        "hljs-center": "center",
        "hljs-right": "right",
        "hljs-left": "left",
        "header": "left",
        "title": "left",
        "keyboard": "center",
        "center": "center",
        "right": "right",
        "left": "left",
    }
    table_elements = {"td", "th", "table", "tr", "thead", "tbody"}
    elements_to_process = []

    for class_name, align_type in alignment_map.items():
        for element in soup.find_all(class_=class_name):
            if element.name not in table_elements:
                elements_to_process.append((element, align_type))
            else:
                element["align"] = align_type

    for element in soup.find_all(style=True):
        match = re.search(
            r"text-align\s*:\s*(center|left|right)", element.get("style", "")
        )
        if match:
            align_value = match.group(1)
            if element.name not in table_elements:
                elements_to_process.append((element, align_value))
            else:
                element["align"] = align_value

    for h2 in soup.find_all("h2"):
        if not h2.get("style") or "text-align" not in h2.get("style", ""):
            parent = h2.parent
            parent_align = None
            if parent and parent.get("style"):
                match = re.search(
                    r"text-align\s*:\s*(center|left|right)", parent.get("style", "")
                )
                if match:
                    parent_align = match.group(1)
            if not parent_align:
                style = h2.get("style", "")
                if "text-align" not in style:
                    if style and not style.endswith(";"):
                        style += ";"
                    h2["style"] = (style + " text-align: left").strip()

    for class_name in ["content", "input", "output", "hint"]:
        for div in soup.find_all("div", class_=class_name):
            if not div.get("style") or "text-align" not in div.get("style", ""):
                style = div.get("style", "")
                if "text-align" not in style:
                    if style and not style.endswith(";"):
                        style += ";"
                    div["style"] = (style + " text-align: left").strip()

    for element, align_type in reversed(elements_to_process):
        if align_type == "center":
            element.wrap(soup.new_tag("center"))
        else:
            element["data-align"] = align_type


def convert_examples_to_table(
    data: list, use_chinese: bool, is_table: bool = True
) -> str:
    """
    Convert examples data to HTML table format.

    Args:
        data: List of example entries with input/output
        use_chinese: Whether to use Chinese labels
        is_table: Whether to format as table (True) or selections (False)

    Returns:
        HTML table string representation of examples
    """
    if not data:
        return None

    html_parts = [
        '<table class="table table-bordered table-text-center table-vertical-middle">'
    ]
    if is_table:
        html_parts.append(
            f'<thead><tr><th>{get_i18n_text("examples", "input", use_chinese)}</th>'
            f'<th>{get_i18n_text("examples", "output", use_chinese)}</th></tr></thead>'
        )
    html_parts.append("<tbody>")

    for index, entry in enumerate(data):
        if is_table:
            html_parts.append(
                f'<tr><td><pre>{entry.get("input", "")}</pre></td>'
                f'<td><pre>{entry.get("output", "")}</pre></td></tr>'
            )
        else:
            html_parts.append(
                f'<tr><td>{chr(ord("A") + index)}&nbsp;&nbsp;:&nbsp;&nbsp;{entry.get("output", "")}</td></tr>'
            )
    html_parts.append("</tbody></table>")
    return "".join(html_parts)
