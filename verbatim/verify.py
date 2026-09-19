"""Hold a rendered card to the words it was given.

`render` returns a manifest: every run of text it drew, the exact string, and where. This module
compares that manifest to the spec and reports any difference. It is the half of the library that
earns the name - anyone can draw text, the promise is that what came out is what went in.

What it catches, each of which has actually happened in a real pipeline:

  dropped     a word or a whole line silently missing, usually the payoff of the sentence
  altered     a character changed - the case that matters most is a DIGIT, because a rewritten
              number is how a false claim reaches an audience wearing good typography
  added       text nobody wrote: generated headings, invented subtitles, stray punctuation

It deliberately does NOT read pixels. Reading back the image would test the font renderer, and
the font renderer is not the thing that lies. The thing that lies is the layer between the words
an author wrote and the words a tool decided to draw, and that is exactly what the manifest
records. If you want a true end-to-end check, OCR the PNG and pass the result to `compare` as
`drawn` - the comparison is the same.
"""
import re
import unicodedata


def _normalise(text):
    """Collapse the differences that are not lies.

    Whitespace and line breaks are layout decisions - a wrap is not a rewrite. Unicode is
    normalised so a composed and a decomposed accent compare equal. Nothing else is touched: case
    is significant, punctuation is significant, and a digit is very significant.
    """
    text = unicodedata.normalize("NFC", text)
    return re.sub(r"\s+", " ", text).strip()


def expected_from(spec, marker="*"):
    """The words the author wrote, in READING order, markers removed.

    Reading order, not spec-dictionary order: the card draws eyebrow, then headline, then note,
    and comparing against a different order reports every correct card as "reordered". A verifier
    that cries wolf on good output gets switched off, and then it catches nothing at all.
    """
    out = []
    if spec.get("eyebrow"):
        out.append(str(spec["eyebrow"]))
    head = spec.get("headline") or []
    if isinstance(head, str):
        head = [head]
    for line in head:
        out.append(line.replace(marker, ""))
    if spec.get("note"):
        out.append(str(spec["note"]))
    return [_normalise(t) for t in out if _normalise(t)]


def compare(spec, manifest=None, drawn=None, marker="*"):
    """Return a list of problems; empty means the card says exactly what the spec says.

    Pass `manifest` from `render`, or `drawn` as a list of strings from OCR. Comparison is done
    on the CONCATENATION per field rather than run by run, because a line split across two runs
    by an accent marker is one sentence to a reader and must be treated as one here.
    """
    if drawn is None:
        if manifest is None:
            raise ValueError("pass either manifest= from render() or drawn= from OCR")
        # Group by field AND by line. Runs on one line are joined TIGHT, because a line split by
        # an accent marker already carries its own spacing ("Nothing " + "billed"); inserting a
        # space there would invent one. Lines are joined with a space, because a line break is a
        # word boundary. Getting this backwards made the verifier report "decidedthe" as an
        # invented word on its own first test - a false accusation is as bad as a missed one.
        lines = {}
        for box in manifest:
            lines.setdefault((box["field"], box.get("line", box["y"])), []).append(
                (box["x"], box["text"]))
        order = {"eyebrow": 0, "headline": 1, "note": 2}
        drawn = []
        for (field, _row), runs in sorted(lines.items(),
                                          key=lambda kv: (order.get(kv[0][0], 9), kv[0][1])):
            drawn.append("".join(text for _x, text in sorted(runs)))

    want = " ".join(expected_from(spec, marker))
    got = _normalise(" ".join(drawn))
    problems = []

    if want == got:
        return problems

    want_words = want.split()
    got_words = got.split()

    missing = _multiset_difference(want_words, got_words)
    extra = _multiset_difference(got_words, want_words)

    for word in missing:
        kind = "DIGIT DROPPED" if any(c.isdigit() for c in word) else "dropped"
        problems.append("%s: %r is in the spec and not on the card" % (kind, word))
    for word in extra:
        kind = "DIGIT INVENTED" if any(c.isdigit() for c in word) else "added"
        problems.append("%s: %r is on the card and not in the spec" % (kind, word))
    if not problems:
        problems.append("reordered: same words, different order\n  spec: %s\n  card: %s"
                        % (want, got))
    return problems


def _multiset_difference(a, b):
    """Words in `a` that `b` does not account for, counting duplicates."""
    remaining = list(b)
    out = []
    for word in a:
        if word in remaining:
            remaining.remove(word)
        else:
            out.append(word)
    return out


def assert_verbatim(spec, manifest=None, drawn=None, marker="*"):
    """Raise with every problem listed, or return silently. For use in a test or a CI step."""
    problems = compare(spec, manifest=manifest, drawn=drawn, marker=marker)
    if problems:
        raise AssertionError("the card does not say what the spec says:\n  - "
                             + "\n  - ".join(problems))
