"""
Flask service for LaTeX to PDF generation.
Centralized application that handles validation, template rendering, and PDF compilation.
Render to CI/CD
"""

import os
import subprocess
import tempfile
import shutil
import json
from pathlib import Path
from typing import Any, Dict, List, Mapping, MutableMapping
from io import BytesIO
from datetime import datetime
from jinja2 import Template, Environment, BaseLoader

from flask import Flask, request, jsonify, send_file

app = Flask(__name__)

# LaTeX special characters that need escaping
LATEX_ESCAPES = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}

# Schema definitions
ACCOUNT_KEYS = [
    "account_no", "open_date", "account_type", "nominee_name",
    "mode_of_operation", "total_balance", "mab_required",
    "available_balance", "mab_maintained", "primary_gstin", "account_holder_names"
]

CUSTOMER_KEYS = [
    "name", "cif_number", "mobile", "email", "kyc_compiled",
    "kyc_expiry_date", "ckyc_id", "primary_id_type", "date_of_birth",
    "statement_date", "address"
]

BRANCH_KEYS = [
    "branch_no", "branch_name", "phone_no", "ifsc", "email", "gstin", "address"
]

TRANSACTION_KEYS = [
    "sr_no", "date", "particulars", "reference_no", "debit", "credit", "balance", "channel"
]

SUMMARY_KEYS = [
    "total_transaction_count", "opening_balance", "total_debit_count",
    "total_debit_amount", "total_credit_count", "total_credit_amount", "closing_balance"
]

BANK_INFO_KEYS = ["ho_address", "tagline"]
CONTACT_INFO_KEYS = ["toll_free_number", "website"]
SOCIAL_MEDIA_KEYS = ["twitter", "whatsapp", "linkedin", "pinterest", "facebook", "youtube", "instagram"]


class ValidationError(ValueError):
    """Raised when the payload does not conform to the expected schema."""
    pass


def escape_latex(value: Any) -> str:
    """Escape LaTeX special characters in a value and coerce to string."""
    if value is None:
        return ""
    text = str(value)
    for char, replacement in LATEX_ESCAPES.items():
        text = text.replace(char, replacement)
    return text


def _assert_dict(obj: Any, name: str) -> MutableMapping[str, Any]:
    if not isinstance(obj, MutableMapping):
        raise ValidationError(f"{name} must be an object/dict")
    return obj


def _assert_keys(data: Mapping[str, Any], required: List[str], name: str) -> None:
    missing = [key for key in required if key not in data]
    if missing:
        raise ValidationError(f"{name} missing required keys: {', '.join(missing)}")


def _sanitize_mapping(data: MutableMapping[str, Any], allowed: List[str]) -> Dict[str, str]:
    """Sanitize and escape a mapping for LaTeX."""
    sanitized: Dict[str, str] = {}
    for key in allowed:
        sanitized[key] = escape_latex(data.get(key, ""))
    return sanitized


def _validate_transactions(transactions_raw: Any, allowed_keys: List[str]) -> List[Dict[str, str]]:
    """Validate and sanitize transactions list."""
    if not isinstance(transactions_raw, list):
        raise ValidationError("transactions must be a list")
    transactions: List[Dict[str, str]] = []
    for idx, tx in enumerate(transactions_raw, start=1):
        mapping = _assert_dict(tx, f"transactions[{idx}]")
        _assert_keys(mapping, allowed_keys, f"transactions[{idx}]")
        transactions.append(_sanitize_mapping(mapping, allowed_keys))
    return transactions


