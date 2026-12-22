"""Fetches the scanned surfaces and the studio light the scenes are made with.
All of them are CC0, from ambientcg.com and polyhaven.com."""

import io
import urllib.request
import zipfile

from files import CACHE

SURFACES = (
    "Metal009",
    "Paper001",
    "Rock029",
    "Rock031",
    "Scratches003",
    "Scratches005",
    "SurfaceImperfections003",
    "SurfaceImperfections013",
    "SurfaceImperfections015",
)
PLANES = {
    "painted_concrete_02": ("rough", "disp"),
    "oak_veneer_01": ("diff", "rough", "disp"),
}
PLANE = "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/4k/{0}/{0}_{1}_4k.jpg"
STUDIO = "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/studio_small_09_2k.hdr"


def fetch(url):
    with urllib.request.urlopen(
        urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    ) as answer:
        return answer.read()


def gather():
    scans = CACHE / "scans"
    for name in SURFACES:
        if (scans / name).exists():
            continue
        archive = zipfile.ZipFile(
            io.BytesIO(fetch(f"https://ambientcg.com/get?file={name}_2K-JPG.zip"))
        )
        (scans / name).mkdir(parents=True)
        for entry in archive.namelist():
            if entry.endswith(".jpg") and "/" not in entry:
                (scans / name / entry).write_bytes(archive.read(entry))
    for name, kinds in PLANES.items():
        for kind in kinds:
            picture = scans / name / f"{kind}.jpg"
            if not picture.exists():
                picture.parent.mkdir(exist_ok=True)
                picture.write_bytes(fetch(PLANE.format(name, kind)))
    studio = scans / "studio_small_09.hdr"
    if not studio.exists():
        studio.write_bytes(fetch(STUDIO))
