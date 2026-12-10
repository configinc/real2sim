"""Compatibility entry point referenced by published padlock manifests."""
from pathlib import Path
from runpy import run_path

if __name__ == "__main__":
    repo = Path(__file__).resolve().parents[1]
    run_path(str(repo / "environments/lge-demo-padlock/tools/fit_response.py"), run_name="__main__")
