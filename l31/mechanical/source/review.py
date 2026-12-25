"""Run the L3.1 illustrated review generator after rendering the assemblies."""
from pathlib import Path
from runpy import run_path
run_path(str(Path(__file__).resolve().parents[2]/'review/report.py'),run_name='__main__')
