"""
Sprint Performance Reporter - Startup Script
Usage: python run.py
Then open: http://127.0.0.1:5000
"""
import os
import sys

print("=" * 60)
print("  SPRINT PERFORMANCE REPORTER")
print("=" * 60)

# Check dependencies
try:
    import flask, pandas, openpyxl, reportlab
    print("✅ All dependencies found")
except ImportError as e:
    print(f"❌ Missing dependency: {e}")
    print("   Run: pip install -r requirements.txt")
    sys.exit(1)

# Show output directory
from pathlib import Path
out_dir = Path(__file__).resolve().parent / "outputs"
out_dir.mkdir(exist_ok=True)
print(f"📁 Output directory: {out_dir}")
print(f"🌐 Dashboard: http://127.0.0.1:5000")
print("=" * 60)

from app import app
app.run(debug=False, host="0.0.0.0", port=5000)
