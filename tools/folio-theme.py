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
    bottom = theme["screens"]["home"]["bottom"]
    # Match the pack's original cartridge, settings and end glyphs.
    for panel, old, new in ((4, "cart", "icons/cartopenicon"), (6, "gear", "footer-ds"), (7, "recent", "footer-end")):
        node = next(n for n in bottom[panel]["children"] if n.get("src") == f"folio-ds/{old}.png")
        node.update(src=root + new + ".png", fit="contain")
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
