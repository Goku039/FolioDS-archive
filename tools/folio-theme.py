#!/usr/bin/env python3
"""Add the Folio controls to a local DS Hardware theme pack. No network needed."""
import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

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
        if index == 0:
            cells += [dict(icon, x=19, y=17, w=80, h=80, fit="pixelContain"),
                      dict(label, x=124, y=32, w=335, h=50, size=42, spacing=0.45)]
        elif index < 3:
            cells += [dict(icon, x=13, y=24, w=64, h=64, fit="pixelContain"),
                      dict(label, x=88, y=36, w=135, h=40, size=31, spacing=0.45)]
        else:
            # Reuse both labels so a fresh card still shows the library count.
            cells += [image("icons/cartopenicon", 42, 28, 38, 58, "contain"),
                      dict(label, x=124, y=17, w=335, h=27, size=24, spacing=0.45),
                      dict(source["children"][8], x=124, y=43, w=335, h=47, size=36,
                           maxLines=1, wrap=False, ellipsis=True, spacing=0.45)]
        # Crop the original four focus corners without stretching their pixels.
        corners = []
        for right in (0, 1):
            for lower in (0, 1):
                corners.append(dict(x=right * (width + 14 - 36), y=lower * 92,
                                    w=36, h=36, clip=True,
                                    children=[image("select-0", -451*right, -92*lower, 487, 128, "pixel")]))
        cells.append(dict(x=-7, y=-7, w=width+14, h=128, children=corners,
                          visible=f"=folioFocus=={index}"))
        result.append(dict(x=x, y=y, w=width, h=113, children=cells, onTap=source["onTap"]))

    # The arrows select the adjacent shortcut. A opens the selection.
    for x, direction in ((0, "left"), (560, "right")):
        result.append(dict(x=x, y=62, w=80, h=113, onTap=direction,
                           children=[image("home-arrow-" + direction, 23 if x else 17, 26, 40, 62, "pixel")]))
    result.extend([old[5],
                   dict(old[6], children=[image("footer-ds", 74, 1.5, 50, 50, "pixel")]),
                   dict(old[7], children=[image("footer-end", 147, 15.5, 26, 28, "pixel")])])
    return result


def convert(original, color):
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
    theme["screens"]["home"]["top"] = top
    theme["components"]["paper"]["children"] = original["screens"]["home"]["bottom"][:2]
    theme["screens"]["home"]["bottom"] = original_home(theme, original, root)
    launch = original["screens"]["launch"]["bottom"][-1]
    theme["screens"]["launch"]["bottom"] = [{"use": "paper"}, launch]
    for key in ("launchMs", "cues"):
        theme["behavior"][key] = original["behavior"][key]
    return theme


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="DS Hardware ZIP, one or six colors")
    parser.add_argument("output", type=Path, help="New ZIP path")
    parser.add_argument("--sounds", type=Path, help="Optional local dsi-dark-blue theme ZIP")
    parser.add_argument("--boot-sound", type=Path, help="Optional PCM WAV for the Folio startup")
    args = parser.parse_args()
    clips = {}
    if args.sounds:
        with ZipFile(args.sounds) as sounds:
            for event, name in (("scroll", "nav_blip"), ("select", "touch_continue"),
                                ("back", "settings_back"), ("boot", "app_launch")):
                clips[event] = sounds.read("dsi-dark-blue/sounds/" + name + ".wav")
    if args.boot_sound:
        clips["boot"] = args.boot_sound.read_bytes()
    with ZipFile(args.source) as src:
        themes = {}
        for color in COLORS:
            stem = f"DS {color} Hardware"
            if stem + ".json" in src.namelist():
                themes[color] = convert(json.loads(src.read(stem + ".json")), color)
        if not themes:
            parser.error("No DS Hardware theme found")
        with ZipFile(args.output, "x", compression=ZIP_DEFLATED) as dest:
            for color, theme in themes.items():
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
                    if relative.lower().endswith((".png", ".ttf")):
                        dest.writestr(new + relative, src.read(name))


if __name__ == "__main__":
    main()
