"""Exercise the Folio deck with a local generated theme and disposable state."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


def test():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("root", type=Path, help="extracted system root with usr/share/banana")
    parser.add_argument("theme", type=Path, help="generated folio-blue.json")
    args = parser.parse_args()
    share = args.root / "usr/share/banana"
    with tempfile.TemporaryDirectory(prefix="folio-deck-") as tmp:
        t = Path(tmp)
        (t / "data").mkdir()
        (t / "roms/nds").mkdir(parents=True)
        for name in ("Alpine", "Breeze", "Castle"):
            (t / "roms/nds" / (name + ".nds")).write_bytes(bytes(4096))
        env = dict(os.environ, BANANA_DS_ROOT=tmp, BANANA_ROOT=tmp, BANANA_RUN=tmp)
        def run(script):
            command = [args.binary.resolve(), "--headless", str(t / "view-"), "--size", "1024x768",
                       "--assets", share / "rnds", "--banana", share / "banana",
                       "--systems", args.root / "etc/banana/systems.conf", "--roms", t / "roms",
                       "--data", t / "data", "--theme", args.theme.resolve(), "--script", script]
            result = subprocess.run(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, timeout=120)
            assert result.returncode == 0, result.stdout
            return result.stdout
        def picture(name, screen="bot"):
            return (t / f"view-{name}-{screen}.png").read_bytes()
        classic = "classic-grid" in json.loads(args.theme.read_text()).get("icons", {})
        if classic:
            # A Settings snapshot must draw the active page. Its clock uses
            # Home textures even if no Home frame has been captured yet.
            original_env = env
            env = dict(env, BANANA_FAKE_NOW="1767225600", TZ="UTC")
            run("wait 600;press start;shot coldSettings")
            run("wait 600;shot warm;press start;snap entering;shot warmSettings")
            env = original_env
            assert picture("warm") != picture("entering") == picture("warmSettings")
            for panel in ("top","bot"):
                assert picture("coldSettings",panel) == picture("warmSettings",panel), panel
            print("PASS active Settings snapshot and cold clock assets")
            run("splash start 0; splash logo 2200; splash prompt 2850; "
                "wait 500; shot loaded; press start; shot ds; press a; shot options; "
                "press b; touch 1 139 352; shot tapped; press b; press r; shot folio; "
                "press l; shot backds; press b; setup; shot languages; touch 1 440 110; shot moved; "
                "press left; shot returned; setupat color; shot color; "
                "touch 1 100 200; shot selected")
            assert picture("start","top") != picture("logo","top") == picture("prompt","top")
            assert len({picture(n) for n in ("start","logo","prompt")}) == 3
            assert picture("ds") == picture("backds") != picture("folio")
            assert picture("options") == picture("tapped") != picture("ds")
            assert picture("languages") == picture("returned") != picture("moved")
            assert picture("color") != picture("selected")
            print("PASS classic startup, DS tabs, submenu taps, language and palette")
            # Visually verify the three different corners, blocked moves and B.
            run("press start; shot root; press up; shot blocked; press a; shot languageTile; "
                "press right; shot screens; press up; shot stillScreens; press left; shot returnLanguage; "
                "press up; shot startup; press right; shot stillStartup; press down; shot again; "
                "press b; shot rootAgain; press b")
            assert picture("root") == picture("blocked") == picture("rootAgain")
            assert picture("languageTile") == picture("returnLanguage") == picture("again")
            assert picture("screens") == picture("stillScreens")
            assert picture("startup") == picture("stillStartup")
            assert len({picture(k) for k in ("languageTile","screens","startup")}) == 3
            run("press start; press right; press right; press a; shot nameTile; press up; shot colourTile; "
                "press down; shot nameAgain; press left; shot birthday; press right; press right; shot message")
            assert picture("nameTile") == picture("nameAgain")
            assert len({picture(k) for k in ("nameTile","colourTile","birthday","message")}) == 4
            print("PASS spatial controls in Options and User")
            run("row Nintendo DS nds_emulator; shot grid; press a; shot saved; press right; "
                "shot draft; press b; shot canceled; press a; shot unchanged; press b; "
                "press y; shot help; press b; press r; shot next; press l; shot previous; "
                "row System language; press a; shot language; touch 1 440 110; shot alternate; "
                "press b; setupat date; shot date; touch 1 100 111; shot later; press b; "
                "setupat time; shot time; press start; setupstate")
            assert picture("grid") == picture("canceled") == picture("previous") != picture("next")
            assert picture("saved") == picture("unchanged") != picture("draft")
            assert picture("help","top") != picture("grid","top")
            assert picture("language") != picture("alternate")
            assert len({picture(k) for k in ("date", "later", "time")}) == 3
            print("PASS draft cancel, full help, page turns, language touch and clock editors")
        if classic:
            checkpoint = t / "data/setup-step"
            temporary = t / "data/setup-step.new"
            run("setupat color; setupstate")
            assert checkpoint.read_text() == "color boot\n" and not temporary.exists()
            temporary.mkdir()  # Fail opening the next temporary file even as root.
            run("setupat date; setupstate")
            assert checkpoint.read_text() == "color boot\n"
            temporary.rmdir()
            run("setupat date; setupstate")
            assert checkpoint.read_text() == "date boot\n" and not temporary.exists()
            print("PASS setup checkpoint, failed replacement and retry")
        if classic:
            subprocess.run([os.sys.executable, Path(__file__).with_name("test-first-run.py"),
                            args.binary.resolve(), args.root.resolve(), args.theme.resolve(), t/"first"], check=True)
        else:
            output = run("setup; setupstate; press start; setupstate; press start; setupstate; "
                         "press right; press a; setupstate; press up; press right; press up; press a; "
                         "setupstate; press start; setupstate; press start; setupstate; press start; "
                         "setupstate; press start; setupstate; press a; setupneeded")
            steps = re.findall(r"setupstate: slide=(\w+)", output)
            assert steps == ["language","name","color"] + ["birthday","wifi","timezone","retroachievements","boxart","done"], output
            assert "setupneeded: 0" in output and not (t / "data/setup-step").exists()
            prefs = (t / "data/settings.conf").read_text().splitlines()
            assert {"folio_color = 1", "folio_day = 2", "folio_month = 2"}.issubset(prefs)
            run("setupat birthday; press up; press b; press start; press start; setupstate")
            assert "folio_month = 2" in (t / "data/settings.conf").read_text().splitlines()
            print("PASS offline setup, local profile, restart checkpoint and cancel")
        # Empty DS Card, even with installed games. A press after a blocked X
        # should still be navigating Home. All data lives under tmp.
        output = run("wait 500; shot idle; press x; shot afterX; touch 1 310 105; shot afterTap; "
                     "press y; shot pinned; press r; shot adjacent; press l; shot same")
        assert "press x: unused" in output and "touch 310 105: unused" in output, output
        assert picture("idle") == picture("afterX") == picture("afterTap") != picture("pinned")
        assert picture("pinned") == picture("same") != picture("adjacent")
        pins = t / "data/favorite-systems.txt"
        assert pins.read_text().splitlines() == ["nds"]
        assert not (t/"data/favorites.txt").exists() or not (t/"data/favorites.txt").read_text().strip()
        run("press y; shot unpinned; press down; shot gamesTile; press down; press a; shot fromFooter")
        assert not pins.read_text().strip() and picture("unpinned") == picture("idle")
        if classic:
            assert picture("fromFooter") == picture("root")
        print("PASS disabled card, system star, shoulders, Settings footer")
        result = run("wait 500; shot start; touch 1 320 350; wait 400; shot current; press y; shot starred; "
                     "press r; wait 400; shot favorites; press y; shot empty; press l; press y; press r; "
                     "wait 400; shot restored; press l; press right; press x")
        assert "game page title: Breeze" in result, result
        assert picture("current","top") != picture("starred","top")
        assert picture("favorites") == picture("restored") != picture("empty")
        assert "Alpine.nds" in (t / "data/favorites.txt").read_text()
        print("PASS Home touch, single step, adding and removing the last favorite, X options")
        result = run("wait 500; shot loading; shot home; press start; shot settings; press r; press a; shot games; "
                     "press b; press l; press b; shot back; touch 1 164 230; shot rooms; press a; "
                     "shot clean; touchdown 1 88 155; touchmove 1 443 285; touchup 1 450 301; shot ink; "
                     "press a; shot sent; press b; press b; shot appHome; touch 1 468 238; shot update; press b; press left; shot exit")
        assert "touch: key picto" in result and "touch: key download" in result, result
        assert picture("home") == picture("back")
        assert picture("clean") == picture("sent") != picture("ink")
        assert picture("clean","top") != picture("sent","top")
        assert picture("exit") == picture("back") and picture("update") != picture("back")
        print("PASS Settings return, stylus strokes, local post, updater entry and exit")
        if classic:
            clock = "wait 800; press start; press right; press a; press a; "
            run(clock + "press up; press b")
            conf = t / "data/settings.conf"
            assert not conf.exists() or "folio_alarm" not in conf.read_text()
            run(clock + "press up; press right; press up; touch 1 460 30; press a")
            assert "folio_alarm = 1@08:01" in conf.read_text().splitlines()
            run(clock + "press down; press b")
            assert "folio_alarm = 1@08:01" in conf.read_text().splitlines()
            run(clock + "press x; press a")
            assert "folio_alarm = 0@08:01" in conf.read_text().splitlines()
            msg = "wait 800; press start; touch 1 378 348; touch 1 507 233; press down; "
            profile = t / "data/folio-profile.conf"
            run(msg + "press x; press a; press select")
            assert not profile.exists()
            run(msg + "press x; press a; press right; press a; press start")
            assert profile.read_text().strip() == "message = |Qw|"
            run(msg + "press b; press select")
            assert profile.read_text().strip() == "message = |Qw|"
            run(msg + "press a; "*30 + "press start")
            assert profile.read_text().strip() == "message = |Qw" + "q"*24 + "|"
            run(msg + "press b; "*26 + "press start")
            assert profile.read_text().strip() == "message = ||"
            print("PASS alarm touch and buttons, message cancel, reload, limit and clear")
            # Use two disposable cards and a deterministic scan. Never connect to a real AP.
            (t / "card2/roms").mkdir(parents=True)
            wifi = t / "wifi"
            wifi.write_text("#!/bin/sh\n[ \"$1\" = scan ] || exit 0\n"
                            "printf '02:00:00:00:00:01\\t2437\\t-39\\t[WPA2-PSK-CCMP][ESS]\\tTest Wi-Fi\\n'\n")
            wifi.chmod(0o700)
            env.update(BANANA_WIFI=str(wifi), BANANA_SD2=str(t / "card2"))
            (t / "data/settings.conf").write_text("wifi = on\n")
            info = run("wait 500; row Network network; press a; wait 350; shot scan; "
                       "press a; shot blank; press a; shot first; press b; press right; press a; shot second; "
                       "press b; press b; press b; row Recovery folio_check; shot recovery; "
                       "press r; shot power; press l; shot restored; row System folio_files; shot system; "
                       "press a; shot cards; press a; shot directory; press x; shot actions; "
                       "press b; press b; press b; shot systemback")
            assert picture("scan") != picture("blank") != picture("first") != picture("second"), info
            assert picture("first","top") == picture("second","top")
            assert picture("recovery") == picture("restored") != picture("power")
            assert len({picture(k) for k in ("cards","directory","actions")}) == 3, info
            assert "files: actions for" in info, info
            assert picture("system") == picture("systemback"), info
            config = t / "data/wifi.conf"
            config.write_text('network={\n ssid="Test Wi-Fi"\n}\n')
            run("row Network network; press a; wait 350; press y; press b")
            assert "Test Wi-Fi" in config.read_text()
            run("row Network network; press a; wait 350; press y; press y")
            assert "Test Wi-Fi" not in config.read_text()
            print("PASS offline scan, private keyboard, recovery paging and Files navigation")

        # Launch the SECOND game, exercising the play-time threshold and cold
        # restart so an accidental game-zero fallback cannot pass this test.
        launch = "launchpath " + str(t/"roms/nds/Breeze.nds") + "; gameend "
        result = run(launch + "4")
        assert re.search(r"launch \d+: .*Breeze\.nds", result), result
        assert "press x: unused" in run("press x")
        result = run(launch + "15")
        assert "Breeze.nds" in result, result
        for action in ("press x", "touch 1 310 105"):
            result = run("wait 500; shot played; " + action + "; wait 5000; shot launched")
            assert re.search(r"launch \d+: .*Breeze\.nds", result), result
        (t/"roms/nds/Breeze.nds").unlink()
        result = run("wait 500; shot removed; press x; touch 1 310 105; wait 5000; shot checked")
        assert "press x: unused" in result and "touch 310 105: unused" in result, result
        assert not re.search(r"launch \d+:", result), result
        result = run("splash reference 2200; outro clear 180; outro return 440; outro settled 820; "
                     "outro dim 1260; outro black 1440; outro late 2000")
        assert "outro cue" not in result
        # A settled shutdown mark must match the actual boot mark, pixel for pixel.
        if classic:
            assert picture("settled","top") == picture("reference","top")
            assert picture("settled") != picture("reference")  # no health text or prompt
        assert picture("clear","top") == picture("clear")
        assert picture("clear") == picture("return") == picture("settled")
        assert len({picture(n,"top") for n in ("clear","return","settled","dim","black")}) == 5
        assert picture("dim","top") == picture("dim")
        assert picture("black","top") == picture("black") == picture("late") == picture("late","top")
        print("PASS failed launch, Continue, removed game and shutdown matched to boot")


if __name__ == "__main__":
    test()
