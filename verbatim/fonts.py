"""Find fonts without ever failing to find one.

The 0.1.0 theme looked for one exact trio of files per platform and, if any one of the three was
missing, handed the engine `None` and crashed on the first `render`. A missing font should degrade
the LOOK of a card, never stop it from being drawn, and never touch the promise about the words.

Order of preference for each face (regular, italic, bold):
  1. a path you pass in a Theme
  2. the first file that exists in the lists below (one list per face, so a machine that has the
     regular face but not the italic one still gets two real faces)
  3. Pillow's bundled scalable font, which exists on every machine Pillow runs on
"""
import os
import sys

from PIL import ImageFont

_LINUX = "/usr/share/fonts/truetype/"
_CANDIDATES = {
    "regular": [
        _LINUX + "dejavu/DejaVuSans.ttf", _LINUX + "liberation/LiberationSans-Regular.ttf",
        _LINUX + "liberation2/LiberationSans-Regular.ttf", _LINUX + "noto/NotoSans-Regular.ttf",
        _LINUX + "freefont/FreeSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/TTF/DejaVuSans.ttf",
        r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc", "/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ],
    "italic": [
        _LINUX + "dejavu/DejaVuSans-Oblique.ttf", _LINUX + "liberation/LiberationSans-Italic.ttf",
        _LINUX + "liberation2/LiberationSans-Italic.ttf", _LINUX + "noto/NotoSans-Italic.ttf",
        _LINUX + "freefont/FreeSansOblique.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Oblique.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Oblique.ttf",
        r"C:\Windows\Fonts\segoeuii.ttf", r"C:\Windows\Fonts\ariali.ttf",
        "/Library/Fonts/Arial Italic.ttf", "/System/Library/Fonts/Supplemental/Arial Italic.ttf",
    ],
    "bold": [
        _LINUX + "dejavu/DejaVuSans-Bold.ttf", _LINUX + "liberation/LiberationSans-Bold.ttf",
        _LINUX + "liberation2/LiberationSans-Bold.ttf", _LINUX + "noto/NotoSans-Bold.ttf",
        _LINUX + "freefont/FreeSansBold.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf",
        "/Library/Fonts/Arial Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ],
}


def find(face):
    """First existing path for 'regular', 'italic' or 'bold', or None."""
    extra = os.environ.get("VERBATIM_FONT_" + face.upper())
    if extra and os.path.exists(extra):
        return extra
    for path in _CANDIDATES[face]:
        if os.path.exists(path):
            return path
    return None


def load(path, size):
    """A font object at `size`. Never raises because a file is missing."""
    size = max(1, int(size))
    if path:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size)          # Pillow 10.1 and later: scalable
    except TypeError:                                 # older Pillow: fixed size, still works
        return ImageFont.load_default()