def validate_and_sanitize_payload(payload: Any) -> Dict[str, Any]:
    """
    Validate the payload structure and return a sanitized copy.
    
    Expected top-level keys:
    - account_details: dict
    - customer_details: dict
    - branch_details: dict
    - transactions: list of dict
    - summary: dict
    - bank_info: dict
    - contact_info: dict
    - social_media: dict
    """
    data = _assert_dict(payload, "payload")
    
    required_top_level = [
        "account_details", "customer_details", "branch_details", "transactions",
        "summary", "bank_info", "contact_info", "social_media"
    ]
    _assert_keys(data, required_top_level, "payload")
    
    account = _sanitize_mapping(
        _assert_dict(data["account_details"], "account_details"),
        ACCOUNT_KEYS
    )
    customer = _sanitize_mapping(
        _assert_dict(data["customer_details"], "customer_details"),
        CUSTOMER_KEYS
    )
    branch = _sanitize_mapping(
        _assert_dict(data["branch_details"], "branch_details"),
        BRANCH_KEYS
    )
    
    transactions = _validate_transactions(data["transactions"], TRANSACTION_KEYS)
    
    summary = _sanitize_mapping(
        _assert_dict(data["summary"], "summary"),
        SUMMARY_KEYS
    )
    bank_info = _sanitize_mapping(
        _assert_dict(data["bank_info"], "bank_info"),
        BANK_INFO_KEYS
    )
    contact_info = _sanitize_mapping(
        _assert_dict(data["contact_info"], "contact_info"),
        CONTACT_INFO_KEYS
    )
    social_media = _sanitize_mapping(
        _assert_dict(data["social_media"], "social_media"),
        SOCIAL_MEDIA_KEYS
    )
    
    return {
        "account_details": account,
        "customer_details": customer,
        "branch_details": branch,
        "transactions": transactions,
        "summary": summary,
        "bank_info": bank_info,
        "contact_info": contact_info,
        "social_media": social_media,
    }


def _sanitize_font_name(value: str, default: str = "TeX Gyre Termes") -> str:
    """Best-effort sanitization for a font name injected into LaTeX."""
    if not value:
        return default
    allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 -")
    if any(ch not in allowed for ch in value):
        return default
    return value


def _format_statement_date(statement_date_str: str) -> str:
    """
    Format statement date.
    
    Args:
        statement_date_str: The date string from payload
    
    Returns:
        The statement date string
    """
    if statement_date_str:
        return statement_date_str
    
    from datetime import datetime, timezone, timedelta
    
    # Strictly use datetime.now() with GMT+05:30 timezone - no hardcoding
    ist_timezone = timezone(timedelta(hours=5, minutes=30))
    current_datetime = datetime.now(ist_timezone)
    
    # Format strictly as: "Wed Nov 19 22:28:16 GMT+05:30 2025"
    formatted = current_datetime.strftime("%a %b %d %H:%M:%S GMT+05:30 %Y")
    
    return formatted


def generate_latex_content(data: Dict[str, Any]) -> str:
    """Generate LaTeX content using latex2pdf.tex template."""
    # Ensure date format
    # Use existing helper _format_statement_date
    statement_date_raw = data["customer_details"].get("statement_date", "")
    data["customer_details"]["statement_date"] = _format_statement_date(statement_date_raw)
    
    # Add PDF generation timestamp (current time in IST)
    from datetime import datetime, timezone, timedelta
    ist_timezone = timezone(timedelta(hours=5, minutes=30))
    generation_time = datetime.now(ist_timezone)
    # Format: "Fri Jan 02 22:41:46 GMT+05:30 2026"
    data["customer_details"]["generation_time"] = generation_time.strftime("%a %b %d %H:%M:%S GMT+05:30 %Y")
    
    # Helper to insert break points in long strings (e.g. IMPS/...)
    def _wrap_text(text: str) -> str:
        if not text:
            return ""
        # Insert zero-width space after slashes to allow wrapping
        return text.replace("/", "/\\hspace{0pt}").replace("-", "-\\hspace{0pt}")

    # Process transactions to add wrapping
    for tx in data["transactions"]:
        tx["particulars"] = _wrap_text(tx["particulars"])
        tx["reference_no"] = _wrap_text(tx["reference_no"])

    # Read template
    project_root = Path(__file__).parent
    template_path = project_root / "latex2pdf.tex"
    
    if not template_path.exists():
         # Fallback or error?
         raise RuntimeError(f"Template file not found: {template_path}")

    with open(template_path, "r", encoding="utf-8") as f:
        template_str = f.read()
    
    # Configure Jinja2 environment for LaTeX
    # Use standard LaTeX-safe delimiters to avoid conflicts
    env = Environment(
        block_start_string='\\BLOCK{',
        block_end_string='}',
        variable_start_string='\\VAR{',
        variable_end_string='}',
        comment_start_string='\\#{',
        comment_end_string='}',
        line_statement_prefix='%%',
        line_comment_prefix='%#',
        trim_blocks=True,
        autoescape=False,
        loader=BaseLoader()
    )
    
    template = env.from_string(template_str)
    return template.render(**data)


