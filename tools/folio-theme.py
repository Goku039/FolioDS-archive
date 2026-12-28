#!/usr/bin/env python3
"""Add the Folio controls to a local DS Hardware theme pack. No network needed."""
import argparse
import wave
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from folio_card import board_png, card_face, shell_png

BASE = Path(__file__).resolve().parents[1] / "system/rootfs/usr/share/banana/themes/folio-ds.json"
COLORS = ("Blue", "Graphite", "Red", "Gold", "Lavender", "Lime")


def restyle(node):
    if isinstance(node, dict):
        if node.get("font") == "pixel":
            node["font"] = "nds"
            node["size"] = round(node["size"] * 1.14)
        for child in node.values():
            restyle(child)
    elif isinstance(node, list):
        for child in node:
            restyle(child)


def original_home(theme, original, root):
    """Use the Original DS deck with four stable DS-only destinations."""
    deck = original["screens"]["home"]["bottom"]
    if len(deck) != 19 or not deck[2].get("src", "").endswith("bottom-home-panels-overlay.png"):
        raise ValueError("Missing DS Original panel artwork")
    old = theme["screens"]["home"]["bottom"]
    result = [*deck[:2], dict(deck[2], visible="=true", opacity=1)]
    for key in ("smooth", "with"):
        result[-1].pop(key, None)

    def image(name, x, y, w, h, fit="fill"):
        return dict(x=x, y=y, w=w, h=h, src=root + name + ".png", fit=fit)

    for index, (x, y, width) in enumerate(((82, 62, 473), (82, 182, 233),
                                           (322, 182, 233), (82, 302, 473))):
        source = old[index + 1]
        icon, label = source["children"][6:8]
        cells = []
        if width == 473:
            cells.append(image("top-active-text-panel", 0, 0, 473, 114))
        def caption(t, x, y, w, h, size):
            return dict(label, text=t, x=x, y=y, w=w, h=h, size=size, spacing=0,
                        wrap=False, maxLines=1, ellipsis=True, align="center", valign="middle")

        if index == 0:
            # Retain the last three cells and the focus overlay in the classic export.
            cells += [dict(icon, x=19, y=17, w=80, h=80, fit="pixelContain",
                           src="=nds.hasResume?either(nds.resumeLabel,nds.resumeArt,nds.icon):nds.icon",
                           opacity="=nds.hasResume?1:0.28"),
                      dict(caption("=nds.hasResume?nds.resumeTitle:'There is no DS Card'", 117, 12, 350, 49, 30),
                           color="=nds.hasResume?'#242424':'#838383'"),
                      dict(caption("=nds.hasResume?'Continue':'inserted.'", 120, 60, 344, 40, 32),
                           color="=nds.hasResume?'#242424':'#838383'")]
        elif index < 3:
            cells += [dict(x=4, y=4, w=225, h=105, fill="#eeeeee"),
                      dict(x=4, y=4, w=225, h=49, fill="#fafafa")]
            if index == 1:
                cells += [caption("PICTOCHAT", 6, 16, 221, 54, 41),
                          image("topbar-wifi", 182, 63, 40, 40, "pixelContain")]
            else:
                cells += [caption("DS Download Play", 4, 4, 225, 42, 30),
                          image("hardware/nds", 44, 50, 56, 54, "pixelContain"),
                          image("hardware/nds", 135, 50, 56, 54, "pixelContain")]
                for j in range(3):
                    cells.append(dict(x=104+10*j, y=74-6*j, w=4, h=7+12*j, fill="#353535"))
        else:
            cells += [dict(x=0, y=0, w=116, h=113, children=[
                          image("hardware/cart", 17, 16, 82, 82, "pixelContain"),
                          dict(image("footer-star", 74, 6, 35, 35, "pixelContain"), visible="=nds.fav")]),
                      caption("Game Library", 120, 12, 344, 49, 40),
                      caption("=plural(nds.games,'game')", 120, 60, 344, 40, 30)]
        # Pixel corners use the saved profile colour, including on the footer.
        corners = []
        for right in (0, 1):
            for lower in (0, 1):
                for w, h in ((26, 8), (8, 26)):
                    xx, yy = right * (width + 14 - w), lower * (128 - h)
                    corners.append(dict(x=xx-2, y=yy-2, w=w+4, h=h+4, fill="#ffffff"))
                for w, h in ((26, 8), (8, 26)):
                    corners.append(dict(x=right * (width + 14 - w), y=lower * (128 - h),
                                        w=w, h=h, fill="=profileInk"))
        cells.append(dict(x=-7, y=-7, w=width+14, h=128, children=corners,
                          visible=f"=folioFocus=={index}"))
        result.append(dict(x=x, y=y, w=width, h=113, children=cells, onTap=f"do:deck:{index}"))

    # Legacy themes reserve space for arrows. The classic export omits these.
    for x, direction in ((0, "left"), (560, "right")):
        result.append(dict(x=x, y=62, w=80, h=113, onTap=direction,
                           children=[image("home-arrow-" + direction, 23 if x else 17, 26, 40, 62, "pixel")]))
    result.extend([old[5],
                   dict(old[6], children=[image("footer-ds", 74, 1.5, 50, 50, "pixel")]),
                   dict(old[7], children=[image("footer-end", 147, 15.5, 26, 28, "pixel")])])
    for i, item in enumerate(result[-3:]):
        item["onTap"] = f"do:deck:{4+i}"
        left = (7, 69, 137)[i]
        frame = []
        for x in (0, 52):
            for y in (0, 43):
                frame.extend([dict(x=x, y=y+(5 if y else 0), w=14, h=5, fill="=profileInk"),
                              dict(x=x+(9 if x else 0), y=y, w=5, h=10, fill="=profileInk")])
        item["children"] = [*item.get("children", []),
                            dict(x=left, y=2, w=66, h=53, visible=f"=folioFocus=={4+i}", children=frame)]
    return result


