# -*- coding: utf-8 -*-
"""
Template processing module.
Handles HTML template rendering and context generation for PDF generation.
"""

import os
import json
import tempfile
import logging

from bs4 import BeautifulSoup
from jinja2 import Environment, FileSystemLoader

from .i18n import get_i18n_text
from .converters import convert_markdown_content, convert_examples_to_table

logger = logging.getLogger(__name__)

# Base directory and template paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DIR = os.path.join(BASE_DIR, "template")
FILTER_DIR = os.path.join(BASE_DIR, "filter")
TEMP_DIR = os.environ.get("TMPDIR", "/tmp")

HTML_TEMPLATE_PATH = os.path.join(TEMPLATE_DIR, "template.html")
COVER_TEMPLATE_PATH = os.path.join(TEMPLATE_DIR, "cover.tex")
PROBLEMS_TEMPLATE_PATH = os.path.join(TEMPLATE_DIR, "problems.tex")
PANDOC_TEMPLATE_PATH = os.path.join(TEMPLATE_DIR, "template.tex")
PANDOC_FILTER_PATH = os.path.join(FILTER_DIR, "filter.lua")
LOGO_PATH = os.path.join(BASE_DIR, "img", "nyoj.png")


def generate_problem_html(problem_params: dict) -> str:
    """
    Generate HTML content for a single problem using template.

    Args:
        problem_params: Dictionary containing problem data and parameters

    Returns:
        Rendered HTML string for the problem
    """
    context = {"title": problem_params["title"]}
    use_chinese = problem_params.get("use_chinese", True)
    problem_fields = [
        "timeLimit",
        "memoryLimit",
        "description",
        "input",
        "output",
        "hint",
        "examples",
        "selections",
    ]

    for field in problem_fields:
        param_value = problem_params.get(field)
        if param_value:
            context[f"{field}_title"] = get_i18n_text(
                "problem_fields", field, use_chinese
            )
            if field in ["examples", "selections"]:
                param_value = (
                    json.loads(param_value)
                    if isinstance(param_value, str)
                    else param_value
                )
                param_value = convert_examples_to_table(
                    param_value, use_chinese, field == "examples"
                )
            elif field not in ["timeLimit", "memoryLimit"]:
                param_value = convert_markdown_content(param_value)
            context[field] = param_value

    # Add unit texts
    context["timeLimit_unit"] = "毫秒" if use_chinese else "millisecond"
    context["memoryLimit_unit"] = "兆字节" if use_chinese else "megabytes"

    template = Environment(loader=FileSystemLoader(TEMPLATE_DIR)).get_template(
        os.path.basename(HTML_TEMPLATE_PATH)
    )
    return template.render(**context)


def preprocess_html_file(html_file_path: str) -> str:
    """
    Preprocess HTML file for PDF conversion.
    Handles image conversion and content processing.

    Args:
        html_file_path: Path to the HTML file

    Returns:
        Path to the processed temporary HTML file
    """
    from .converters import process_soup_content

    try:
        with open(html_file_path, "r", encoding="utf-8") as file:
            soup = BeautifulSoup(file.read(), features="html.parser")
        process_soup_content(soup)
        temp_fd, temp_path = tempfile.mkstemp(suffix=".html", dir=TEMP_DIR)
        try:
            with os.fdopen(temp_fd, "w", encoding="utf-8") as temp_file:
                temp_file.write(str(soup))
            return temp_path
        except Exception:
            os.close(temp_fd)
            return html_file_path
    except Exception as e:
        logger.error(f"Failed to preprocess HTML file: {str(e)}")
        return html_file_path


def generate_cover_html_context(
    contest_title: str,
    contest_date: str,
    host_org: str = None,
    organizing_org: str = None,
    use_chinese: bool = False,
) -> dict:
    """
    Generate context dictionary for cover.html template.

    Args:
        contest_title: Title of the contest
        contest_date: Date of the contest
        host_org: Host organization name
        organizing_org: Organizing organization name
        use_chinese: Whether to use Chinese text

    Returns:
        Dictionary with all context variables for the template
    """
    warning_text = get_i18n_text("cover", "warning_text", use_chinese)
    warning_text_chinese = get_i18n_text("cover", "warning_text", True)
    warning_text_english = get_i18n_text("cover", "warning_text", False)

    return {
        "contest_title": contest_title,
        "contest_data": contest_date,
        "contest_type": get_i18n_text("cover", "contest_type", use_chinese),
        "warning_text": warning_text,
        "warning_text_chinese": warning_text_chinese,
        "warning_text_english": warning_text_english,
        "host_org_title": get_i18n_text("cover", "host_org_title", use_chinese),
        "host_organization": host_org or "",
        "organizing_org_title": get_i18n_text(
            "cover", "organizing_org_title", use_chinese
        ),
        "organizing_organization": organizing_org or "",
        "use_chinese": use_chinese,
    }


def generate_problems_html_context(
    contest_title: str,
    contest_problems: list,
    use_chinese: bool = False,
    total_pages: int = None,
    show_page_count: bool = False,
) -> dict:
    """
    Generate context dictionary for problems.html template.

    Args:
        contest_title: Title of the contest
        contest_problems: List of problem dictionaries
        use_chinese: Whether to use Chinese text
        total_pages: Total number of pages (optional)
        show_page_count: Whether to show page count in footer

    Returns:
        Dictionary with all context variables for the template
    """
    problem_count = len(contest_problems) if isinstance(contest_problems, list) else 0

    # Footer line 1 with page count if needed
    if show_page_count and total_pages is not None:
        if use_chinese:
            footer_line1_page = f"本试题册共 {problem_count} 题，{total_pages} 页。"
        else:
            footer_line1_page = (
                f"This problem set contains {problem_count} problems and "
                f"{total_pages} pages."
            )
    else:
        footer_line1_page = None

    footer_line1 = get_i18n_text(
        "problems", "footer_line1_template", use_chinese
    ).format(count=problem_count)

    return {
        "contest_title": contest_title,
        "use_chinese": use_chinese,
        "contest_problems": contest_problems,
        "problems_title": get_i18n_text("problems", "title", use_chinese),
        "table_header_id": get_i18n_text("problems", "table_header_id", use_chinese),
        "table_header_title": get_i18n_text(
            "problems", "table_header_title", use_chinese
        ),
        "table_header_time": get_i18n_text(
            "problems", "table_header_time", use_chinese
        ),
        "table_header_memory": get_i18n_text(
            "problems", "table_header_memory", use_chinese
        ),
        "footer_line1": footer_line1,
        "footer_line1_page": footer_line1_page,
        "footer_line2": get_i18n_text("problems", "footer_line2", use_chinese),
        "show_page_count": show_page_count,
        "total_problems": problem_count,
        "total_pages": total_pages,
    }
