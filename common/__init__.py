# -*- coding: utf-8 -*-
"""
Common modules for HTML to PDF conversion service.
Provides utility functions, i18n support, and core processing modules.
"""

from .i18n import get_i18n_text
from .utils import escape_latex, create_api_response, parse_json_data
from .converters import convert_markdown_content, convert_examples_to_table
from .image import convert_image_to_base64
from .templates import (
    generate_problem_html,
    preprocess_html_file,
    generate_cover_html_context,
    generate_problems_html_context,
)
from .pdf import (
    generate_contest_cover_pdf,
    build_pandoc_pdf_command,
    compile_latex_to_pdf,
    merge_pdf_pages,
    parse_contest_date,
)
