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
             fit="pixelContain", visible="=!item.cart", fallback=root+"hardware/nds.png"),
        caption("=item.title", 11, 59, 74, 22, 10, maxLines=2, wrap=True),
        # A missing or unreadable file leaves the icon and title underneath.
        dict(x=7.5, y=20, w=81, h=64, src="=item.box", crop="noStrip",
             fit="cover", visible="="+box),
        picture("folio-card.png", 0, 0, 96, 104),
        caption("=upper(either(item.publisher,item.developer,"+box+"?item.title:'DS GAME CARD'))",
                14, 82.6, 70.5, 10, 6.9, align="right", spacing=.65),
    ]
    if classic:
        label += [picture("classic/word.png", 22, 9.4, 31.5, 4.1),
                  picture("classic/ds.png", 58.8, 9.2, 16.3, 8),
                  caption("™", 75.3, 13.3, 4.5, 5, 4.5)]
        for y in (9.6, 14):
            label += [dict(x=54, y=y, w=4.15, h=3.8, fill="#131418", radius=.6),
                      dict(x=54.45, y=y+.45, w=3.25, h=2.9, fill="#f7f6f2", radius=.3)]
    else:
        label.append(caption("Nintendo DS", 8, 6, 80, 15, 12))
    return [
        dict(x=1.5, y=2, w=96, h=104, radius=4, fill="#12121843"),
        *label,
        picture("=item.cart", 0, 0, 96, 104, visible="=item.cart", folioFront=True),
        dict(x=0, y=0, w=96, h=104, radius=4, fill="#f7f8f94a", visible="=!sel"),
        dict(src=root+"footer-star.png", x=82, y=-5, w=21, h=21, fit="pixelContain", visible="=item.fav"),
    ]


