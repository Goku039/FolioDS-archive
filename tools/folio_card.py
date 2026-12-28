"""Folio's DS card face. Bake plastic and paper once, never per game or frame."""
from io import BytesIO
from random import Random

from PIL import Image, ImageDraw


def shell_png():
    # 96 x 104 theme units. The label has a diagonal at bottom left.
    # The moulding around it has rounded corners and a seam on the right.
    scale = 6
    im = Image.new("RGBA", (96*scale, 104*scale))
    d = ImageDraw.Draw(im)

    def points(coords):
        return tuple(round(v*scale) for v in coords)

    def face(bounds, radius, color):
        d.rounded_rectangle(points(bounds), round(radius*scale), color)

    def polygon(coords, color):
        d.polygon(points(coords), color)

    face((0, 0, 95.9, 103.9), 3.8, "#101115")
    face((.55, .55, 95.4, 102.7), 3.35, "#55565a")
    face((.9, .9, 95.35, 102.35), 3, "#232529")
    face((1, 1, 94.9, 101.8), 3.1, "#44454a")
    face((1.45, 1.5, 94.7, 101.7), 2.85, "#333539")
    for y in range(11, 604):
        if y < 26 or y > 586:
            continue
        v = round(55-7*y/604)
        d.line((11, y, 566, y), (v, v+2, v+6))
    # A very fine mould texture, deterministic across builds.
    grain = Random(35)
    for _ in range(35000):
        x, y = grain.randrange(12, 566), grain.randrange(18, 601)
        if 35 < x < 539 and 28 < y < 567:
            continue
        v = grain.randrange(43, 63)
        d.point((x, y), (v, v+2, v+5))
    face((94.15, 87.5, 96, 97.8), .55, "#131519")
    face((95.25, 88.5, 96, 97), .35, "#77787b")
    face((93.9, 97.3, 94.8, 102.8), .2, "#17181b")
    polygon((42, 96.7, 54, 96.7, 48, 101.3), "#525458")
    polygon((42, 96.1, 54, 96.1, 48, 100.6), "#212327")
    polygon((43, 96.6, 53, 96.6, 48, 100.4), "#2a2b2e")
    # Recess and sticker. The transparent window lets the native renderer
    # place either a cover or the ROM's icon under the lip of the paper.
    for inset, color in [(0, "#55565a"), (.38, "#141519"), (1.5, "#f7f6f2")]:
        x, y = 6.7+inset, 4.6+inset
        b = 94.6-inset
        face((x, y, 96-x, b), 3.4-inset, color)
        polygon((x-.1, b-6, x+6, b+.1, x-.1, b+.1), "#16171a" if inset else "#333539")
    polygon((6.4, 87, 14, 94.8, 6.4, 94.8), "#313337")
    polygon((8.2, 21, 31, 21.6, 33, 20.8, 60, 20.8, 62, 21.6, 87.8, 21,
             87.8, 82.5, 8.2, 82.5), (0, 0, 0, 0))
    buf = BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def card_face(root, classic):
    """Use front scans as-is, including the original print and region code."""
    def picture(src, x, y, w, h, **props):
        return dict(src=src, x=x, y=y, w=w, h=h, fit="fill", **props)

    def caption(value, x, y, w, h, size, align="center", **props):
        return dict(text=value, x=x, y=y, w=w, h=h, size=size, font="nds",
                    color="#212328", align=align, valign="middle", ellipsis=True, **props)

    # Banana's label directory holds title screens, often both DS screens
    # stacked. Its cover can also be a cached copy of the banner icon.
    box = "(!item.cart && item.box && item.box!=item.marquee && !contains(item.box,'/cache/icons/'))"
    label = [
        dict(x=7.5, y=20, w=81, h=64, fill="=lighten(accent,0.8)"),
        dict(x=31, y=25, w=34, h=34, src="=either(item.marquee,item.romIcon)",
             fit="pixelContain", fallback=root+"hardware/nds.png"),
        caption("=item.title", 11, 59, 74, 22, 10, maxLines=2, wrap=True),
        # A missing or unreadable file leaves the icon and title underneath.
        dict(x=7.5, y=20, w=81, h=64, src="=item.box", crop="noStrip",
             fit="cover", visible="="+box),
        picture("folio-card.png", 0, 0, 96, 104),
        caption("=upper(either(item.publisher,item.developer,"+box+"?item.title:'DS GAME CARD'))",
                14, 82.6, 70.5, 10, 6.9, align="right", spacing=.65),
    ]
    if classic:
        label += [picture("classic/word.png", 18.5, 11.1, 35, 5.1),
                  picture("classic/ds.png", 58.8, 9.2, 18, 8.8),
                  caption("™", 76.6, 13.5, 4.5, 5, 4.5)]
        for y in (9.6, 14):
            label += [dict(x=54, y=y, w=4.15, h=3.8, fill="#131418", radius=.6),
                      dict(x=54.45, y=y+.45, w=3.25, h=2.9, fill="#f7f6f2", radius=.3)]
    else:
        label.append(caption("Nintendo DS", 8, 6, 80, 15, 12))
    return [
        dict(x=1.5, y=2, w=96, h=104, radius=4, fill="#12121843"),
        *label,
        picture("=item.cart", 0, 0, 96, 104, visible="=item.cart"),
        dict(x=0, y=0, w=96, h=104, radius=4, fill="#f7f8f94a", visible="=!sel"),
        dict(src=root+"footer-star.png", x=82, y=-5, w=21, h=21, fit="pixelContain", visible="=item.fav"),
    ]
