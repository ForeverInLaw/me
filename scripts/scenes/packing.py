"""What the photographs of all the scenes have in common on their way to the
site: their weight, and the places in them written down for the stylesheets."""

import json

from PIL import Image

QUALITIES = range(88, 60, -4)


def photo(source, target, heaviest):
    """Saves a render as good as it gets under `heaviest` bytes."""
    picture = Image.open(source).convert("RGB")
    for quality in QUALITIES:
        picture.save(target, quality=quality, method=6)
        if target.stat().st_size <= heaviest:
            break


def save_mask(alpha, target, quality=80):
    """Saves a cut-out as a picture that is only see-through or not."""
    mask = Image.new("RGBA", alpha.size)
    mask.putalpha(alpha)
    mask.save(target, quality=quality, method=6)


def read(renders, view):
    return json.loads((renders / f"{view}.json").read_text())


def spot(at):
    """The middle and the size of a place, as [data-at] takes them."""
    return "; ".join(
        f"--{key}: {at[side] * 100:.2f}%"
        for key, side in (("x", "x"), ("y", "y"), ("w", "wide"), ("h", "high"))
    )


def stylesheet(target, head, wide, tall):
    """The rules of the wide pictures and those of the upright ones."""
    target.write_text(
        head
        + "\n@media (min-width: 768px) {\n"
        + "\n\n".join(wide)
        + "\n}\n\n@media (max-width: 767px) {\n"
        + "\n\n".join(tall)
        + "\n}\n",
        encoding="utf-8",
        newline="\n",
    )
