"""Derive the small-screen face from the bundled Vazirmatn using fonttools."""
from pathlib import Path

from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont


DOTS = {
    "arabic_dot": ((96, 102),),
    "arabic_2dots": ((72, 102), (443, 102)),
    "arabic_3dots": ((60, 66), (255, 418), (450, 66)),
    "arabic_3dots_a": ((60, 134), (255, -218), (450, 134)),
}


def outline(polygons):
    pen = TTGlyphPen(None)
    for first, *corners in polygons:
        pen.moveTo(first)
        for point in corners:
            pen.lineTo(point)
        pen.closePath()
    return pen.glyph()


def derive(source, destination):
    font = TTFont(source, recalcTimestamp=False)
    glyphs = font["glyf"]
    for name, centers in DOTS.items():
        # Square dots survive quantization at 11–14 pixels. Their separation
        # is deliberately larger than the width of a single dot.
        half = 105 if len(centers) == 1 else 93
        glyphs[name] = outline([[(x-half, y-half), (x-half, y+half),
                                (x+half, y+half), (x+half, y-half)] for x, y in centers])
    # Widen the gap below the extra oblique stroke and give the stroke enough
    # weight to show up when a scanline passes through its edge.
    glyphs["arabic_gaf_bar"] = outline([[(-44, 1686), (-44, 1856),
                                        (698, 2158), (698, 1988)]])
    for name in glyphs.keys():
        glyph = glyphs[name]
        if glyph.isComposite():
            for part in glyph.components:
                if part.glyphName in DOTS:
                    part.y += 52 if part.y >= 0 else -52
    names = font["name"]
    for tag in (1, 2, 3, 4, 6, 16, 17):
        names.removeNames(nameID=tag)
    for tag, value in ((1, "Persian Screen"), (2, "Regular"), (3, "PersianScreen-Regular-1"),
                       (4, "Persian Screen Regular"), (6, "PersianScreen-Regular")):
        names.setName(value, tag, 3, 1, 0x409)
    font.save(destination)


if __name__ == "__main__":
    assets = Path(__file__).resolve().parents[1] / "assets/font"
    derive(assets / "Vazirmatn-Medium.ttf", assets / "PersianScreen-Regular.ttf")
