"""Themes: colour, faces and spacing, kept entirely out of the engine.

A theme is data. The engine never names a colour or a font file, so adopting this library does
not mean adopting someone else's look - you pass your own Theme and the guarantees are unchanged.

The two defaults exist to make the examples render on a clean machine, not to be a style
recommendation. They deliberately use fonts that ship with the operating system, because a
library whose quick start begins "first download three typefaces" does not get tried.
"""
import os
import sys


def _system_fonts():
    """(regular, italic, bold) paths that exist on this machine.

    Falls back through the usual locations per platform and finally to PIL's bundled font, so
    `render` always has something to draw with. A missing font should degrade the LOOK, never
    break the guarantee about the words.
    """
    candidates = {
        "win32": [
            (r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\segoeuii.ttf",
             r"C:\Windows\Fonts\segoeuib.ttf"),
            (r"C:\Windows\Fonts\arial.ttf", r"C:\Windows\Fonts\ariali.ttf",
             r"C:\Windows\Fonts\arialbd.ttf"),
        ],
        "darwin": [
            ("/System/Library/Fonts/Helvetica.ttc",) * 3,
            ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Italic.ttf",
             "/Library/Fonts/Arial Bold.ttf"),
        ],
    }.get(sys.platform, [
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ])
    for group in candidates:
        if all(os.path.exists(p) for p in group):
            return group
    return (None, None, None)


_REG, _ITAL, _BOLD = _system_fonts()


class Theme:
    """Everything the engine needs that is not the words.

    `safe` is the fraction of the height kept clear at the bottom. It exists because vertical
    video platforms overlay captions and interface there, and a card that reads perfectly on a
    desktop is unreadable once a platform draws its own furniture over the last fifth of it.
    """

    def __init__(self, background=(18, 18, 20), ink=(240, 238, 234), accent=(240, 168, 66),
                 muted=(150, 146, 140), base_font=None, accent_font=None, note_font=None,
                 margin=0.089, safe=0.10, rule=True):
        self.background = background
        self.ink = ink
        self.accent = accent
        self.muted = muted
        self.base_font = base_font or _BOLD or _REG
        self.accent_font = accent_font or _ITAL or _REG
        self.note_font = note_font or _REG
        self.margin = margin
        self.safe = safe
        self.rule = rule

    def usable(self, width, height):
        """(x, top, right, bottom) - the rectangle text is allowed to occupy."""
        x = int(width * self.margin)
        return x, int(height * 0.14), width - x, int(height * (1 - self.safe))


DARK = Theme()
LIGHT = Theme(background=(246, 244, 240), ink=(24, 24, 26), accent=(178, 88, 30),
              muted=(112, 110, 106))
