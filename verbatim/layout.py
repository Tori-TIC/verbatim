"""Geometry and type fitting - the part that decides whether text fits before it is drawn.

The whole point of this library is that it refuses to produce a card it cannot keep its promises
about. That refusal has to happen HERE, at measurement time, because once pixels are written the
damage is invisible: a clipped word looks like a design choice, and nobody reads the image they
just generated.

Two measurements do the work:

  measure()  the real ink box of a line, using the SAME fonts the drawing pass will use. A line
             whose accent word is set in a second face is wider than the same line measured in
             one face, and a block measured in one face will overrun the box it was declared to
             fit. This is not hypothetical; it is the first bug this library was written after.

  fit()      the largest type size whose block fits the box it was given. Sizing from the BOX
             rather than from a chosen point size is what makes the guarantee hold for copy the
             author has not written yet. A hardcoded size is correct until someone rewrites the
             headline one word longer.
"""
from PIL import ImageFont


class Run:
    """One stretch of text drawn in one face: the unit both measuring and drawing agree on."""

    __slots__ = ("text", "font", "color", "accent")

    def __init__(self, text, font, color, accent=False):
        self.text = text
        self.font = font
        self.color = color
        self.accent = accent


def split_accent(line, marker="*"):
    """'Nothing *billed*' -> ('Nothing ', 'billed', ''). No marker means one plain part.

    A marker is used rather than a separate field so the emphasis travels WITH the sentence.
    Authors reorder copy; a positional index does not survive that, and an index pointing at the
    wrong word is a silent error rather than a loud one.
    """
    if marker not in line:
        return line, "", ""
    before, _, rest = line.partition(marker)
    word, _, after = rest.partition(marker)
    return before, word, after


def runs_for(line, base, accent_font, ink, accent_color, marker="*"):
    before, word, after = split_accent(line, marker)
    out = []
    for text, font, color, is_accent in (
        (before, base, ink, False),
        (word, accent_font, accent_color, True),
        (after, base, ink, False),
    ):
        if text:
            out.append(Run(text, font, color, is_accent))
    return out


def measure(draw, lines, base, accent_font, leading, marker="*"):
    """(widest line, total height) using the fonts that will actually be drawn.

    Height is measured to the real descender of the last line, not to a nominal line height. A
    serif accent set larger than the body hangs below the leading, and anything the caller places
    directly underneath - a rule, a note - lands on top of it.
    """
    widest = 0.0
    tallest_tail = 0
    for line in lines:
        w = 0.0
        for run in runs_for(line, base, accent_font, None, None, marker):
            w += draw.textlength(run.text, font=run.font)
            tallest_tail = max(tallest_tail, sum(run.font.getmetrics()))
        widest = max(widest, w)
    return widest, leading * (len(lines) - 1) + tallest_tail


def fit(draw, lines, box_w, box_h, font_for, start, minimum=14, step=2, leading_ratio=1.06,
        marker="*"):
    """Largest size whose block fits (box_w, box_h). Returns (base, accent, leading, size).

    `font_for(size)` returns the (base, accent) pair for a size, so a caller can mix faces
    without this module knowing anything about which ones.

    Returns the minimum size when nothing fits. The caller decides what to do about that - this
    function's job is to report the best it can do, and `render` turns an impossible fit into a
    refusal. A layout engine that silently returns unreadable 6pt type is the failure this
    library exists to prevent.
    """
    size = start
    while size > minimum:
        base, accent_font = font_for(size)
        leading = int(size * leading_ratio)
        w, h = measure(draw, lines, base, accent_font, leading, marker)
        if w <= box_w and h <= box_h:
            return base, accent_font, leading, size
        size -= step
    base, accent_font = font_for(minimum)
    return base, accent_font, int(minimum * leading_ratio), minimum


def wrap(draw, text, font, max_w):
    """Greedy wrap by MEASURED width, never by character count.

    Character counts are a proxy for width and they are wrong for every proportional face: 'lll'
    and 'WWW' are the same count and nowhere near the same width. Wrapping by count is how a
    line ends up one word too long in exactly the cases nobody tested.
    """
    words, lines, cur = text.split(), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if cur and draw.textlength(trial, font=font) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def font_pair(base_path, accent_path):
    """A `font_for` callable that loads the two faces at a shared size."""
    def make(size):
        return (ImageFont.truetype(base_path, size),
                ImageFont.truetype(accent_path, max(1, int(size * 1.04))))
    return make