def compile_latex_to_pdf(tex_content: str, work_dir: Path) -> Path:
    """
    Compile LaTeX content to PDF using xelatex.
    Returns the path to the generated PDF.
    """
    tex_file = work_dir / "statement.tex"
    pdf_file = work_dir / "statement.pdf"
    
    # Write LaTeX content to file
    with open(tex_file, "w", encoding="utf-8") as f:
        f.write(tex_content)
    
    # Copy logo and icon assets into the working directory so LaTeX can find them
    project_root = Path(__file__).parent

    # logo.png at root
    logo_src = project_root / "logo.png"
    if logo_src.exists():
        shutil.copy(logo_src, work_dir / "logo.png")

    # mb_logo.png at root (added by user)
    mb_logo_src = project_root / "mb_logo.png"
    if mb_logo_src.exists():
        shutil.copy(mb_logo_src, work_dir / "mb_logo.png")

    # social media PNGs under img/
    img_src_dir = project_root / "img"
    if img_src_dir.exists() and img_src_dir.is_dir():
        img_dest_dir = work_dir / "img"
        img_dest_dir.mkdir(parents=True, exist_ok=True)
        for name in [
            "twitter.png",
            "whatsapp.png",
            "linkedin.png",
            "pinterest.png",
            "facebook.png",
            "youtube.png",
            "instagram.png",
        ]:
            src = img_src_dir / name
            if src.exists():
                shutil.copy(src, img_dest_dir / name)
    
    # Compile with xelatex (required for fontspec and Times New Roman)
    try:
        timeout_seconds = int(os.getenv("LATEX_TIMEOUT_SECONDS", "60"))
        result = subprocess.run(
            [
                "xelatex",
                "-shell-escape",
                "-interaction=nonstopmode",
                "-output-directory",
                str(work_dir),
                str(tex_file),
            ],
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            cwd=work_dir
        )

        pdf_exists = pdf_file.exists()

        # XeLaTeX sometimes exits with 1 even when a PDF is produced (e.g., rerun warnings).
        if result.returncode != 0 and not pdf_exists:
            error_msg = result.stderr or result.stdout
            raise RuntimeError(f"LaTeX compilation failed: {error_msg}")

        if result.returncode != 0 and pdf_exists:
            logger = getattr(app, "logger", None)
            if logger:
                logger.warning("XeLaTeX exited with %s but PDF was produced; continuing", result.returncode)
            else:
                print(f"XeLaTeX exited with {result.returncode} but PDF was produced; continuing")

        if not pdf_exists:
            raise RuntimeError("PDF file was not generated")

        return pdf_file
    except subprocess.TimeoutExpired:
        raise RuntimeError("LaTeX compilation timed out")
    except FileNotFoundError:
        raise RuntimeError("xelatex not found. Please install TeX Live or MiKTeX.")


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy"}), 200


