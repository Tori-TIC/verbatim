"""Render a card, and refuse rather than ship one that breaks either promise.

The two promises:

  1. Every word you wrote appears, exactly as written.
  2. Nothing is clipped, overlapped, or pushed outside the safe area.

Both are checked against a MANIFEST the renderer builds while drawing: every run of text, the
exact string, and the box it occupies. The manifest is returned with the image, so the check is
not a separate program guessing from pixels - it is the renderer reporting what it did, and the
verifier holding it to the spec.

Why this library exists. A generative design tool was given four rows of measured numbers -
12, 8, 0, 0 - and rendered 112, 8, 3, 0, 0, printed "SALESS", and garbled every label, with the
digits baked into a raster layer where no text check could see them. Separately, a hand-written
renderer twice put a line past the frame edge, where it was silently clipped. Both failures are
invisible until a human reads the image, and nobody reads the image they just generated.

So: a card whose words cannot be trusted is not a card, and this returns an error instead.
"""
from PIL import Image, ImageDraw

from . import fonts, layout
from .theme import DARK


class Overflow(Exception):
    """Raised when the card cannot be drawn without breaking a promise.

    Carries the offending field and the measurement, because "it did not fit" is not actionable
    and "the note needs 412px of a 380px band" is.
    """


class SpecError(ValueError):
    """The spec itself cannot be drawn as written (for example two accent words on one line).

    Raised before anything is drawn, so a bad spec is reported as a bad spec and not discovered
    later as a strange verification failure.
    """


class Box:
    """A drawn run: the exact text, the INK it covers, and the LINE it belongs to.

    `line` is the y the text was drawn at - its baseline anchor - and it is kept separate from
    the ink box on purpose. Ink cannot identify a line: "above the" has ascenders and "answer."
    does not, so two runs sitting side by side on one line have ink boxes starting 50px apart.
    Using ink to decide "are these the same line?" reported a perfectly set headline as
    self-overlapping. The anchor is what the renderer actually knows.
    """

    __slots__ = ("text", "x", "y", "w", "h", "field", "line")

    def __init__(self, text, x, y, w, h, field, line):
        self.text, self.x, self.y, self.w, self.h = text, x, y, w, h
        self.field, self.line = field, line

    def as_dict(self):
        return {"text": self.text, "field": self.field, "line": round(self.line),
                "x": round(self.x), "y": round(self.y),
                "w": round(self.w), "h": round(self.h)}


def _ink(draw, xy, text, font):
    """The box the glyphs actually cover, not the box the font metrics reserve.

    This distinction is the difference between a useful collision check and a useless one. Metric
    boxes span the full ascent and descent of the face, so at any tight leading two consecutive
    lines ALWAYS overlap on paper while looking perfectly clean on screen. Checking metrics would
    reject every well-set headline in the library's own examples - it did, on the first run.

    Ink boxes overlap only when a descender genuinely reaches into the line below it, which is
    the thing worth refusing.
    """
    box = draw.textbbox(xy, text, font=font)
    if box[2] <= box[0] or box[3] <= box[1]:          # whitespace has no ink
        w = draw.textlength(text, font=font)
        return (xy[0], xy[1], xy[0] + w, xy[1] + 1)
    return box


def _draw_runs(draw, runs, x, y, manifest, field):
    for run in runs:
        advance = draw.textlength(run.text, font=run.font)
        box = _ink(draw, (x, y), run.text, run.font)
        draw.text((x, y), run.text, font=run.font, fill=run.color)
        manifest.append(Box(run.text, box[0], box[1], box[2] - box[0], box[3] - box[1],
                            field, y))
        x += advance
    return x