def cartridge_library(theme, root, classic):
    """One game cursor drives the moving rail and the fixed touch panel."""
    def rect(x, y, w, h, fill, **kw):
        return dict(x=x, y=y, w=w, h=h, fill=fill, **kw)

    def text(value, x, y, w, h, size, color="#24242a", **kw):
        return dict(x=x, y=y, w=w, h=h, text=value, font="nds", size=size,
                    align="center", valign="middle", color=color, ellipsis=True, **kw)

    def image(path, x, y, w, h, **kw):
        return dict(src=root + path + ".png", x=x, y=y, w=w, h=h, fit="pixelContain", **kw)

    def plate(x, y, w, h, **kw):
        return dict(x=x, y=y, w=w, h=h, children=[
            rect(0, 0, w, h, "#48484b"), rect(2, 2, w-4, h-4, "#aaaab0"),
            rect(2, 2, w-8, h-8, "#ffffff"), rect(6, 6, w-12, h-12, "#f5f5f6")], **kw)

    card = card_face(root, classic)
    # Ease into the lip at 42%, advance 3% while caught, then seat.
    def ease(t):
        return f"(pow({t},3)*(10+{t}*(6*{t}-15)))"
    touch = ease("min(1,launch.progress/0.42)")
    seat = ease("max(0,(launch.progress-0.62)/0.38)")
    travel = (f"=374+sel*motion*(31*{touch}+11*max(0,min(1,(launch.progress-0.42)/0.2))"
              f"+347*{seat})")
    rail = dict(x=0, y=43, w=640, h=417, source="games", direction="row", scrollMode="center",
                clip=True, itemW=292.5, itemH=417, loop="=count>=3",
                item=dict(x=146.25, y=travel, opacity="=sel?1:1-easeOut(launch.progress/0.35)",
                          ax=.5, ay=1, w=96, h=104, scale="=3.17-0.96*min(1,abs(pos))", children=card))
    bar = [rect(0, 0, 640, 60, "=accent"), rect(0, 58, 640, 2, "#424242")]
    top = [dict(use="paper"), rect(0, 0, 640, 42, "=accent"),
           text("=folioDaily?'Daily Cartridge':'Nintendo DS'", 0, 0, 225, 42, 32, "#ffffff"),
           text("=empty?'0 / 0':str(cursor+1)+' / '+str(count)", 436, 0, 194, 42, 31, "#ffffff"),
           rect(130, 442, 380, 28, "#787b83"), rect(133, 445, 374, 22, "#ffffff"),
           rect(138, 448, 364, 19, "#28292c"), rail, rect(0, 460, 640, 20, "#c2c3c7"),
           text("=empty.title", 20, 125, 600, 65, 39, visible="=empty"),
           text("=empty.hint", 35, 196, 570, 120, 29, visible="=empty", wrap=True, maxLines=3)]
    bottom = [dict(use="paper"), *bar, text("L", 0, 0, 50, 60, 35, "#ffffff", onTap="l"),
              text("R", 525, 0, 50, 60, 35, "#ffffff", onTap="r"),
              image("hardware/search", 578, 5, 50, 50, onTap="select")]
    tabs = (("All games", "nds", 132), ("Favorites", "favorites", 135),
            ("Recent", "recently-played", 110), ("Daily", "daily", 98))
    x = 50
    for name, shelf, width in tabs:
        active = "folioDaily" if shelf == "daily" else "!folioDaily && sys.id=='" + shelf + "'"
        ink = "folioDailyAvailable?'#ffffff':'#aaaaaa'" if shelf == "daily" else "'#ffffff'"
        bottom += [plate(x, 6, width-2, 48, visible="="+active),
                   text(name, x, 6, width-2, 48, 28, "="+active+"?'#222222':"+ink, onTap="do:shelf:"+shelf)]
        x += width
    panel = plate(72, 85, 496, 310, visible="=!empty")
    panel["children"].extend([
        dict(x=198, y=16, w=100, h=100, src="=either(game.marquee,game.romIcon)", fit="pixelContain", fallback=root+"hardware/nds.png"),
        text("=game.title", 18, 116, 460, 90, 44, maxLines=2, wrap=True),
        text("=either(game.publisher,game.developer,'Nintendo DS')", 24, 206, 448, 37, 30, "#535359"),
        rect(8, 245, 480, 2.5, "#aaaaaa"), rect(248, 252, 2.5, 47, "#aaaaaa"),
        text("=plural(game.plays,'play')", 10, 249, 230, 53, 31),
        text("=folioEmulator", 255, 249, 225, 53, 31)])
    for i in range(2):
        for j in range(2):
            panel["children"] += [rect(-6+i*484, -6+j*314, 25, 9, "=accent"), rect(-6+i*498, -6+j*299, 10, 24, "=accent")]
    bottom += [panel, text("No games here.", 35, 180, 570, 120, 38, visible="=empty"),
               image("home-arrow-left", 10, 193, 50, 90, onTap="left", visible="=count>1"),
               image("home-arrow-right", 580, 193, 50, 90, onTap="right", visible="=count>1"),
               rect(0, 420, 640, 60, "=accent")]
    for i, label in enumerate(["Back", "=game.fav?'Unstar':'Star'", "Options", "Play"]):
        key = "BYXA"[i]
        btn = plate(5+i*160, 426, 150, 48, visible="=!empty" if i else "=true", onTap=key.lower())
        btn["children"] += [rect(11, 9, 30, 30, "#25262b", radius=15),
                            text(key, 11, 9, 30, 30, 25, "#ffffff"), text(label, 42, 0, 100, 48, 29)]
        bottom.append(btn)
    theme["screens"]["library"] = dict(top=top, bottom=bottom)
    # Keep the Play frame identical to the shelf. The top card is already
    # above the slot, so only the lower panel dims as it starts sliding in.
    # End both fades before the last update releases the panels to the game.
    def dim(start):
        return rect(0, 0, 640, 480, "#000000", opacity=f"=smoothstep({start},0.965,launch.progress)")
    theme["screens"]["launch"] = dict(top=[*top, dim(0.875)], bottom=[*bottom, dim(0.62)])
    theme["icons"]["classic-card"] = "folio-card.png"
    theme["icons"].update({"classic-board": "folio-board.png", "classic-board-ir": "folio-board-ir.png"})
    theme["input"]["library"].update(left="prev", right="next", l="shelf:prev", r="shelf:next",
                                     swipeLeft="next", swipeRight="prev", up="prevLetter", down="nextLetter")
    theme["behavior"].update(dailyCartridge=True, scrollMs=65, wrap=True, launchMs=620, cues={"insert": 420}, fps=60)


