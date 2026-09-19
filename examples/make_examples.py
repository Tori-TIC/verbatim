"""Render the images the README shows. Run from the repo root: python examples/make_examples.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import verbatim  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

CARDS = [
    ("measured", verbatim.DARK, {
        "eyebrow": "measured",
        "headline": ["Two gigabytes decided", "the whole *night.*"],
        "note": "the render needed 20 GB free, not 20 GB installed"}),
    ("light", verbatim.LIGHT, {
        "eyebrow": "field note",
        "headline": ["Write the prompt", "above the *answer.*"],
        "note": "a note you cannot reproduce is a rumour"}),
    ("vertical", verbatim.Theme(safe=0.18), {
        "headline": ["Nothing was", "*billed.*"],
        "note": "the whole run cost nothing"}),
]

for name, theme, spec in CARDS:
    w, h = (1080, 1920) if name == "vertical" else (1080, 1080)
    image, manifest = verbatim.render(spec, w, h, theme=theme)
    verbatim.assert_verbatim(spec, manifest)      # the example proves its own promise
    image.save(os.path.join(HERE, name + ".png"))
    print("%-10s %dx%d  %d runs  verbatim" % (name, w, h, len(manifest)))
