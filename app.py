"""Flask application for AI-Powered Jira Sprint Performance Automation."""

import os
import re
import os

os.makedirs("outputs", exist_ok=True)
os.makedirs("output", exist_ok=True)
os.makedirs("reports", exist_ok=True)
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, send_file

from utils.analytics import build_filter_options, calculate_metrics, filter_dataframe, prepare_dataframe
from utils.column_mapper import column_mapping_summary, map_columns, missing_column_warnings
from utils.excel_generator import generate_excel_report
from utils.pdf_generator import generate_pdf_report


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(32)

OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

_report_data = {}
_source_df = None
_threshold = 80


def _parse_threshold(value):
    try:
        threshold = float(value)
    except (TypeError, ValueError):
        threshold = 80.0
    return max(0.0, min(100.0, threshold))


def _report_filename(extension):
    start = re.sub(r"[^A-Za-z0-9._-]+", "_", str(_report_data.get("analysis_start", "overall"))).strip("_")
    end = re.sub(r"[^A-Za-z0-9._-]+", "_", str(_report_data.get("analysis_end", "overall"))).strip("_")
    return "sprint_performance_report_{}_to_{}.{}".format(start, end, extension)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    global _report_data, _source_df, _threshold
    uploaded_file = request.files.get("file")
    if uploaded_file is None:
        return jsonify({"error": "No file uploaded."}), 400
    if not uploaded_file.filename:
        return jsonify({"error": "Empty filename."}), 400

    filename = uploaded_file.filename.lower()
    try:
        if filename.endswith(".csv"):
            source = pd.read_csv(uploaded_file)
        elif filename.endswith((".xls", ".xlsx", ".xlsm")):
            source = pd.read_excel(uploaded_file)
        else:
            return jsonify({"error": "Unsupported file type. Upload .csv or .xlsx."}), 400
    except Exception as exc:
        return jsonify({"error": "Unable to read the uploaded file: " + str(exc)}), 400

    if source.empty:
        return jsonify({"error": "The uploaded file is empty."}), 400

    _threshold = _parse_threshold(request.form.get("threshold", 80))
    mapped, mapped_fields = map_columns(source)
    _source_df = prepare_dataframe(mapped)
    _report_data = calculate_metrics(_source_df, threshold=_threshold)
    return jsonify({
        "success": True,
        "data": _report_data,
        "rows": len(source),
        "cols": list(source.columns),
        "mapped_fields": mapped_fields,
        "mapping_summary": column_mapping_summary(mapped_fields),
        "warnings": missing_column_warnings(mapped_fields),
        "filter_options": build_filter_options(_source_df),
    })


@app.route("/filter", methods=["POST"])
def apply_dashboard_filters():
    global _report_data, _source_df, _threshold
    if _source_df is None:
        return jsonify({"error": "No data loaded. Upload a file first."}), 400

    filters = request.get_json(silent=True) or {}
    _threshold = _parse_threshold(filters.get("threshold", _threshold))
    filtered = filter_dataframe(_source_df, filters)
    _report_data = calculate_metrics(filtered, threshold=_threshold)
    return jsonify({"success": True, "data": _report_data, "rows": len(filtered)})


@app.route("/generate-files", methods=["POST"])
def generate_files():
    if not _report_data:
        return jsonify({"error": "No data loaded. Upload a file first."}), 400
    excel_path = OUTPUT_DIR / _report_filename("xlsx")
    pdf_path = OUTPUT_DIR / _report_filename("pdf")
    generate_excel_report(_report_data, str(excel_path))
    generate_pdf_report(_report_data, str(pdf_path))
    return jsonify({
        "success": True,
        "xlsx": str(excel_path),
        "pdf": str(pdf_path),
        "output_dir": str(OUTPUT_DIR),
    })


@app.route("/download-pdf")
def download_pdf():
    if not _report_data:
        return jsonify({"error": "No data. Upload a file first."}), 400
    pdf_path = OUTPUT_DIR / _report_filename("pdf")
    generate_pdf_report(_report_data, str(pdf_path))
    return send_file(str(pdf_path), as_attachment=True, download_name=pdf_path.name, mimetype="application/pdf")


@app.route("/download-excel")
def download_excel():
    if not _report_data:
        return jsonify({"error": "No data. Upload a file first."}), 400
    excel_path = OUTPUT_DIR / _report_filename("xlsx")
    generate_excel_report(_report_data, str(excel_path))
    return send_file(
        str(excel_path),
        as_attachment=True,
        download_name=excel_path.name,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if __name__ == "__main__":
    print("Sprint Reporter starting...")
    print("Output directory: " + str(OUTPUT_DIR))
    print("Open: http://127.0.0.1:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