def convert(original, color, classic=False):
    theme = json.loads(BASE.read_text(encoding="utf-8"))
    restyle(theme)
    theme["name"] = "Folio DS " + color
    for key in ("author", "fonts", "font", "accent", "colors"):
        if key in original:
            theme[key] = original[key]

    if color == "Blue":
        theme["accent"] = "#58798f"
    theme["icons"].update(original.get("icons", {}))
    theme["fonts"].update(regular=theme["fonts"]["nds"], medium=theme["fonts"]["nds"])
    root = f"DS {color} Hardware-assets/"
    theme["logo"] = root + "intro-nintendo-ds-logo.png"
    for layer in ("upper-screen", "lower-screen"):
        theme["icons"]["boot-" + layer] = root + "intro-logo-" + layer + ".png"

    for layer in ("halo", "accent"):
        theme["icons"]["boot-" + layer] = root + f"intro-logo-{color.lower()}-{layer}.png"

    # Keep the supplied clock face, status graphics, and calendar. Exclude
    # the old multi-system UI and its transition layers.
    top = original["screens"]["home"]["top"]
    if len(top) != 69 or "clock/s-" not in top[13].get("src", ""):
        raise ValueError("Expected the DS Original Hardware layout")
    top = top[:67]
    # Missing power telemetry on desktop must not appear as a flat battery.
    top[7]["visible"] = "=battery>=0"
    top[6].pop("opacity", None)
    top[8] = theme["components"]["status"]["children"][2]
    for node in top:
        if "clock/" in node.get("src", ""):
            node["src"] = (node["src"].replace("floor(mod(time,60000)/1000)", "rtc.second")
                           .replace("num(substr(clock,0,2))", "rtc.hour")
                           .replace("num(substr(clock,3,2))", "rtc.minute"))
            if "clock/s-" in node["src"]:
                node["visible"] = "=motion"

    # Calendar variables depend on one another in declaration order.
    variables = original["vars"]
    theme["vars"] = {k: variables[k] for k in (
        "dMonth", "dDay", "calendarYear", "monthName", "monthShort",
        "weekdayBaseYear", "weekdayIndex", "weekdayShort", "firstWeekday",
        "daysThisMonth", "calendarRowsVisible")}
    theme["vars"].update(dMonth="=rtc.month", dDay="=rtc.day", calendarYear="=rtc.year")
    palette = ("62849b b84b00 f31217 f386fc ff9100 f2c400 9bdf00 00c900 "
               "009c3b 00a993 00aeef 0058ed 070992 8d10ca d518dc f91b85")
    theme["vars"]["profileInk"] = "=pick(num(folioColor)," + ",".join("'#" + c + "'" for c in palette.split()) + ")"
    # Draw behind the status graphics, including the owner, time and battery.
    # Leave an unconfigured profile on its theme's original header.
    def status_foreground(node):
        if "text" in node:
            return True
        return ("src" in node and isinstance(node.get("w"), (float, int))
                and node["w"] < 640 and isinstance(node.get("y"), (float, int))
                and node["y"] < 37.5)

    first = next((i for i, node in enumerate(top[:9]) if status_foreground(node)), 8)
    band = [dict(x=0, y=0, w=640, h=37.5, fill="=profileInk")]
    band.extend(dict(x=0, y=2.5*i, w=640, h=2.5, fill="#ffffff", opacity=(12-i)*.027)
                for i in range(12))
    top.insert(first, dict(x=0, y=0, w=640, h=37.5, visible="=folioColor!=''", children=band))
    theme["screens"]["home"]["top"] = top
    theme["components"]["paper"]["children"] = original["screens"]["home"]["bottom"][:2]
    theme["screens"]["home"]["bottom"] = original_home(theme, original, root)
    theme["input"]["home"].update(a="deck:open", x="deck:resume", y="deck:favorite",
                                  l="deck:prev", r="deck:next",
                                  up="deck:up", down="deck:down", left="deck:left", right="deck:right")
    cartridge_library(theme, root, classic)
    return theme


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="DS Hardware ZIP, one or six colors")
    parser.add_argument("output", type=Path, help="New ZIP path")
    parser.add_argument("--classic-art", type=Path, help="Local 4x panels generated by preview/alpha13/export.py")
    parser.add_argument("--sounds", type=Path, help="Optional local dsi-dark-blue theme ZIP")
    parser.add_argument("--boot-sound", type=Path, help="Optional PCM WAV for the Folio startup")
    parser.add_argument("--sound-dir", type=Path, help="Optional local Folio event WAVs, overriding the theme ZIP")
    args = parser.parse_args()
    clips = {}
    if args.sounds:
        with ZipFile(args.sounds) as sounds:
            for event, name in (("scroll", "nav_blip"), ("select", "touch_continue"),
                                ("back", "settings_back"), ("boot", "app_launch")):
                clips[event] = sounds.read("dsi-dark-blue/sounds/" + name + ".wav")
    if args.sound_dir:
        if not args.sound_dir.is_dir():
            parser.error("Sound folder does not exist")
        events = "boot shutdown pen continue scroll select back confirm group collapse key color up down tick fav ready insert notify"
        for event in events.split():
            path = args.sound_dir / (event + ".wav")
            if not path.is_file():
                continue
            with wave.open(str(path), "rb") as f:
                if (f.getsampwidth() != 2 or f.getnchannels() not in (1, 2)
                        or not 8000 <= f.getframerate() <= 96000 or not 0 < f.getnframes() <= 5*f.getframerate()):
                    parser.error(f"{path} needs 16-bit mono or stereo PCM, up to five seconds")
            clips[event] = path.read_bytes()
    if args.boot_sound:
        clips["boot"] = args.boot_sound.read_bytes()
    layers = {}
    if args.classic_art:
        required = set("home word ds seal warning prompt outline language language-focus language-ok plate grid focus help".split())
        required.update(f"{kind}-{i}" for kind in ("shoulder", "foot") for i in range(2))
        required.update(f"root-{i}" for i in range(4))
        required.update(f"help-{i}" for i in range(3))
        for i, count in enumerate((3, 3, 4, 0, 5, 4, 4, 6)):
            required.add(f"badge-{i}")
            for j in range(count):
                required.add(f"child-{i}-{j}")
                if i >= 4:
                    required.add(f"help-{i}-{j}")
        for name in sorted(required, key=lambda stem: stem + ".png"):
            layer = args.classic_art / (name + ".png")
            if not layer.is_file() or not layer.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
                parser.error(f"Missing or invalid classic layer {layer}")
            layers["classic-" + name] = layer
    with ZipFile(args.source) as src:
        themes = {}
        for color in COLORS:
            stem = f"DS {color} Hardware"
            if stem + ".json" in src.namelist():
                themes[color] = convert(json.loads(src.read(stem + ".json")), color, bool(layers))
        if not themes:
            parser.error("No DS Hardware theme found")
        with ZipFile(args.output, "x", compression=ZIP_DEFLATED) as dest:
            dest.writestr("folio-card.png", shell_png())
            dest.writestr("folio-board.png", board_png())
            dest.writestr("folio-board-ir.png", board_png(True))
            art = {key: "classic/" + layer.name for key, layer in layers.items()}
            for key, layer in layers.items():
                dest.writestr(art[key], layer.read_bytes())
            for color, theme in themes.items():
                if art:
                    theme["icons"].update(art)
                    home = theme["screens"]["home"]
                    deck = home["bottom"]
                    for i, panel in enumerate(deck[3:7]):
                        cells = panel["children"]
                        if i in (1, 2):
                            panel["children"] = cells[-1:]
                        else:
                            panel["children"] = cells[-4:]
                    deck[-2]["children"] = deck[-2]["children"][-1:]
                    home["bottom"] = [dict(x=0, y=0, w=640, h=480, src=art["classic-home"], fit="fill"),
                                      *deck[3:7], *deck[-3:]]
                old = f"DS {color} Hardware-assets/"
                new = "folio-" + color.lower() + "/"
                for event, clip in clips.items():
                    path = new + "sounds/" + event + ".wav"
                    theme.setdefault("sounds", {})[event] = path
                    dest.writestr(path, clip)
                for sprite in sorted((BASE.parent / "folio-ds").glob("*.png")):
                    dest.writestr(new + "hardware/" + sprite.name, sprite.read_bytes())
                data = json.dumps(theme, ensure_ascii=False, indent=2).replace(old, new)
                data = data.replace("folio-ds/", new + "hardware/")
                dest.writestr(new[:-1] + ".json", data)
                for name in src.namelist():
                    if not name.startswith(old) or name.endswith("/"):
                        continue
                    relative = name[len(old):]
                    if any(part in {"", ".", ".."} for part in relative.split("/")) or "\\" in relative or ":" in relative:
                        raise ValueError("Invalid asset path")
                    if relative in {"launch-mascot.png", "launch-question-block.png"}:
                        continue
                    if relative.lower().endswith((".png", ".ttf")):
                        dest.writestr(new + relative, src.read(name))


if __name__ == "__main__":
    main()
