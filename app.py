# -*- coding: utf-8 -*-
"""
HTML to PDF Conversion Service.

This application provides APIs for converting HTML content to PDF format,
with support for internationalization (Chinese/English), markdown rendering,
and PDF generation with custom cover pages.

Main Features:
- HTML to PDF conversion using pandoc
- LaTeX template rendering
- Image processing and base64 conversion
- Internationalization support (Chinese/English)
- Contest cover page generation
"""

import os
import logging
import subprocess

from flask import Flask, request

from common.templates import generate_problem_html, preprocess_html_file
from common.pdf import (
    build_pandoc_pdf_command,
    generate_contest_cover_pdf,
    TEMP_PROBLEMS_PDF,
    cleanup_temp_files,
)
from common.utils import parse_json_data, create_api_response, sanitize_path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    force=True,
)
logger = logging.getLogger(__name__)

# Create Flask application
app = Flask(__name__)


def generate_pdf_from_paths(
    processed_paths: list,
    output_path: str,
    contest_title: str = None,
    contest_data: str = None,
    use_chinese: bool = False,
    use_cover: bool = False,
    contest_problems: list = None,
    host_organization: str = None,
    organizing_organization: str = None,
):
    """
    Generate PDF from processed HTML paths.

    Args:
        processed_paths: List of processed HTML file paths
        output_path: Output PDF file path
        contest_title: Title of the contest
        contest_data: Contest data string
        use_chinese: Whether to use Chinese text
        use_cover: Whether to include cover page
        contest_problems: List of problem dictionaries
        host_organization: Host organization name
        organizing_organization: Organizing organization name

    Returns:
        subprocess.CompletedProcess result
    """
    if not use_cover:
        command = build_pandoc_pdf_command(
            processed_paths,
            output_path,
            contest_title,
            contest_data,
            use_chinese,
            show_page_numbers=True,
        )
        return subprocess.run(
            command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )

    command_temp = build_pandoc_pdf_command(
        processed_paths,
        TEMP_PROBLEMS_PDF,
        contest_title,
        contest_data,
        use_chinese,
        show_page_numbers=True,
    )
    temp_result = subprocess.run(
        command_temp, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )

    if temp_result.returncode != 0 or not os.path.exists(TEMP_PROBLEMS_PDF):
        error_msg = (
            f"Failed to generate problems PDF. "
            f"Return code: {temp_result.returncode}, Error: {temp_result.stderr}"
        )
        logger.error(error_msg)
        raise Exception(error_msg)

    try:
        generate_contest_cover_pdf(
            contest_title,
            contest_data,
            contest_problems,
            output_path,
            host_organization,
            organizing_organization,
            TEMP_PROBLEMS_PDF,
            use_chinese,
        )
        if not os.path.exists(output_path):
            error_msg = f"Cover PDF file does not exist after merge: {output_path}"
            logger.error(error_msg)
            raise Exception(error_msg)
        if os.path.exists(TEMP_PROBLEMS_PDF):
            try:
                os.remove(TEMP_PROBLEMS_PDF)
            except Exception:
                pass
        return subprocess.CompletedProcess(
            args=[], returncode=0, stdout="Cover PDF merged successfully", stderr=""
        )
    except Exception as e:
        logger.error(f"Failed to create cover page: {str(e)}", exc_info=True)
        raise


@app.route("/html", methods=["POST"])
def api_generate_html():
    """Generate HTML file from problem parameters."""
    try:
        param_keys = [
            "input_path",
            "timeLimit",
            "memoryLimit",
            "title",
            "description",
            "input",
            "output",
            "hint",
            "examples",
            "selections",
            "use_chinese",
        ]
        params = {key: request.form.get(key, None) for key in param_keys}
        params["use_chinese"] = (
            params["use_chinese"].lower() == "true" if params["use_chinese"] else False
        )

        rendered_html = generate_problem_html(params)

        from bs4 import BeautifulSoup

        with open(params["input_path"], "w", encoding="utf-8") as f:
            soup = BeautifulSoup(rendered_html, features="html.parser")
            f.write(soup.prettify())

        return create_api_response(
            success=True,
            message="HTML file generated successfully",
            data={"input_path": params["input_path"]},
            status_code=200,
        )

    except Exception as e:
        logger.error(
            f"Failed to generate HTML for problem: {params.get('title', 'unknown')}, error: {str(e)}"
        )
        return create_api_response(
            success=False,
            message=f"Failed to generate HTML: {str(e)}",
            status_code=500,
        )


