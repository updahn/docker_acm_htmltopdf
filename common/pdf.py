# -*- coding: utf-8 -*-
"""
PDF generation module.
Handles PDF generation from HTML/LaTeX sources using pandoc and xelatex.
"""

import os
import json
import subprocess
import tempfile
import logging

import PyPDF2

from .i18n import get_i18n_text
from .utils import escape_latex
from .templates import (
    COVER_TEMPLATE_PATH,
    PROBLEMS_TEMPLATE_PATH,
    PANDOC_TEMPLATE_PATH,
    PANDOC_FILTER_PATH,
    TEMP_DIR,
)

logger = logging.getLogger(__name__)

# Temporary PDF paths
TEMP_PROBLEMS_PDF = os.path.join(TEMP_DIR, "temp_problems_only.pdf")
TEMP_COVER_OUTPUT_PDF = os.path.join(TEMP_DIR, "merged_cover_output.pdf")


def parse_contest_date(contest_data) -> str:
    """
    Parse contest date from contest data.

    Args:
        contest_data: Either a dict or JSON string with start_time

    Returns:
        Date string (first 10 characters of start_time) or empty string
    """
    if not contest_data:
        return ""
    if isinstance(contest_data, dict):
        return contest_data.get("start_time", "")[:10]
    elif isinstance(contest_data, str):
        try:
            return json.loads(contest_data).get("start_time", "")[:10]
        except (json.JSONDecodeError, AttributeError):
            return contest_data
    return ""


def generate_cover_tex(
    contest_title: str,
    contest_date: str,
    host_org: str = None,
    organizing_org: str = None,
    use_chinese: bool = False,
) -> str:
    """
    Generate LaTeX content for cover page.

    Args:
        contest_title: Title of the contest
        contest_date: Date of the contest
        host_org: Host organization name
        organizing_org: Organizing organization name
        use_chinese: Whether to use Chinese text

    Returns:
        LaTeX string for the cover page
    """
    with open(COVER_TEMPLATE_PATH, "r", encoding="utf-8") as f:
        template = f.read()

    logo_path_escaped = ""
    logo_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "img",
        "nyoj.png",
    )
    if os.path.exists(logo_path):
        logo_path_escaped = (
            os.path.abspath(logo_path).replace("\\", "/").replace("_", "\\_")
        )

    replacements = {
        "CONTEST_TITLE": contest_title,
        "CONTEST_DATE": contest_date,
        "CONTEST_TYPE": get_i18n_text("cover", "contest_type", use_chinese),
        "WARNING_TEXT": get_i18n_text("cover", "warning_text", use_chinese),
        "HOST_ORG_TITLE": get_i18n_text("cover", "host_org_title", use_chinese),
        "HOST_ORG": host_org or "",
        "ORGANIZING_ORG_TITLE": get_i18n_text(
            "cover", "organizing_org_title", use_chinese
        ),
        "ORGANIZING_ORG": organizing_org or "",
        "LOGO_PATH": logo_path_escaped,
    }
    for key, value in replacements.items():
        template = template.replace(f"{{{{{key}}}}}", escape_latex(str(value)))
    return template


