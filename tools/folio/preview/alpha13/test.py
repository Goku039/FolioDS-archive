"""Run the standalone preview offline in Chromium, including actual touch events."""
from pathlib import Path
import shutil
import sys
from playwright.sync_api import sync_playwright


def verify(page, path):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("request", lambda r: errors.append(r.url[:80]))
    page.route("**/*", lambda r: r.abort())
    # Inspect the rendered glyph pixels before compositing each prompt.
    markup = path.read_text()
    probe = """
    function keyBadge(c,key,x,y){
      originalBadge(c,key,x,y);
      const m=c.getTransform(), cx=m.a*x+m.e, cy=m.d*y+m.f;
      const px=c.getImageData(cx-12,cy-16,24,32).data;
      let x0=24,x1=-1,y0=32,y1=-1;
      for(let i=0;i<px.length;i+=4)if(px[i]>235){
        const x=i/4%24,y=Math.floor(i/96);
        x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y)
      }
      if(x0+x1!==23||y0+y1!==31||x1<0)throw Error("Badge misaligned "+key);
      window.checked??={};checked[key]=(checked[key]||0)+1;
    }
    function originalBadge(c,key,x,y){
    """
    page.set_content(markup.replace("function keyBadge(c,key,x,y){",probe))
    page.wait_for_function("ready")
    page.set_default_timeout(6000)
    run = page.evaluate
    click = page.click

    def live(expected):
        actual = page.locator("#live").text_content()
        assert expected in actual, (expected, actual)

    def key(*keys):
        for k in keys:
            page.keyboard.press(k)

    def tap(x, y):
        box = page.locator("#bot").bounding_box()
        page.touchscreen.tap(box["x"] + x * box["width"]/256, box["y"] + y * box["height"]/192)

    def view(name):
        if len(sys.argv) > 2:
            page.wait_for_timeout(360)
            page.screenshot(path=str(Path(sys.argv[2]) / (name + ".png")))

    run("""()=>{
       window.played=[];
       for(let [n,s] of Object.entries(sounds))s.onplaying=()=>played.push(n)
    }""")
    view("Home")
    assert run("current(byKey.nds_companion)==='All games'")
    run("jump('Companion')")
    live("Companion / Game")
    tap(184,42)
    live("Companion / Game")
    box=page.locator("#bot").bounding_box()
    page.mouse.move(box['x']+.96*box['width'],box['y']+.055*box['height'])
    page.mouse.down()
    live("Companion / Status")
    page.mouse.move(box['x']+.5*box['width'],box['y']+.9*box['height'])
    page.mouse.up()
    live("Companion / Status")
    tap(245,10)
    live("Companion / Game")
    click("#anbernic")
    live("In-game menu")
    assert run("activeGame==='Star Orchard'")
    key("Enter")
    live("Companion / Game")
    click("#reset")
    # Browse from the actual DS home tile, without any sidebar shortcuts.
    tap(112,144)
    live("All games / Banana Kart DS")
    page.wait_for_timeout(350)
    # A shader override is local to the highlighted cartridge.
    key("x","ArrowRight","Enter","r","ArrowDown","ArrowDown")
    live("LCD grid + colours")
    assert run("selected().opts.length===31")
    key("Enter","Escape","ArrowRight","x","ArrowRight")
    live("Shader, As in Settings")
    key("Escape","ArrowLeft","x","ArrowRight")
    live("Shader, LCD grid + colours")
    key("ArrowLeft","ArrowDown","Enter","ArrowDown","ArrowDown","Enter")
    live("Confirm, Cancel")
    key("Enter")
    live("3D resolution, As in Settings")
    key("ArrowDown","Enter")
    live("Threaded 3D")
    key("Escape","r","r","ArrowUp","ArrowUp")
    live("Companion, As in Settings")
    key("Enter","ArrowRight","Enter")
    live("Companion, On")
    key("Escape","ArrowRight","x","r","r")
    live("Companion, As in Settings")
    key("Escape","ArrowLeft","Enter")
    page.wait_for_function("document.querySelector('#live').textContent.includes('Companion / Game')")
    tap(236,18)
    live("Companion / Status")
    view("Companion")
    tap(128,174)
    live("Companion / Guide")
    tap(220,142)
    view("Guide")
    tap(213,174)
    live("Companion / Sketch")
    tap(81,90)
    assert run("lower.getImageData(325,361,1,1).data[0]<100")
    tap(34,143)
    assert run("lower.getImageData(325,361,1,1).data[0]>100")
    tap(215,12)
    live("Companion / Game")
    key("Escape")
    live("All games / Banana Kart DS")
    click("#reset")
    tap(112,144)
    page.wait_for_timeout(350)
    print("Shader isolation, heat warning, performance menu and companion passed")
    # The previously used star is attached to the top-right of the selected card.
    def starred_pixels():
        return run("""()=>{
            const pixels=upper.getImageData(172*4,28*4,26*4,26*4).data;
            let count=0;
            for(let i=0;i<pixels.length;i+=4)
                if(pixels[i]>215 && pixels[i+1]>170 && pixels[i+2]<120)count++;
            return count
        }""")
    assert starred_pixels()>300
    tap(94,180)
    assert starred_pixels()==0
    tap(94,180)
    assert starred_pixels()>300
    tap(241,96)
    live("Monkey Puzzle League")
    tap(13,96)
    live("Banana Kart DS")
    # A horizontal swipe starting on the title must not trigger Play.
    box=page.locator("#bot").bounding_box()
    page.mouse.move(box["x"]+box["width"]*.75,box["y"]+box["height"]*.5)
    page.mouse.down()
    page.mouse.move(box["x"]+box["width"]*.25,box["y"]+box["height"]*.5,steps=3)
    page.mouse.up()
    page.wait_for_timeout(600)
    live("Monkey Puzzle League")
    tap(162,180)
    live("This game, Emulator, As in Settings")
    assert run("activeCore==='SuperDrastic' && current(byKey.nds_emulator)==='SuperDrastic'")
    # Touch, cancel, then confirm an override and leave through a direct shortcut.
    tap(53,53)
    tap(128,140)
    live("This game, Emulator, BananaDS")
    tap(68,180)
    live("This game, Emulator, As in Settings")
    key("Enter","ArrowDown","ArrowDown","Enter")
    assert run("activeCore==='BananaDS' && current(byKey.nds_emulator)==='SuperDrastic'")
    run("jump('Library')")
    live("Monkey Puzzle League")
    key("ArrowLeft","x")
    live("This game, Emulator, As in Settings")
    assert run("activeCore==='SuperDrastic'")
    key("Escape","ArrowRight","x")
    live("This game, Emulator, BananaDS")
    key("Escape","Enter")
    page.wait_for_function("document.querySelector('#live').textContent.includes('Companion / Game')")
    tap(244,10)
    live("Companion / Status")
    key("m")
    live("In-game menu")
    assert run("activeCore==='BananaDS' && data['Emulator options'][0].label==='BananaDS'")
    key("ArrowRight","Enter","ArrowRight","Enter")
    assert run("slots[1]==='Just now'")
    key("Escape","Escape","Escape","x","Enter","ArrowUp","Enter","Escape")
    assert run("activeCore==='SuperDrastic' && !slots[1]")
    # Explicit SuperDrastic stays pinned when the global setting changes.
    run("byKey.nds_emulator.at=1")
    key("x")
    assert run("activeCore==='SuperDrastic'")
    key("Enter","ArrowUp","Enter","Escape")
    assert run("activeCore==='BananaDS' && slots[1]==='Just now'")
    run("byKey.nds_emulator.at=0")
    key("x")
    live("This game, Emulator, As in Settings")
    assert run("activeCore==='SuperDrastic'")
    key("Escape")
    live("Monkey Puzzle League")
    print("Per-game cancel, confirm, inheritance, launch and separate save states passed")
    key("y","r")
    live("Favorites / Monkey Puzzle League")
    key("r")
    live("Recent")
    tap(52,13)
    tap(241,96)
    live("All games / Peel Quest")
    tap(224,180)
    page.wait_for_function("document.querySelector('#live').textContent.includes('Companion / Game')")
    tap(244,10)
    live("Companion / Status")
    key("m")
    live("In-game menu")
    assert run("activeGame==='Peel Quest'")
    key("Escape","Escape")
    live("All games / Peel Quest")
    key("Escape","ArrowUp","ArrowUp")
    live("Peel Quest")
    key("ArrowDown","ArrowDown","Enter")
    key("ArrowDown","ArrowDown")
    live("Yellow Planet")
    tap(245,12)
    live("Search")
    key("Escape")
    live("Yellow Planet")
    # Synthetic header, 4-bit tiled icon and a local matching image. No real ROM needed.
    hdr=bytearray(0x640)
    hdr[18]=2 # DSi-enhanced, still DS compatible
    hdr[12:16]=b'TST1'
    hdr[0x68:0x6c]=(512).to_bytes(4,"little")
    hdr[512]=1
    hdr[544:1056]=bytes([17])*512
    hdr[1058]=31
    title="Orchard Adventures\nThe Secret Garden\nFolio Studio".encode("utf-16le")
    hdr[0x540:0x540+len(title)]=title
    png=page.locator("#bot").screenshot()
    run("""()=>{
        window.printed=[];
        const original=lower.fillText.bind(lower);
        lower.fillText=(t,...args)=>{printed.push(t);original(t,...args)}
    }""")
    page.set_input_files("#localFiles",[
        {"name":"Travel.frag","mimeType":"text/plain","buffer":b"Preview must never execute this."},
        {"name":"Orchard.txt","mimeType":"text/plain","buffer":b"Go to the garden."},
        {"name":"Orchard.png","mimeType":"image/png","buffer":png},
        {"name":"Orchard.nds","mimeType":"application/octet-stream","buffer":bytes(hdr)},
        {"name":"Tiny.nds","mimeType":"application/octet-stream","buffer":b"abc"},
        {"name":"Header.nds","mimeType":"application/octet-stream","buffer":bytes(512)},
    ])
    page.wait_for_function("document.querySelector('#fileNote').textContent.includes('1 image matched')")
    live("All games / Orchard (local)")
    assert run("names.length===7")
    run("printed.length=0; draw()")  # Inspect the imported card after the asynchronous file reads.
    assert run("lower.font.includes('BIOS')")
    assert run("['Orchard Adventures','The Secret Garden','Folio Studio'].every(t=>printed.includes(t))")
    assert not run("printed.includes('Yellow Planet')")
    view("LocalBanner")
    key("x","r","ArrowRight","ArrowDown","ArrowDown","Enter")
    assert run("data['This game'][1].opts.at(-1)==='Travel (card)'")
    assert run("selected().lines[0]==='Go to the garden.'")
    key("Escape","Escape")
    key("ArrowDown")
    live("Header")
    key("ArrowUp")
    tap(128,93)
    page.wait_for_function("document.querySelector('#live').textContent.includes('Companion / Game')")
    tap(244,10)
    live("Companion / Status")
    key("m")
    live("In-game menu")
    assert run("activeGame==='Orchard (local)' && slots.length===8 && slots.every(s=>s==='')")
    key("Escape","Escape")
    assert run("activeCore==='SuperDrastic'")
    hdr[18]=3
    page.set_input_files("#localFiles",{"name":"DSi only.nds","mimeType":"application/octet-stream","buffer":bytes(hdr)})
    page.wait_for_function("document.querySelector('#live').textContent.includes('DSi only')")
    key("x")
    live("This game, Emulator, BananaDS")
    assert run("activeCore==='BananaDS' && selected().opts.length===1")
    click("#reset")
    assert run("names.length===5")
    print("Library, tabs, launch, return, search, sample header, art and reset passed")
    click("#download")
    page.wait_for_function("played.includes('boot') && sounds.boot.currentTime > 0.1")
    page.wait_for_timeout(2000)
    view("Startup")
    tap(110,100)
    live("Banana Kart DS")
    click("#setup")
    page.wait_for_function("document.querySelector('#live').textContent === 'Language'")
    tap(63,40)
    live("English")
    tap(183,145)
    live("Before")
    tap(125,81)
    live("User Name")
    page.keyboard.type("Alex")
    key("Enter")
    live("saved")
    key("Enter")
    live("Color")
    view("Palette")
    tap(106,52)
    tap(185,181)
    key("Enter")
    live("Date")
    for next_screen in ("Time","Birthday","Wi-Fi"):
        key("ArrowUp","ArrowRight","ArrowDown","Enter","Enter")
        live(next_screen)
    # Skip all optional slides, return, then exercise every service with sample data.
    for step in ("Time zone","RetroAchievements","Box art","Review"):
        click(".minis [data-k=start]")
        live(step)
    key("ArrowDown","Enter")
    live("Wi-Fi")
    tap(125,90)
    tap(122,75)
    live("Wi-Fi   Next")
    page.wait_for_timeout(700)
    view("ConnectionTest")
    key("Enter","r","ArrowDown","Enter")
    live("RetroAchievements")
    key("Enter","Enter","Enter","Enter")
    live("Review")
    view("Summary")
    key("Enter","Escape")
    live("Review")
    key("Enter")
    live("Restart Folio")
    key("Enter")
    page.wait_for_timeout(4100)
    live("boot")
    key("Enter")
    live("Banana Kart DS")
    assert run("player") == "Alex"
    assert run("byKey.timezone.at===5 && byKey.ra_account.help.includes(player) && byKey.scrape.help.includes('Sample')")
    assert run("Number.isFinite(byKey.timezone.at) && byKey.timezone.opts.length===49")
    run("jump('Library')")
    view("Library")
    key("Escape")
    print("Setup and restart passed")
    key("s")
    page.wait_for_timeout(2000)
    view("Settings")
    tap(54,144)
    live("Language")
    tap(50,48)
    live("Start-up")
    key("ArrowDown","Escape")
    tap(105,96)
    live("GBA Mode")
    def white_pixels(cy):
        return run("""cy=>{
           const a=lower.getImageData(48*4,(cy-14)*4,48*4,28*4).data;
           let total=0;
           for(let i=0;i<a.length;i+=4) if(a[i]>235&&a[i+1]>235&&a[i+2]>235)total++;
           return total
        }""",cy)

    page.wait_for_timeout(260)
    assert white_pixels(64)>0 and white_pixels(128)==0
    tap(190,127)
    assert white_pixels(64)==0 and white_pixels(128)>0
    view("TouchScreen")
    tap(191,65)
    assert white_pixels(64)>0 and white_pixels(128)==0
    key("Escape","Escape","ArrowRight","Enter","ArrowRight","Enter")
    live("Time")
    key("ArrowUp","Escape")
    live("Time")
    key("Enter","Enter")
    page.wait_for_timeout(1050)
    key("Escape")
    live("Clock")
    key("ArrowRight","Enter","ArrowUp","Enter")
    live("Color")
    key("ArrowRight","Escape","Escape","ArrowRight","Enter")
    live("Touch Screen")
    for x,y in [(31,31),(223,159),(127,95),(16,48),(240,48),(16,144),(240,144)]:
        tap(x,y)
    key("Enter")
    live("complete")
    key("Enter")
    live("Touch Screen")
    key("Escape")
    page.wait_for_timeout(250)
    live("Settings")
    assert run("mode==='classic'")
    # Returning Home leaves the layout intact and does not start the boot sequence.
    tap(128,179)
    live("Options")
    key("x")
    live("Options")
    key("ArrowRight","r")
    live("Folio, Games")
    view("FolioSettings")
    key("ArrowRight","l")
    live("Clock")
    page.wait_for_timeout(350)
    key("r")
    live("Folio, Display")
    key("ArrowLeft")
    key("ArrowRight","ArrowRight","Enter")
    live("Connections, Network")
    view("Connections")
    key("Enter","Enter")
    live("Network, Wi-Fi")
    before=run("byKey.wifi.at")
    key("ArrowRight","Escape")
    assert run("byKey.wifi.at")==before
    key("Enter","ArrowRight","Enter")
    assert run("byKey.wifi.at")!=before
    key("Escape","Escape","ArrowLeft","Enter","Enter")
    live("Screens, Top brightness")
    prev=run("data.Screens[0].at")
    key("Enter","ArrowDown")
    view("Brightness")
    key("Escape")
    assert run("data.Screens[0].at")==prev
    tap(62,74)
    tap(129,130)
    tap(175,180)
    assert run("data.Screens[0].at")==prev-1
    key("Escape","Escape","ArrowLeft","Enter","Enter","Enter")
    assert run("selected().k==='nds_emulator'")
    tap(180,95)
    tap(186,181)
    assert run("current(byKey.nds_emulator)==='BananaDS'")
    key("ArrowDown","ArrowDown","Enter")
    page.keyboard.type("Mika")
    key("Enter")
    assert run("player==='Mika'")
    key("Escape","Escape","l")
    live("Clock")
    tap(70,181)
    live("Settings")
    tap(128,180)
    tap(195,11)
    live("Folio, Games")
    tap(26,11)
    live("Options")
    tap(205,12)
    key("Escape")
    live("Settings")
    # Compare the actual playback events on both pages, including touch input.
    # Let pending playing events from earlier rapid navigation drain before sampling.
    run("$('#ticking').checked=false")
    page.wait_for_timeout(500)
    def expect_sound(action, cue):
        run("played.length=0")
        if isinstance(action, str):
            key(action)
        else:
            tap(*action)
        page.wait_for_function("played.length>0")
        page.wait_for_timeout(100)
        assert run("played.slice()") == [cue], (action, cue, run("played.slice()"))

    expect_sound("s","select")
    for side in ("DS","Folio"):
        if side=="Folio":
            expect_sound("r","group")
        for sequence in (["Enter","Enter","Escape","Escape"],
                         [(56,144),(56,96),(60,180),(60,180)]):
            for event,cue in zip(sequence,["group","group","back","collapse"]):
                expect_sound(event,cue)
    expect_sound("Escape","back")
    run("$('#ticking').checked=true")
    print("Both settings pages, GBA display, exit, Wi-Fi, brightness, emulator and keyboard passed")
    click("#folioView")
    live("Nintendo DS")
    tap(127,180)
    click(".keysHelp [data-k=r]")
    live("Folio, Games")
    click(".keysHelp [data-k=l]")
    live("Options")
    click("#anbernic")
    live("In-game menu")
    view("Emulator")
    tap(130,47)
    live("Save state")
    assert run("slots.length") == 8
    key("ArrowRight","Enter")
    assert run("slots[1]") == "Just now"
    key("Escape")
    tap(130,100)
    live("Emulator options")
    print("Settings, touch targets and emulator menu passed")
    click("#dsView")
    key("ArrowDown")
    live("PictoChat")
    tap(75,100)
    tap(38,77)
    page.wait_for_timeout(350)
    run("played.length=0")
    box=page.locator("#bot").bounding_box()
    def point(x,y):
        return box["x"]+x*box["width"]/256,box["y"]+y*box["height"]/192
    page.mouse.move(*point(60,80))
    page.mouse.down()
    page.wait_for_timeout(140)
    page.mouse.move(*point(110,100),steps=4)
    page.mouse.up()
    page.wait_for_function("played.includes('scroll') && played.includes('key')")
    expect_sound((128,150),'back')
    expect_sound((60,80),'key')
    expect_sound((170,180),'confirm')
    print("PictoChat pen contact, movement, Clear and Send audio passed")
    key("Escape","Escape")
    live("PictoChat")
    tap(167,97)
    live("Check for updates")
    view("DownloadPlay")
    key("ArrowUp","Enter")
    live("Search for a game")
    key("Escape","ArrowDown","Enter")
    live("Verify sample")
    key("Escape","Enter")
    if run("current(byKey.wifi)==='Off'"):
        live("Enable demo Wi-Fi")
        key("Enter")
    def wait_live(label):
        page.wait_for_function("label=>document.querySelector('#live').textContent.includes(label)",arg=label)
    wait_live("Download sample")
    key("Enter","Escape")
    live("Check for updates")
    key("Enter")
    wait_live("Download sample")
    key("Enter")
    wait_live("Review installation")
    key("Enter")
    live("Cancel")
    key("Enter")
    live("Review installation")
    key("Enter","ArrowDown","Enter","Escape")
    live("Writing inactive slot B")
    wait_live("Restart preview")
    key("ArrowDown","Enter","Escape")
    live("DS Download Play")
    run("jump('Updates')")
    live("Updates")
    key("Enter")
    live("DS Download Play / Restart preview")
    key("Escape")
    live("Updates")
    key("Enter","Enter")
    wait_live("boot")
    print("Download Play search, package, cancel, simulated install, return and reboot passed")
    click("#folioView")
    tap(55,100)
    key("y","Escape")
    live("Favorites")
    tap(128,47)
    key("ArrowDown","x")
    live("This game")
    click("#reset")
    assert run("player") == "Player"
    for name in run("Object.keys(data)"):
        run("name=>jump(name)", name)
        assert not errors, (name, errors)
    print(run("Object.keys(data).length"), "sample menu destinations exercised")
    click("#dsView")
    page.set_viewport_size({"width":390, "height":844})
    view("Mobile")
    assert run("document.documentElement.scrollWidth<=innerWidth")
    click("summary")
    for effect in run("Array.from($('#effect').options,o=>o.value)"):
        page.select_option("#effect",value=effect)
        run("played.length=0")
        click("#listen")
        page.wait_for_function("played.includes($('#effect').value)")
    click("#sound")
    assert run("current(byKey.sounds)==='Quiet'")
    click("#sound")
    assert run("Object.values(sounds).every(a=>a.volume===0)")
    assert not errors, errors
    assert run("Object.keys(checked).sort().join('')==='ABLRXY'")
    print("Centered button glyphs checked",run("checked"))
    print("Mobile width, audio playback, quiet mode, mute and offline checks passed")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        verify(browser.new_page(viewport={"width":1366,"height":880},has_touch=True),Path(sys.argv[1]))
        browser.close()
