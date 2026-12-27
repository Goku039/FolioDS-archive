"""Exercise the packed file with all external requests blocked."""
import shutil
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(viewport={"width": 1320, "height": 850}, has_touch=True)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))
    page.on("request", lambda request: errors.append(request.url[:100]))
    page.route("**/*", lambda route: route.abort())
    page.set_content(Path(sys.argv[1]).read_text())
    page.wait_for_function("ready")
    page.set_default_timeout(3000)
    run = page.evaluate
    key = page.keyboard.press

    def tap(x, y):
        box = page.locator("#bot").bounding_box()
        page.touchscreen.tap(box["x"] + x * box["width"] / 640, box["y"] + y * box["height"] / 480)

    assert run("mode") == "home"
    if run("!!sounds.confirm"):
        # Check actual decoding and play events for the optional sound pack.
        run("""()=>{
          window.heard=[];
          for (const [name,clip] of Object.entries(sounds))
            clip.addEventListener('playing',()=>heard.push(name))
        }""")
        ids = run("Array.from($('#effect').options,o=>o.value)")
        for name in ids:
            page.select_option("#effect", name)
            page.click("#listen")
            page.wait_for_function("name=>heard.at(-1)===name", arg=name)
        assert run("Object.values(sounds).every(a=>Number.isFinite(a.duration)&&a.duration>0)")
        page.select_option("#effect", "boot")
        page.click("#listen")
        page.wait_for_function("heard.at(-1)==='boot'")
        normal = run("sounds.boot.volume")
        page.click("#sound")
        assert abs(run("sounds.boot.volume") - normal * .4) < 1e-5
        page.click("#sound")
        assert run("Object.values(sounds).every(a=>a.volume===0&&a.paused)")
        page.click("#reset")
        page.click("#download")
        page.wait_for_function("heard.at(-1)==='boot' && !sounds.boot.paused")
        key("Enter")
        page.wait_for_function("heard.at(-1)==='continue'")
        key("ArrowDown")
        page.wait_for_function("heard.at(-1)==='scroll'")
        page.click("#reset")
        print("PASS", len(ids), "sound picker entries, decoding, quiet, mute, startup and navigation")
    # The theme has separate bitmaps for each hand. Exercise leap day,
    # the sixth calendar row and the minute boundary.
    assert run("""()=>{
      const sample = timestamp => {
        clockFace(timestamp);
        return upper.canvas.toDataURL();
      };
      const a=sample(new Date(2028,1,29,9,59,58));
      const b=sample(new Date(2028,1,29,9,59,59));
      const c=sample(new Date(2026,7,31,10,0,0));
      return a!==b && b!==c;
    }""")
    tap(37, 117)
    assert run("home===1 && mode==='home'")
    tap(602, 117)
    assert run("home===2 && mode==='home'")
    tap(595, 450)
    assert run("shelf===2 && mode==='library'")
    key("Escape")
    tap(320, 445)
    assert run("mode") == "grid"
    page.locator("#jump").select_option("System")
    key("Enter")
    key("Enter")
    assert run("state().name") == "Save actions"
    tap(150, 160)
    assert run("state().name") == "Confirm"
    key("Escape")
    assert run("data.Restore.length") == 2
    key("Enter")
    key("ArrowDown")
    key("Enter")
    assert run("data.Restore.length") == 3
    tap(490, 158)
    assert run("state().name") == "Restore"
    key("Escape")
    key("m")
    tap(317, 115)
    assert run("state().name") == "Save state"
    tap(550, 260)
    assert run("slots[7]") == "Just now"
    key("Escape")
    key("ArrowDown")
    key("ArrowDown")
    key("ArrowLeft")
    assert run("state().idx") == 6
    page.locator("#jump").select_option("Wi-Fi networks")
    key("Enter")
    page.keyboard.type("Demo")
    key("Enter")
    assert run("mode") == "list"
    page.locator("#zoom").click()
    page.set_viewport_size({"width": 390, "height": 844})
    assert run("document.documentElement.scrollWidth<=390")
    page.locator("#reset").click()
    assert run("slots[7]==='' && data.Restore.length===2")
    counts = run("""()=>{
      let rows=0;
      for (const [name, list] of Object.entries(data)){
        jump(name);
        for (const [idx,item] of list.entries()){
          if(!item || (item.kind===5 && !item.run && !data[item.sub]))throw Error(name+' '+idx);
          state().idx=idx;
          state().start=Math.max(0,idx-4);
          draw();
          rows++;
        }
      }
      return [Object.keys(data).length, rows]
    }""")
    assert not errors, errors
    print("PASS", *counts, "menus and rows, offline, touch, keyboard, save, loadout, reset and mobile width")
    browser.close()