def generate_problems_tex(
    contest_title: str, contest_problems: list, use_chinese: bool = False
) -> str:
    """
    Generate LaTeX content for problems overview page.

    Args:
        contest_title: Title of the contest
        contest_problems: List of problem dictionaries
        use_chinese: Whether to use Chinese text

    Returns:
        LaTeX string for the problems overview page
    """
    with open(PROBLEMS_TEMPLATE_PATH, "r", encoding="utf-8") as f:
        template = f.read()

    if not isinstance(contest_problems, list):
        contest_problems = []

    problem_rows = ""
    for problem in contest_problems:
        if isinstance(problem, dict):
            problem_rows += (
                f"{escape_latex(str(problem.get('id', '')))} & "
                f"{escape_latex(str(problem.get('title', '')))} & "
                f"{escape_latex(str(problem.get('time_limit', '')))} & "
                f"{escape_latex(str(problem.get('memory_limit', '')))} \\\\ \\hline\n"
            )

    problem_count = len(contest_problems)
    replacements = {
        "CONTEST_TITLE": contest_title,
        "PROBLEMS_TITLE": get_i18n_text("problems", "title", use_chinese),
        "TABLE_HEADER_ID": get_i18n_text("problems", "table_header_id", use_chinese),
        "TABLE_HEADER_TITLE": get_i18n_text(
            "problems", "table_header_title", use_chinese
        ),
        "TABLE_HEADER_TIME": get_i18n_text(
            "problems", "table_header_time", use_chinese
        ),
        "TABLE_HEADER_MEMORY": get_i18n_text(
            "problems", "table_header_memory", use_chinese
        ),
        "PROBLEM_ROWS": problem_rows,
        "PROBLEM_COUNT": str(problem_count),
        "FOOTER_LINE1": get_i18n_text(
            "problems", "footer_line1_template", use_chinese
        ).format(count=problem_count),
        "FOOTER_LINE2": get_i18n_text("problems", "footer_line2", use_chinese),
    }
    for key, value in replacements.items():
        if key == "PROBLEM_ROWS":
            template = template.replace(f"{{{{{key}}}}}", str(value))
        else:
            template = template.replace(f"{{{{{key}}}}}", escape_latex(str(value)))
    return template


def build_pandoc_pdf_command(
    input_paths: list,
    output_path: str,
    contest_title: str = None,
    contest_data: str = None,
    use_chinese: bool = False,
    show_page_numbers: bool = True,
) -> list:
    """
    Build pandoc command for PDF generation.

    Args:
        input_paths: List of input file paths
        output_path: Path for the output PDF file
        contest_title: Title of the contest (optional)
        contest_data: Contest data string (optional)
        use_chinese: Whether to use Chinese text
        show_page_numbers: Whether to show page numbers

    Returns:
        List of command arguments for pandoc
    """
    command = [
        "pandoc",
        *input_paths,
        "-t",
        "pdf",
        "-o",
        output_path,
        "--pdf-engine=xelatex",
        f"--lua-filter={PANDOC_FILTER_PATH}",
        f"--template={PANDOC_TEMPLATE_PATH}",
        "-M",
        f"show_page_numbers={str(show_page_numbers).lower()}",
        "-M",
        f"use_chinese={str(use_chinese).lower()}",
    ]
    if contest_title:
        command.extend(["-M", f"contest_title={contest_title}"])
    if contest_data:
        command.extend(["-M", f"contest_data={contest_data}"])
    return command