def render(spec, width=1080, height=1080, theme=None, strict=True):
    """Draw a card from `spec` and return (image, manifest).

    spec keys:
        headline  str or list[str]  - one accent word may be marked *like this*
        note      str               - optional, one short line under the rule
        eyebrow   str               - optional, small tracked label above the headline

    `strict=True` raises Overflow rather than producing a card with clipped or colliding text.
    Setting it False is for previewing a bad layout, never for shipping one.
    """
    theme = theme or DARK
    img = Image.new("RGB", (width, height), theme.background)
    draw = ImageDraw.Draw(img)
    manifest = []

    left, top, right, bottom = theme.usable(width, height)
    column = right - left
    unit = width / 1080.0          # type scales with WIDTH; a reader's distance from the type is
    # set by how wide the frame is, never by how tall it is. Deriving sizes from the height makes
    # every face grow on a vertical card while the column stays the same, and the copy clips.

    head = spec.get("headline") or []
    if isinstance(head, str):
        head = [head]
    if not head:
        raise Overflow("headline is required; a card with no words has nothing to guarantee")
    for line in head:
        if line.count("*") not in (0, 2):
            raise SpecError(
                "headline line %r has %d asterisks; mark exactly one accent word per line, "
                "like *this*, or none" % (line, line.count("*")))

    note = (spec.get("note") or "").strip()
    eyebrow = (spec.get("eyebrow") or "").strip()

    f_note = fonts.load(theme.note_font, max(12, int(34 * unit)))
    f_eyebrow = fonts.load(theme.note_font, max(11, int(24 * unit)))

    # Decide the block's HEIGHT before drawing, so it can be placed in the band rather than hung
    # from its top edge. Top-anchored, a short block leaves the whole lower band dead and the
    # card reads as unfinished rather than as composed - empty space only looks deliberate when
    # something is deliberately placed against it.
    y = top + int(_slack(draw, spec, width, height, theme, top, bottom, column) * 0.42)
    if eyebrow:
        x = left
        for ch in eyebrow.upper():
            draw.text((x, y), ch, font=f_eyebrow, fill=theme.muted)
            x += draw.textlength(ch, font=f_eyebrow) + 6 * unit
        eb = _ink(draw, (left, y), eyebrow.upper(), f_eyebrow)
        manifest.append(Box(eyebrow, left, eb[1], x - left, eb[3] - eb[1], "eyebrow", y))
        y += int(f_eyebrow.size * 2.4)

    # Reserve what goes UNDER the headline before deciding how big the headline may be.
    rule_h = int(8 * unit) if theme.rule else 0
    reserve = (int(30 * unit) + rule_h + int(46 * unit) if note else int(10 * unit))
    reserve += (sum(f_note.getmetrics()) if note else 0)

    font_for = layout.font_pair(theme.base_font, theme.accent_font)
    base, accent_font, leading, size = layout.fit(
        draw, head, column, bottom - y - reserve, font_for,
        start=max(18, int(140 * unit)), minimum=max(12, int(28 * unit)))

    for line in head:
        runs = layout.runs_for(line, base, accent_font, theme.ink, theme.accent)
        end = _draw_runs(draw, runs, left, y, manifest, "headline")
        if strict and end > right + 1:
            raise Overflow(
                "headline line %r needs %dpx but the column is %dpx"
                % (line, end - left, column))
        y += leading

    ink_bottom = max((b.y + b.h for b in manifest if b.field == "headline"), default=y)
    y = max(y, ink_bottom + int(6 * unit))

    if theme.rule:
        y += int(24 * unit)
        draw.rectangle([left, y, left + int(130 * unit), y + rule_h], fill=theme.accent)
        y += rule_h + int(38 * unit)

    if note:
        lines = layout.wrap(draw, note, f_note, column)
        for line in lines:
            draw.text((left, y), line, font=f_note, fill=theme.muted)
            nb = _ink(draw, (left, y), line, f_note)
            manifest.append(Box(line, nb[0], nb[1], nb[2] - nb[0], nb[3] - nb[1], "note", y))
            y += int(f_note.size * 1.35)

    if strict:
        _assert_inside(manifest, left, top, right, bottom, side_slack=max(1, int(width * 0.01)))
        _assert_no_overlap(manifest)
    return img, [b.as_dict() for b in manifest]


def _slack(draw, spec, width, height, theme, top, bottom, column):
    """Unused vertical space once everything is laid out, or 0.

    Measured by running the same fitting the drawing pass will run. Doing it twice is cheap
    (nothing is rasterised) and it is the only honest way to know the height: the type size is
    chosen BY the available height, so the height of the block cannot be known until the size is,
    and the size cannot be known until the height is. Measuring once with the full band, then
    placing, resolves that without either value being guessed.
    """
    unit = width / 1080.0
    head = spec.get("headline") or []
    if isinstance(head, str):
        head = [head]
    note = (spec.get("note") or "").strip()
    eyebrow = (spec.get("eyebrow") or "").strip()

    f_note = fonts.load(theme.note_font, max(12, int(34 * unit)))
    f_eyebrow = fonts.load(theme.note_font, max(11, int(24 * unit)))

    used = int(f_eyebrow.size * 2.4) if eyebrow else 0
    rule_h = int(8 * unit) if theme.rule else 0
    reserve = (int(30 * unit) + rule_h + int(46 * unit) if note else int(10 * unit))
    reserve += (sum(f_note.getmetrics()) if note else 0)

    base, accent_font, leading, _size = layout.fit(
        draw, head, column, bottom - (top + used) - reserve,
        layout.font_pair(theme.base_font, theme.accent_font),
        start=max(18, int(140 * unit)), minimum=max(12, int(28 * unit)))
    _w, block = layout.measure(draw, head, base, accent_font, leading)

    used += block + (int(24 * unit) + rule_h + int(38 * unit) if theme.rule else 0)
    if note:
        used += len(layout.wrap(draw, note, f_note, column)) * int(f_note.size * 1.35)
    return max(0, (bottom - top) - used)


def _assert_inside(manifest, left, top, right, bottom, side_slack=1):
    """Every drawn box must sit inside the safe area.

    `side_slack` is a few pixels of allowance on the LEFT and RIGHT edges only. An italic glyph
    can lean a few pixels past the margin (its ink box starts left of where it was placed); that
    is a property of the face, not clipped copy, and the margin is far wider than the lean. The
    bottom edge, where platforms draw their own controls, keeps its 1px tolerance.
    """
    for b in manifest:
        if b.x < left - side_slack or b.x + b.w > right + side_slack or b.y + b.h > bottom + 1:
            raise Overflow(
                "%s %r is outside the safe area: box (%d,%d,%d,%d) vs (%d,%d,%d,%d)"
                % (b.field, b.text, b.x, b.y, b.x + b.w, b.y + b.h, left, top, right, bottom))


def _assert_no_overlap(manifest):
    """Two text boxes on different lines must not share pixels.

    Checked between FIELDS rather than within a line, because runs on one line sit side by side
    on the same baseline by design. The real failure is a headline's descender landing on the
    rule, or a note riding up into the line above it when the leading was tuned for other copy.
    """
    for i, a in enumerate(manifest):
        for b in manifest[i + 1:]:
            if a.line == b.line:
                continue                      # same line, side by side, by design
            if (a.x < b.x + b.w and b.x < a.x + a.w
                    and a.y < b.y + b.h and b.y < a.y + a.h):
                overlap = min(a.y + a.h, b.y + b.h) - max(a.y, b.y)
                if overlap > 2:               # a hairline of antialiasing is not a collision
                    raise Overflow("%r (%s) overlaps %r (%s) by %dpx"
                                   % (a.text, a.field, b.text, b.field, overlap))