@app.route("/pdf", methods=["POST"])
def api_generate_pdf():
    """Generate PDF file from HTML files."""
    try:
        input_path = request.form.get("input_path")
        output_path = request.form.get("output_path")
        contest_title = request.form.get("contest_title")
        contest_data = request.form.get("contest_data")
        contest_problems_str = request.form.get("contest_problems")
        host_organization = request.form.get("host_organization")
        organizing_organization = request.form.get("organizing_organization")
        use_chinese = request.form.get("use_chinese", "false").lower() == "true"
        use_cover = request.form.get("use_cover", "false").lower() == "true"

        if not input_path:
            return create_api_response(
                success=False,
                message="Missing required parameter: input_path",
                status_code=400,
            )

        input_paths = input_path.split(",")
        input_paths = [sanitize_path(path) for path in input_paths]

        contest_problems = (
            parse_json_data(contest_problems_str) if contest_problems_str else []
        )

        processed_paths = [preprocess_html_file(path) for path in input_paths]

        result = generate_pdf_from_paths(
            processed_paths,
            output_path,
            contest_title,
            contest_data,
            use_chinese,
            use_cover,
            contest_problems,
            host_organization,
            organizing_organization,
        )

        cleanup_temp_files(processed_paths, original_paths=input_paths)

        if result.returncode != 0:
            logger.error(f"Pandoc execution failed: {result.stderr}")
            return create_api_response(
                success=False,
                message=f"Failed to generate PDF: {result.stderr}",
                status_code=500,
            )

        if not os.path.exists(output_path):
            logger.error(f"PDF file not generated: {output_path}")
            return create_api_response(
                success=False,
                message=f"PDF file generation failed: {output_path}",
                status_code=500,
            )

        return create_api_response(
            success=True,
            message="PDF file generated successfully",
            data={"output_path": output_path},
            status_code=200,
        )

    except Exception as e:
        logger.error(f"Unexpected error while generating PDF: {str(e)}")
        return create_api_response(
            success=False,
            message=f"Failed to generate PDF: {str(e)}",
            status_code=500,
        )


@app.route("/cover", methods=["POST"])
def api_generate_cover():
    """Generate contest cover PDF."""
    try:
        contest_title = request.form.get("contest_title", "")
        contest_data = request.form.get("contest_data", "")
        contest_problems_str = request.form.get("contest_problems", "")
        host_organization = request.form.get("host_organization")
        organizing_organization = request.form.get("organizing_organization")
        output_path = request.form.get("output_path")
        use_chinese = request.form.get("use_chinese", "false").lower() == "true"

        if not output_path:
            from common.pdf import TEMP_COVER_OUTPUT_PDF

            output_path = TEMP_COVER_OUTPUT_PDF

        contest_problems = parse_json_data(contest_problems_str)

        output_path = generate_contest_cover_pdf(
            contest_title,
            contest_data,
            contest_problems,
            output_path,
            host_organization,
            organizing_organization,
            None,
            use_chinese,
        )

        if os.path.exists(output_path):
            return create_api_response(
                success=True,
                message="Cover PDF generated successfully",
                data={"output_path": output_path},
                status_code=200,
            )
        else:
            logger.error("PDF file generation failed")
            return create_api_response(
                success=False,
                message="Failed to generate PDF file",
                status_code=500,
            )
    except Exception as e:
        logger.error(f"Unexpected error while generating cover: {str(e)}")
        return create_api_response(
            success=False,
            message=f"Failed to generate cover: {str(e)}",
            status_code=500,
        )


# Application entry point
application = app


def main():
    """Main entry point for running the application."""
    logger.info("=== The HTML to PDF conversion service Started ===")
    logger.info("Available Route: POST /html, POST /pdf, POST /cover")
    app.run(host="0.0.0.0", port=5000, debug=False)


if __name__ == "__main__":
    main()
