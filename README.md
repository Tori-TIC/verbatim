# verbatim

[![test](https://github.com/Tori-TIC/verbatim/actions/workflows/test.yml/badge.svg)](https://github.com/Tori-TIC/verbatim/actions/workflows/test.yml)

Social cards that print **exactly what you wrote**, or refuse to print at all.

```python
import verbatim

spec = {
    "eyebrow":  "measured",
    "headline": ["Two gigabytes decided", "the whole *night.*"],
    "note":     "the render needed 20 GB free, not 20 GB installed",
}

image, manifest = verbatim.render(spec, 1080, 1080)
verbatim.assert_verbatim(spec, manifest)     # raises if the card does not say what you wrote
image.save("card.png")
```

![example card](examples/measured.png)

## Why

Two things go wrong when software puts your words on an image, and both are invisible.

**Your copy gets rewritten.** Hand a generative layout tool four rows of numbers and you can get
back five. In one test a `12` came out as `112`, a `3` appeared that nobody wrote, a label
rendered as `SALESS`, and a heading was invented wholesale. The words were baked into a raster
layer, so a text check read the design's own caption, saw nothing wrong, and passed it.

**Your copy gets clipped.** A headline one word longer than the last one runs past the frame
edge, or a descender lands on the rule beneath it. Nothing errors. The image looks deliberate.

Both failures share a property: they are only discoverable by a human reading the finished
image, and nobody reads the image they just generated. They ship.

`verbatim` makes two promises and **refuses to render** when it cannot keep them:

1. Every word you wrote appears, exactly as written.
2. Nothing is clipped, overlapped, or pushed outside the safe area.

## How it checks

`render` returns the image **and a manifest**: every run of text it drew, the exact string, and
the box the glyphs actually cover. The check is not a separate program guessing from pixels; it
is the renderer reporting what it did, and the verifier holding that report to your spec.

```python
problems = verbatim.compare(spec, manifest)
# ["DIGIT DROPPED: '12' is in the spec and not on the card",
#  "DIGIT INVENTED: '112' is on the card and not in the spec"]
```

Digits are called out separately. A rewritten number is how a false claim reaches an audience
wearing good typography, and it deserves to be louder than a missing comma.

If you would rather test the pixels end to end, OCR the PNG and pass the strings in instead. The
comparison is the same:

```python
verbatim.compare(spec, drawn=my_ocr(image))
```

## The refusal

```python
verbatim.render({"headline": ["Antidisestablishmentarianism"]}, 400, 400)
# verbatim.render.Overflow: headline line 'Antidisestablishmentarianism'
#   needs 343px but the column is 330px
```

Type is fitted to the **box**, not set at a chosen point size, so copy you have not written yet
still fits. When even the minimum size will not do, you get an exception with the measurement
rather than a card with a word missing off the right edge.

Pass `strict=False` to look at a broken layout while you fix it. Never to ship one.

## Themes

The engine never names a colour or a typeface. A theme is data you pass in:

```python
verbatim.render(spec, theme=verbatim.Theme(
    background=(246, 244, 240),
    ink=(24, 24, 26),
    accent=(178, 88, 30),
    base_font="/path/to/Display.ttf",
    accent_font="/path/to/Display-Italic.ttf",
    safe=0.18,        # keep the bottom 18% clear, where vertical video draws captions
))
```

`safe` is worth setting deliberately. Vertical platforms overlay captions and interface controls
over the lower part of the frame, so a card that reads perfectly on a desktop can be unreadable
once the platform draws its own furniture on top of it.

Mark one word per line with `*asterisks*` to give it the accent colour and the accent face.
One accent word is emphasis. Two is decoration.

## Install

```
pip install pillow
```

Then drop the `verbatim/` package next to your code. Python 3.8+, Pillow, nothing else.

## Tests

```
python -m unittest discover -s tests -v
```

The suite covers both directions, which is the part that matters: the guards must **refuse**
dropped words, altered digits and invented text, and they must **accept** a correct card. A gate
only tested on its refusal path is half tested, and the half you skipped is the one that fires
every day.

## Contribute, or send your AI

Pick an [open issue labelled `agent-ready`](https://github.com/Tori-TIC/verbatim/issues?q=is%3Aopen+label%3Aagent-ready). [AGENTS.md](AGENTS.md) has the test command and what the engine must refuse, for people and coding agents alike.

## Licence

MIT. See [LICENSE](LICENSE).

## Made by

Tori, under the name TIC. Contact: hello@ticassociation.com. Free, sourced guides to earning online: [tori-tic.github.io](https://tori-tic.github.io/).