def board_png(infrared=False):
    """Bake a 262 x 284 DS tray. The native picker draws the hopping emulator chip."""
    from PIL import ImageFont
    scale = 3
    im = Image.new("RGBA", (262*scale, 284*scale))
    d = ImageDraw.Draw(im)
    silk, mask, via = "#d8eeed", "#126452", "#bb9956"
    font = ImageFont.load_default()

    def pt(*args):
        return tuple(round(i*scale) for i in args)

    def rect(x, y, w, h, color, r=0):
        d.rounded_rectangle(pt(x, y, x+w, y+h), r*scale, fill=color)

    def line(coords, color, w=1):
        d.line(pt(*coords), color, width=max(1, round(w*scale)))

    def dot(x, y, r, color):
        d.ellipse(pt(x-r, y-r, x+r, y+r), color)

    def print_id(x, y, value, size=7):
        # Built-in font only, independent of the host font collection.
        glyph = Image.new("L", (16*len(value), 24))
        ImageDraw.Draw(glyph).text((0, 0), value, 255, font=font)
        glyph = glyph.crop(glyph.getbbox()).resize(pt(size*.78*len(value), size))
        im.paste(silk, pt(x, y), glyph)

    def ic(x, y, w, h, pins, vertical=0):
        rect(x+1, y+2, w, h, "#0d392d", 2)
        for i in range(pins):
            v = y+(i+.5)*h/pins
            rect(x-4, v-1, w+8, 2.2, "#72828a")
            rect(x-3, v-.8, w+6, .9, "#f6fbff")
        for i in range(vertical):
            u = x+(i+.5)*w/vertical
            rect(u-1, y-4, 2, h+8, "#c5cdd3")
        rect(x, y, w, h, "#080f18", 2)
        rect(x+1, y, w-2, h-2, "#444b5a", 2)
        rect(x+2, y+1.4, w-4, h-4, "#1a2130", 2)
        dot(x+5, y+5, 1.7, "#0b121a")

    def cap(x, y):
        rect(x, y, 12, 19, silk, 1)
        rect(x+1, y+1, 10, 17, mask)
        rect(x+3, y+3, 6, 13, "#b4c2cc", 1)
        rect(x+3, y+6, 6, 7, "#4a4242")
        rect(x+4, y+3, 3, 1, "white")

    # Plastic shell, edge notches and the two mounting holes.
    rect(0, 0, 261, 283, "#12171c", 9)
    rect(1, 1, 259, 279, "#565b60", 8)
    rect(2, 2, 257, 277, "#282a2f", 8)
    rect(7, 6, 248, 270, "#10161b", 6)
    rect(11, 10, 240, 262, "#087366", 5)
    rect(14, 13, 234, 255, "#306451", 4)
    for x in (11, 251):
        dot(x, 167, 13, mask)
        dot(x, 167, 10, "#161a20")
        dot(x, 167, 7, "#383b42")
    for x in (60, 201):
        dot(x, 39, 16, "#08534c")
        dot(x, 39, 12, "#14171c")
        dot(x, 40, 10, "#33363b")
        dot(x, 41, 8, "#202227")
    for r, color in [(9, silk), (7, mask), (4, via), (2, "#222324")]:
        dot(231, 28, r, color)
    # Traces to U1 and U2, plated vias and empty solder lands.
    for j in range(9):
        v = j*4
        line([151, 61+v, 179+v, 61+v, 186+v, 68+v, 186+v, 137+v, 178+v, 145+v],
             "#0d4e45", 1.5)
        for x in (23, 239):
            dot(x, 63+6*j, 1.6, via)
            dot(x, 63+6*j, .85, "#20272a")
    for j in range(22):
        for x in (33, 154):
            y = 119+3*j
            rect(x, y, 10, 2, "#d9c48b")
            line([x, y, x-3, y, x-6, y-3], "#0c4b42", .65)
    rect(44, 121, 112, 68, "#112823", 3)
    rect(43, 119, 112, 68, "#a2ceb0", 2)
    rect(44, 120, 110, 66, "#14503f", 1)
    print_id(20, 132, "U1")
    d.polygon([pt(24, 117), pt(31, 120), pt(24, 123)], fill=silk)
    # Save chip. On the IR board the top edge also carries a transceiver,
    # with the controller on the right and a metal oscillator beside it.
    print_id(36, 55, "U4")
    cap(29, 65)
    cap(29, 88)
    for x, y in ((172, 137), (172, 164), (115, 64), (81, 31)):
        cap(x, y)
    if infrared:
        rect(97, 15, 67, 42, silk, 1)
        rect(98, 16, 65, 40, mask)
        print_id(124, 18, "U5")
        for x in (108, 153):
            dot(x, 29, 9, "#111721")
        for j in range(7):
            rect(104+8*j, 44, 3, 8, "#b0b6af")
        rect(99, 27, 63, 20, "#101621", 3)
        rect(101, 30, 59, 10, "#373342", 2)
        line([103, 31, 157, 31], "#635775")
        cap(168, 30)
        rect(132, 57, 25, 48, silk)
        rect(134, 59, 21, 44, "#344442")
        rect(136, 60, 17, 40, "#bdc9d3", 2)
        rect(139, 62, 12, 36, "#606673", 2)
        print_id(215, 131, "RA1", 6)
        ic(199, 143, 24, 10, 0, 4)
    else:
        for j in range(9):
            v = j*4
            line([108, 97-v, 128, 97-v, 164, 133-v, 204+v, 133-v, 218+v*.5, 147-v], "#124b43", 1.3)
            dot(164, 133-v, 1.1, via)
        print_id(104, 28, "NTR")
        cap(146, 59)
        cap(146, 84)
    # Both diagrams keep the two slots at the reference's U4/U2 locations.
    print_id(216, 57, "U2")
    for x, y, w, h, pins, ends in [(51, 67, 52, 40, 4, 0), (184, 70, 43, 53, 11, 8)]:
        ic(x, y, w, h, pins, ends)
        rect(x, y, w, h, "#a2ceb0", 1)
        rect(x+1, y+1, w-2, h-2, "#14503f", 1)
    ic(202, 171, 16, 12, 2)
    print_id(224, 165, "U3")
    rect(11, 221, 239, 50, "#343d46", 4)
    # Seventeen fresh gold fingers. Contacts 1, 8 and 17 extend farther.
    for j, mark in enumerate(" DI F-7  IRC02-01" if infrared else " DI F-7  NTR01-01"):
        x = 18+13*j
        length = 43 if j in (0, 7, 16) else 36
        rect(x, 195, 10, 30, "#23574b", 2)
        dot(x+5, 200, 3, "#b5a16f")
        dot(x+5, 200, 1.9, "#132329")
        if mark.strip():
            print_id(x+1, 208, mark, 10)
        rect(x, 223, 10, length, "#ac752b", .6)
        rect(x+.5, 223, 8.7, length-1, "#e7b64b")
        rect(x+1, 223, 6.6, length-1.5, "#f4ce6b")
        rect(x+1, 223, 1, length-2, "#fff0a2")
        line([x+1, 246-j*.7, x+8, 244-j*.7], "#ffe18b", 3)
    d.polygon([pt(19, 209), pt(27, 209), pt(23, 217)], fill=silk)
    buf = BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()