@app.route("/generate-pdf", methods=["POST"])
def generate_pdf():
    """
    Generate PDF from LaTeX template.
    
    Expects JSON payload with:
    - account_details
    - customer_details
    - branch_details
    - transactions
    - summary
    - bank_info
    - contact_info
    - social_media
    """
    try:
        # Get JSON payload
        if not request.is_json:
            return jsonify({"error": "Request must be JSON"}), 400
        
        payload = request.get_json()
        if not payload:
            return jsonify({"error": "Empty payload"}), 400
        
        # Generate PDF from payload
        try:
            pdf_bytes = _generate_pdf_from_data(payload)
        except ValueError as e:
            return jsonify({"error": str(e)}), 400
        except RuntimeError as e:
            return jsonify({"error": str(e)}), 500
        
        # Return PDF file from memory
        return send_file(
            pdf_bytes,
            mimetype="application/pdf",
            as_attachment=True,
            download_name="statement.pdf"
        )
    
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


def _generate_pdf_from_data(data: Dict[str, Any]) -> BytesIO:
    """Helper function to generate PDF from data dictionary."""
    # Validate and sanitize payload
    try:
        sanitized_data = validate_and_sanitize_payload(data)
    except ValidationError as e:
        raise ValueError(str(e))
    
    # Generate LaTeX content directly from data
    tex_content = generate_latex_content(sanitized_data)
    
    # Create temporary directory for compilation
    with tempfile.TemporaryDirectory() as temp_dir:
        work_dir = Path(temp_dir)
        
        # Compile LaTeX to PDF
        try:
            pdf_path = compile_latex_to_pdf(tex_content, work_dir)
        except RuntimeError as e:
            raise RuntimeError(str(e))
        
        # Read PDF into memory to avoid corruption when temp directory is deleted
        with open(pdf_path, "rb") as pdf_file:
            pdf_bytes = BytesIO(pdf_file.read())
        
        pdf_bytes.seek(0)
        return pdf_bytes


@app.route("/debug-latex", methods=["GET"])
def debug_latex():
    """Debug endpoint to view generated LaTeX content."""
    try:
        project_root = Path(__file__).parent
        mock_data_path = project_root / "mock_data.json"
        
        if not mock_data_path.exists():
            return jsonify({"error": "mock_data.json not found"}), 404
        
        with open(mock_data_path, "r", encoding="utf-8") as f:
            mock_data = json.load(f)
        
        sanitized_data = validate_and_sanitize_payload(mock_data)
        latex_content = generate_latex_content(sanitized_data)
        
        # Return first 2000 chars as preview
        return jsonify({
            "preview": latex_content[:2000],
            "full_length": len(latex_content),
            "account_no_in_latex": "60545543019" in latex_content,
            "customer_name_in_latex": "PRIYANSHU KUMAR" in latex_content
        }), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/generate-pdf-from-mock", methods=["GET"])
def generate_pdf_from_mock():
    """
    Generate PDF using mock_data.json file.
    This endpoint automatically loads mock_data.json and generates a PDF.
    """
    try:
        # Load mock_data.json
        project_root = Path(__file__).parent
        mock_data_path = project_root / "mock_data.json"
        
        if not mock_data_path.exists():
            return jsonify({"error": "mock_data.json not found"}), 404
        
        with open(mock_data_path, "r", encoding="utf-8") as f:
            mock_data = json.load(f)
        
        # Generate PDF from mock data
        pdf_bytes = _generate_pdf_from_data(mock_data)
        
        # Return PDF file from memory
        return send_file(
            pdf_bytes,
            mimetype="application/pdf",
            as_attachment=True,
            download_name="statement.pdf"
        )
    
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 500
    except Exception as e:
        app.logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        return jsonify({"error": f"Internal server error: {str(e)}"}), 500


if __name__ == "__main__":
    # Render sets PORT; for local dev default to 5001.
    port = int(os.getenv("PORT", "5001"))
    debug = os.getenv("FLASK_DEBUG", "1") == "1"

    print(f"Starting Flask service on port {port}")
    app.run(host="0.0.0.0", port=port, debug=debug)
