"""Where the scanned surfaces and the printed labels are kept."""

from pathlib import Path

CACHE = Path(__file__).resolve().parents[2] / "node_modules/.cache/scenes"


def scanned(name, kind):
    """A picture of an ambientCG surface fetched by scans.py."""
    return CACHE / "scans" / name / f"{name}_2K-JPG_{kind}.jpg"


def surface(name, kind):
    """A picture of a Poly Haven surface fetched by scans.py."""
    return CACHE / "scans" / name / f"{kind}.jpg"


def printed(name):
    """A label drawn by labels.mjs."""
    return CACHE / "labels" / f"{name}.png"