def compile_latex_to_pdf(tex_path: str, output_dir: str = None) -> tuple:
    """
    Compile LaTeX file to PDF using xelatex.

    Args:
        tex_path: Path to the LaTeX file
        output_dir: Output directory for the PDF

    Returns:
        Tuple of (success: bool, pdf_path: str or None, error: str or None)
    """
    if output_dir is None:
        output_dir = os.path.dirname(tex_path)

    result = subprocess.run(
        [
            "xelatex",
            "-interaction=nonstopmode",
            f"-output-directory={output_dir}",
            tex_path,
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    pdf_path = tex_path.replace(".tex", ".pdf")
    if os.path.dirname(pdf_path) != output_dir:
        pdf_path = os.path.join(output_dir, os.path.basename(pdf_path))

    if result.returncode == 0 and os.path.exists(pdf_path):
        return True, pdf_path, None
    return False, None, f"stdout: {result.stdout}\nstderr: {result.stderr}"


def merge_pdf_pages(pdf_paths: list, output_path: str) -> bool:
    """
    Merge multiple PDF files into one.

    Args:
        pdf_paths: List of PDF file paths to merge
        output_path: Path for the output merged PDF

    Returns:
        True if merge successful, False otherwise
    """
    try:
        writer = PyPDF2.PdfWriter()
        for pdf_path in pdf_paths:
            if not os.path.exists(pdf_path):
                logger.error(f"PDF file not found: {pdf_path}")
                return False
            with open(pdf_path, "rb") as pdf_file:
                for page in PyPDF2.PdfReader(pdf_file).pages:
                    writer.add_page(page)
        with open(output_path, "wb") as output_file:
            writer.write(output_file)
        return True
    except Exception as e:
        logger.error(f"Failed to merge PDF files: {str(e)}")
        return False


def generate_contest_cover_pdf(
    contest_title: str,
    contest_data: str,
    contest_problems: list,
    output_path: str,
    host_organization: str = None,
    organizing_organization: str = None,
    problems_pdf_path: str = None,
    use_chinese: bool = False,
) -> str:
    """
    Generate contest cover PDF with problems overview page.

    Args:
        contest_title: Title of the contest
        contest_data: Contest data string
        contest_problems: List of problem dictionaries
        output_path: Path for the output PDF
        host_organization: Host organization name
        organizing_organization: Organizing organization name
        problems_pdf_path: Path to existing problems PDF (optional)
        use_chinese: Whether to use Chinese text

    Returns:
        Path to the generated PDF file

    Raises:
        Exception: If PDF generation fails
    """
    if not output_path:
        raise ValueError("Output path cannot be empty")

    temp_files_to_cleanup = []
    try:
        cover_latex = generate_cover_tex(
            contest_title,
            parse_contest_date(contest_data),
            host_organization,
            organizing_organization,
            use_chinese,
        )
        problems_latex = generate_problems_tex(
            contest_title, contest_problems, use_chinese
        )

        cover_fd, cover_path = tempfile.mkstemp(
            suffix=".tex", dir=TEMP_DIR, prefix="cover_"
        )
        problems_fd, problems_path = tempfile.mkstemp(
            suffix=".tex", dir=TEMP_DIR, prefix="problems_"
        )
        temp_files_to_cleanup.extend([cover_path, problems_path])

        with os.fdopen(cover_fd, "w", encoding="utf-8") as f:
            f.write(cover_latex)
        with os.fdopen(problems_fd, "w", encoding="utf-8") as f:
            f.write(problems_latex)

        cover_dir, problems_dir = os.path.dirname(cover_path), os.path.dirname(
            problems_path
        )

        success, cover_pdf, error = compile_latex_to_pdf(cover_path, cover_dir)
        if not success:
            raise Exception(f"Failed to compile cover page: {error}")
        temp_files_to_cleanup.append(cover_pdf)

        success, problems_pdf, error = compile_latex_to_pdf(problems_path, problems_dir)
        if not success:
            raise Exception(f"Failed to compile problems page: {error}")
        temp_files_to_cleanup.append(problems_pdf)

        pdf_paths_to_merge = [cover_pdf, problems_pdf]
        if problems_pdf_path and os.path.exists(problems_pdf_path):
            pdf_paths_to_merge.append(problems_pdf_path)

        if not merge_pdf_pages(pdf_paths_to_merge, output_path):
            raise Exception(f"Failed to merge PDF files to: {output_path}")

        if not os.path.exists(output_path):
            raise Exception(f"PDF file write failed: {output_path}")

        return output_path
    except Exception as e:
        logger.error(f"Failed to generate cover and problems PDF: {str(e)}")
        raise
    finally:
        cleanup_temp_files(temp_files_to_cleanup, [".aux", ".log", ".out"])


def cleanup_temp_files(
    file_paths: list, extensions: list = None, original_paths: list = None
):
    """
    Clean up temporary files.

    Args:
        file_paths: List of file paths to clean up
        extensions: List of file extensions to also remove
        original_paths: List of paths to preserve
    """
    for i, path in enumerate(file_paths):
        if path and os.path.exists(path):
            if original_paths and i < len(original_paths) and path == original_paths[i]:
                continue
            try:
                os.remove(path)
            except Exception:
                pass
        if extensions:
            base = path.replace(".tex", "") if path.endswith(".tex") else path
            for ext in extensions:
                try:
                    aux_file = base + ext
                    if os.path.exists(aux_file):
                        os.remove(aux_file)
                except Exception:
                    pass
