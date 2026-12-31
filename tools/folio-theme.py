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


def play_log(theme):
    """Reuse Classic's exact Home geometry, targets, and favourite-colour corners."""
    home = theme["screens"]["home"]
    deck = home["bottom"]
    # Keep both Home panels and the shared list wallpaper in the cache.
    # Otherwise the first list opens with a flat fill until its grid loads.
    deck[0] = dict(x=0, y=0, w=640, h=480, children=[
        dict(use="paper", x=-640, y=0, w=640, h=480),
        dict(deck[0], x="=play.more?-640:0"),
        dict(deck[0], x="=play.more?0:640", src=theme["icons"]["classic-home-extra"])])
    theme["input"]["home"]["b"] = "deck:back"
    theme["input"]["home"]["switcher"] = "deck:third"
    theme["input"]["home"]["music"] = "deck:1"
    theme["input"]["home"]["studio"] = "deck:2"
    theme["input"]["home"]["hall"] = "deck:3"
    ink, muted, accent = "#24242a", "#475763", "=profileInk"

    def rect(x, y, w, h, fill, **kw):
        return dict(x=x, y=y, w=w, h=h, fill=fill, **kw)

    def text(t, x, y, w, h, size=32, color=ink, align="center", **kw):
        return dict(x=x, y=y, w=w, h=h, text=t, font="nds", size=size, color=color,
                    align=align, valign="middle", wrap=False, ellipsis=True, **kw)

    def group(children, visible, **kw):
        return dict(x=0, y=0, w=640, h=480, children=children, visible=visible, **kw)

    def bevel(x, y, w, h, **kw):
        return rect(x, y, w, h, "#eeeeee", gradient=["#ffffff", "#d3d3d5"], **kw)

    def pixel(x, y, pattern, unit):
        return [rect(x+j*unit, y+i*unit, unit, unit, accent if v=="+" else ink)
                for i,row in enumerate(pattern.split("/")) for j,v in enumerate(row) if v!="."]

    cup = "...#########.../####+++++++####/#..#+++++++#..#/#..#+++#+++#..#/.#.#++###++#.#./..##+++#+++##../....#+++++#..../.....#+++#...../......###....../......#+#....../.....##+##...../....#+++++#..../...#########..."
    lock = "...#######.../..##.....##../.##.......##./.##.......##./.##.......##./#############/##+++++++++##/##+++###+++##/##+++###+++##/##++++#++++##/##++++#++++##/##+++++++++##/#############"
    mixer = "..#..#..#../.+++.#..#../.+++.#..#../..#..#..#../..#..#.+++./..#..#.+++./..#.+++.#../..#.+++.#../..#..#..#.."
    note = "......+++++/...+++++++#/...#......#/...#......#/...#......#/...#...####/####..#####/####...###./###........"
    clock = "....#####..../..##.....##../.#....#....#./.#....#....#./#.....#.....#/#.....#.....#/#.....#+++..#/#...........#/#...........#/.#.........#./.#.........#./..##.....##../....#####...."
    for i, node in enumerate(deck[1:5]):
        w = node["w"]
        normal, focus = node["children"][:-1], node["children"][-1]
        face = []
        if i == 0:
            face += pixel(23, 24, clock, 5)
            face += [text("Play Time", 110, 9, 348, 54, 42),
                     text("=play.total+'   /   '+plural(play.size,'game')", 110, 59, 348, 42, 31, muted)]
        elif i in (1, 2):
            check = "..#######../.#.......#./.#.......#./.#......++./.#.....++#./.#.+..++.#./.#..++...#./.#.......#./..#######.."
            cal = "..#.....#../###########/#.#.....#.#/###########/#.........#/#.+.+.+.+.#/#.........#/#.+.+.+...#/###########"
            face += pixel(89, 13, check if i==1 else cal, 5)
            face += [text("Game Tracker" if i==1 else "Play Calendar", 5, 58, w-10, 46, 32)]
        else:
            book = ".####...####./#++++#+#++++#/#....###....#/#.##..#..##.#/#.....#.....#/#.###.#.###.#/#.....#.....#/#.##..#..##.#/#.....#.....#/#.....#.....#/#.###.#.###.#/##...###...##/.....+++....."
            face += pixel(23, 24, book, 5)
            face += [text("Wordle",110,9,348,54,42),
                     text("Five-letter puzzles",110,59,348,42,31,muted)]
        third = []
        if i == 0:
            chart = "#############/#...........#/#........+++#/#........+++#/#....+++.+.+#/#....+++.+.+#/#.++.+.+.+.+#/#.++.+.+.+.+#/#.++.+.+.+.+#/#############"
            third = pixel(23,31,chart,5)+[text("Year in Review",110,9,348,54,42),
                                         text("By month or year",92,59,370,42,29,muted)]
        if i == 1:
            third = pixel(89,13,note,5)+[text("Music",5,58,w-10,46,32)]
        if i == 2:
            third = pixel(89,13,mixer,5)+[text("Sound Studio",5,58,w-10,46,32)]
        if i == 3:
            third = pixel(18,22,cup,5)+[text("Achievement Hall",110,9,348,54,41),
                                        text("Games and badges",92,59,370,42,29,muted)]
        node["children"] = [group(normal,"=!play.more"), group(face,"=play.more && !play.third"),
                            group(third,"=play.third"), focus]
    # Only the lower-right direction changes. The original two footer actions stay put.
    arrow = deck[-1]["children"]
    arrow[0]["visible"] = "=!play.more"
    arrow.insert(1, group(pixel(146, 14, "#.....#/#....#./#...#../#..#.../#...#../#....#./#.....#", 4), "=play.more"))

    deck.append(dict(x=566,y=201,w=66,h=74,visible="=play.more && !play.third",
                     children=pixel(20,9,"++.../.++../..++./...++/..++./.++../++...",7),
                     onTap="do:deck:third"))

    def panel(x, y, w, h):
        return [rect(x,y,w,h,"#50545b"), rect(x+2,y+2,w-4,h-4,"#ffffff"),
                bevel(x+5,y+5,w-10,h-10)]

    def button(x,y,w,label,key):
        return dict(x=x,y=y,w=w,h=48,onTap="do:deck:"+key,
                    children=panel(0,0,w,48)+[text(label,0,0,w,48,folioButton=True)])

    head = [dict(use="paper"), rect(0,0,640,55,accent), text("=play.heading",16,0,460,55,35,"#ffffff","left")]
    top = [*head, text("Nintendo DS",440,0,180,55,30,"#ffffff","right")]
    details = panel(40,88,560,300)
    details += [text("=play.title",55,95,530,66,38), rect(60,163,520,2,"#b2b5b9"),
                text("=play.time",48,166,544,77,59,muted),
                rect(77,244,486,13,"#a5a9ae"),rect(79,246,482,9,"#f8f8f8"),
                rect(79,246,"=round(482*play.share)",9,accent,visible="=play.share>0")]
    for i,(label,key) in enumerate([("Play count","plays"),("Last played","last")]):
        details.extend([text(label,77,274+i*49,206,48,32,muted,"left"),
                        text("=play."+key,297,274+i*49,266,48,33,ink,"right")])
    # The top screen carries details. All actions remain on the touchscreen.
    top.append(group([group(details,"=play.size>0"),
                      text("No DS games found.",0,150,640,80,38,visible="=play.size==0"),
                      bevel(0,412,640,68),rect(0,412,640,2,"#767a80"),
                      text("='Total play time   '+play.total",0,418,640,51,34)],"=play.stats"))
    stamp = [rect(148,186,344,104,accent),rect(153,191,334,94,"#ffffff"),
             rect(159,197,322,82,accent),rect(162,200,316,76,"#ffffff"),
             *pixel(184,212,"........+/.......++/......++./+....++../++..++.../.++++..../..++.....",7),
             text("CLEARED",254,196,205,82,49,accent)]
    tracker = [*panel(40,86,560,300),text("=play.title",54,95,532,65,37),
               rect(60,160,520,2,"#b2b5b9"),group(stamp,"=play.cleared"),
               text("=play.mark",52,185,536,102,51,muted,visible="=!play.cleared && play.size>0"),
               text("No games here yet.",54,185,532,102,38,muted,visible="=play.size==0"),
               text("='Showing   '+play.filter",60,310,520,52,33)]
    top.append(group(tracker,"=play.tracker"))
    top.append(group([bevel(0,412,640,68),rect(0,412,640,2,"#767a80"),
                      text("=play.error?'Changes could not be saved.':'Press A to change the game status.'",
                           0,418,640,51,31)],"=play.tracker"))
    calendar = [bevel(88,61,464,56),text("=play.day",88,61,464,56,36),rect(88,117,464,296,"#797d86")]
    for col, weekday in enumerate(("Su","Mo","Tu","We","Th","Fr","Sa")):
        x=90+col*66
        calendar += [rect(x,119,64,40,"#ac3243" if col==0 else "#2363ad" if col==6 else "#40444a"),
                     text(weekday,x,119,64,40,28,"#ffffff")]
        for row in range(6):
            key=f"play.d{row*7+col:02d}"
            y=161+row*42
            calendar += [rect(x,y,64,40,f"={key}s?profileInk:'#ffffff'"),
                         text("="+key+"n",x,y-3,64,40,28,f"={key}s?'#ffffff':'#24242a'"),
                         rect(x+16,y+34,32,4,accent,visible=f"={key}p && !{key}s")]
    top.append(group([group(calendar,"=play.size>0"),
                      text("No recorded days.",20,170,600,80,38,visible="=play.size==0"),
                      bevel(0,415,640,65),rect(0,415,640,2,"#767a80"),
                      text("=play.error?'Some dates could not be read.':'L  /  R     Browse recorded days'",0,417,640,54,31)],
                     "=play.calendar"))
    bottom = [*head, text("=str(play.page)+' / '+str(play.pages)",460,0,160,55,32,"#ffffff","right")]
    for i in range(5):
        field = f"play.{i}."
        row = panel(0,0,580,62)
        row += [text("="+field+"rank",6,0,60,62,27,muted),
                text("="+field+"name",70,0,"=play.calendar?488:play.stats && !play.recent?350:318",62,31,ink,"left"),
                text("="+field+"value",395,0,168,62,31,muted,"right")]
        corners = []
        for x in (0,566):
            for y in (0,48):
                corners += [rect(x,y+(9 if y else 0),19,5,accent),
                            rect(x+(14 if x else 0),y-5 if y else 0,5,19,accent)]
        row.append(group(corners,f"=play.index=={i}"))
        bottom.append(dict(x=30,y=70+i*70,w=580,h=62,visible="="+field+"show",
                           onTap=f"do:deck:{i}",children=row))
    bottom += [text("=play.tracker?'Try another filter.':play.calendar?'Play a game to start your calendar.':'No DS games found.'",
                    0,180,640,80,32,visible="=play.size==0"),
               rect(0,420,640,60,accent),button(12,426,132,"B  Back","back"),
               group([button(157,426,160,"=play.calendar?'L  Earlier':'L  Previous'","prev"),
                      button(330,426,145,"=play.calendar?'Later  R':'Next  R'","next")],
                     "=!play.tracker"),
               group([button(157,426,160,"X  Filter","x"),
                      button(330,426,145,"Y  View","y")],
                     "=play.tracker"),
               button(488,426,140,"=play.stats?'A  Sort':play.tracker?'A  Mark':'A  Open'","open")]
    # Stylus-only paging on screens whose footer is used for other actions.
    bottom.append(group([button(335,3,80,"<","pageUp"),button(424,3,80,">","pageDown")],
                        "=(play.tracker || play.calendar) && play.pages>1"))
    # Wordle shares the original Home wallpaper, font and profile colour.
    green, yellow, grey = "#227649", "#f6ce52", "#616971"

    def shade(expr):
        return f"={expr}==3?'{green}':{expr}==2?'{yellow}':{expr}==1?'{grey}':'#ffffff'"

    def lettering(expr):
        return f"={expr}==1 || {expr}==3?'#ffffff':'{ink}'"

    def corners(w, h):
        return [rect(x,y,dx,dy,accent)
                for dx,dy in [(15,4),(4,15)] for x in (0,w-dx) for y in (0,h-dy)]

    page = [dict(use="paper"),rect(0,0,640,54,accent),
            text("Wordle",20,0,300,54,37,"#ffffff","left"),
            text("=play.word.help?'Tutorial':play.word.done?'Round over':'Try  '+str(play.word.used+1)+' / 6'",
                 322,0,296,54,33,"#ffffff","right")]
    board = []
    for r in range(6):
        y=68+56*r
        cells=[]
        for c in range(5):
            mark=f"play.word.m{r}{c}"
            cells.append(dict(x=c*60,y=0,w=54,h=50,children=[
                rect(0,0,54,50,"#8a939b"),rect(2,2,50,46,shade(mark)),
                text(f"=play.word.c{r}{c}",0,0,54,50,39,lettering(mark))]))
        cells += [text(str(r+1),-47,0,37,50,27,muted)]
        cells.append(dict(x=-6,y=-5,w=306,h=60,visible=f"=play.word.used=={r} && !play.word.done",
                          children=corners(306,60)))
        board.append(dict(x=173,y=y,w=294,h=50,children=cells))
    board += [bevel(0,411,640,69),rect(0,411,640,2,"#767a80"),
              text("=play.word.status",10,413,620,65,35)]
    result = [*panel(20,72,600,389),
              text("=play.word.status",36,87,568,44,34,"=play.word.won?'#227649':'#475763'"),
              text("=play.word.answer",36,133,568,76,68),
              rect(54,223,532,2,"#abb1b7"),
              text("=play.word.part",52,230,536,44,31,muted),
              dict(text("=play.word.meaning",46,274,548,165,31),wrap=True,maxLines=5)]
    help_page = [*panel(18,69,604,391),
                 text("Guess a five-letter word in six tries.",32,77,576,46,34),
                 text("Example   The secret word is APPLE.",32,123,576,40,30,muted)]
    for i,(letter,color) in enumerate(zip("ALLEY",[green,yellow,grey,yellow,grey])):
        x=158+i*66
        help_page += [rect(x,171,60,54,color),text(letter,x,171,60,54,40,ink if color==yellow else "#ffffff")]
    for i,(label,color,meaning) in enumerate([("Green",green,"Right letter, right spot."),
                                              ("Yellow",yellow,"Right letter, different spot."),
                                              ("Grey",grey,"No match left for this letter.")]):
        y=239+44*i
        help_page += [rect(47,y,118,38,color),text(label,47,y,118,38,29,ink if color==yellow else "#ffffff"),
                      text(meaning,184,y,420,38,30,ink,"left")]
    help_page += [text("APPLE has one L. The second L is grey.",30,375,580,38,30),
                  text("The keys keep each letter's best clue.",30,410,580,38,29,muted)]
    page += [group(board,"=!play.word.help && !play.word.done"),
             group(result,"=!play.word.help && play.word.done"),group(help_page,"=play.word.help")]
    keys = [dict(use="paper"),rect(0,0,640,60,accent),
            text("=play.word.help?'Controls':play.word.done?'Your guesses':'Keyboard'",
                 18,0,365,60,35,"#ffffff","left"),button(442,6,183,"L  Tutorial","help")]
    controls = [*panel(17,78,422,48),text("=play.word.draft==''?'Enter a word':play.word.draft",22,78,412,48,33),
                button(460,78,162,"=play.word.clue?'Clue used':'Y  Clue'","peek")]
    pos=0
    for row,letters in enumerate(["QWERTYUIOP","ASDFGHJKL","ZXCVBNM"]):
        for col,ch in enumerate(letters):
            mark="play.word.k"+ch
            face = [rect(0,0,56,63,"#626872"),rect(2,2,52,59,shade(mark)),
                    bevel(3,3,50,57,visible=f"={mark}==0"),
                    text(ch,0,0,56,63,38,lettering(mark)),
                    dict(x=-3,y=-3,w=62,h=69,visible=f"=play.word.focus=={pos} && !play.word.done",
                         children=corners(62,69))]
            controls.append(dict(x=322-31*len(letters)+62*col,y=151+78*row,w=56,h=63,
                                 children=face,onTap="do:deck:"+ch))
            pos+=1
    footer = [rect(0,408,640,72,accent),button(12,420,148,"B  Back","back")]
    controls += [*footer,button(171,420,199,"X  Delete","erase"),button(382,420,246,"R  Enter","enter")]
    review = [*board[:6],*footer,button(171,420,457,"A   Next word","enter")]
    instructions = [*panel(28,95,584,274),
                    text("Tap a key or use the D-pad and A.",41,114,558,53,32),
                    text("X deletes. R checks your guess.",41,173,558,46,32),
                    text("Y reveals one letter per round.",41,224,558,46,32),
                    text("Win or lose, learn what the word means.",41,286,558,48,30,muted),
                    rect(0,408,640,72,accent),button(148,420,344,"B   Close tutorial","back")]
    keys += [group(controls,"=!play.word.help && !play.word.done"),
             group(review,"=!play.word.help && play.word.done"),group(instructions,"=play.word.help")]
    bottom.append(group([button(244,3,208,"X  Switcher","x")],"=play.stats"))
    # Dated statistics are independent of lifetime totals.
    recap = [dict(use="paper"), rect(0,0,640,55,accent),
             text("=play.r.heading",18,0,372,55,37,"#ffffff","left"),
             text("=play.r.period",390,0,231,55,34,"#ffffff","right")]
    for months in (False,True):
        chart = []
        for i in range(6 if months else 5):
            field = f"=play.r.{i}"
            y, h = 65+i*(68 if months else 81), 63 if months else 76
            chart += [*panel(12,y,616,h), text(field+"rank",16,y,65,h,30,muted),
                      dict(src=field+"cart",x=84,y=y+6,w=55,h=h-12,fit="contain"),
                      text(field+"name",149,y,347,h if months else 56,32,ink,"left"),
                      text(field+"time",496,y,116,h if months else 56,30,muted,"right")]
            if not months:
                chart.append(rect(149,y+54,"=round(460*play.growth*play.r."+str(i)+"bar)",9,accent,
                                  visible=field+"bar>0"))
        recap.append(group(chart,"=play.r.page>=2" if months else "=play.r.page==0 && play.r.empty==''"))
    recap.append(text("=play.r.empty",0,196,640,80,36,visible="=play.r.page==0"))
    stats = panel(21,79,598,370)
    for i,(label,field) in enumerate([("Played","total"),("Previous period","previous"),
                                      ("Marked cleared","cleared"),("Busiest day","busy"),("Top game","favorite")]):
        y=89+i*70
        stats += [text(label,40,y,221,66,32,muted,"left"),
                  text("=play.r."+field,266,y,334,66,32,ink,"right")]
        if i<4:
            stats.append(rect(40,y+67,560,2,"#acafb3"))
    recap.append(group(stats,"=play.r.page==1"))
    nav = [dict(use="paper"),rect(0,0,640,55,accent),text("Year in Review",0,0,640,55,38,"#ffffff"),
           button(29,86,128,"L  <","prev"),button(483,86,128,">  R","next"),
           text("=play.r.period",160,75,320,70,45),*panel(97,177,446,127),
           text("=play.r.heading",105,182,430,61,39),text("=play.r.total+' played'",105,242,430,53,32,muted),
           button(16,216,67,"<","left"),button(557,216,67,">","right"),
           text("=play.r.toggle=='Month'?'Yearly view':'Monthly view'",0,321,640,58,33,muted),
           *footer,button(171,420,256,"='X   '+play.r.toggle","x"),button(438,420,190,"A   Next","open")]
    # Keep both previews at 4:3. Names and buttons stay outside the picture.
    upper = [rect(0,0,640,480,"#101014"),
             dict(src="=play.shotTop",x=0,y=0,w=640,h=480,fit="contain",visible="=play.size>0"),
             text("Game Switcher",0,170,640,90,48,"#ffffff",visible="=play.size==0")]
    lower = [dict(use="paper"),rect(0,0,640,55,accent),text("Game Switcher",14,0,265,55,36,"#ffffff","left"),
             button(279,3,157,"Y  Full","y"),
             text("=play.position",426,0,194,55,32,"#ffffff","right"),*footer,
             group([*panel(131,64,378,286),
                    dict(src="=play.shotBottom",x=136,y=69,w=368,h=276,fit="contain",onTap="do:deck:open"),
                    button(24,184,85,"<","left"),button(531,184,85,">","right"),
                    button(12,288,109,"X  Hide","x"),
                    text("=play.title",15,351,610,52,36),text("=play.showTime?play.time:play.engine",166,418,225,51,30,"#ffffff",onTap="do:deck:select"),
                    button(399,420,229,"A   Resume","open")],"=play.size>0"),
             group([*panel(35,129,570,182),text("No saved sessions",44,145,552,71,39),
                    text("Hold F in a game to save your place.",44,215,552,61,32,muted)],"=play.size==0")]
    lower = [group(lower,"=!play.full"),
             group([rect(0,0,640,480,"#101014"),
                    dict(src="=play.shotBottom",x=0,y=0,w=640,h=480,fit="contain",onTap="do:deck:y")],
                   "=play.full")]
    # Shared DS list, with a separate touch keyboard for naming collections.
    folder = "######......./#++++#######./#+++++++++++#/#############/#...........#/#...........#/#...........#/#...........#/#############"
    def control(x,w,label,key):
        b = button(x,426,w,label,key)
        b["children"][-1]["size"]=28
        return b
    media_top = [dict(use="paper"),rect(0,0,640,55,accent),
                 text("=play.m.music?'Sound Studio':play.m.heading",16,0,400,55,35,"#ffffff","left"),
                 text("=play.m.music?play.m.heading:'Game Library'",405,0,220,55,30,"#ffffff","right"),
                 *panel(35,87,570,290),
                 group(pixel(287,114,mixer,6),"=play.m.music"),
                 group(pixel(281,114,folder,6),"=!play.m.music"),
                 text("=play.m.title",53,183,534,68,40),
                 rect(63,254,514,2,"#a5a9ae"),
                 text("=play.m.status",53,269,534,63,34,muted),
                 bevel(0,412,640,68),rect(0,412,640,2,"#767a80"),
                 text("=play.m.music?'TF2   /   Folio   /   Sound Studio':play.m.page==7?'R   Finish name':'Your saves stay in place.'",0,417,640,55,31)]
    media_bot=[dict(use="paper"),rect(0,0,640,55,accent),rect(0,420,640,60,accent),
               text("=play.m.heading",15,0,610,55,35,"#ffffff",visible="=!play.m.music")]
    tabs=[text("L",0,0,47,55,31,"#ffffff",onTap="do:deck:prev"),
          text("R",593,0,47,55,31,"#ffffff",onTap="do:deck:next")]
    for i,label in enumerate(("Startup","Shutdown","Background")):
        active=f"=play.m.page=={i+1}"
        tabs.append(dict(x=47+182*i,y=4,w=182,h=47,onTap="do:deck:"+label.lower(),
                         children=[group(panel(0,0,182,47),active),
                                   text(label,0,0,182,47,28,active+"?'#24242a':'#ffffff'")]))
    media_bot.append(group(tabs,"=play.m.music"))
    media_rows=[]
    for i in range(5):
        name=f"play.m.{i}n"
        row=panel(0,0,580,58)
        row += [text("="+name,19,0,440,58,32,ink,"left"),
                text(f"=play.m.{i}s",460,0,101,58,28,muted,"right")]
        corners=[]
        for x in (0,561):
            for y in (0,39):
                corners.extend([rect(x,y+(14 if y else 0),19,5,accent),rect(x+(14 if x else 0),y,5,19,accent)])
        row.append(group(corners,f"=play.m.index=={i}"))
        media_rows.append(dict(x=30,y=65+i*64,w=580,h=58,children=row,
                               onTap=f"do:deck:{i}",visible="="+name+"!=''"))
    media_rows += [text("=play.m.music?'Add MP3 files to the folder above.':'No games here.'",15,162,610,90,33,visible="=play.m.empty"),
                   button(155,383,90,"<","left"),button(395,383,90,">","right"),
                   text("=play.m.number",248,380,144,42,29)]
    for b in media_rows[-3:-1]:
        b["y"]=382
        b["h"]=36
        b["children"]=panel(0,0,90,36)+[text(b["children"][-1]["text"],0,0,90,36,28)]
    media_rows[-3:]=[group(media_rows[-3:],"=play.m.paged")]
    # Music has its own transport. The centre key always controls the current
    # track, even when the user has moved the list cursor away from it.
    def music_key(x,w,key,label):
        return dict(x=x,y=426,w=w,h=48,onTap="do:deck:"+{"A":"open","B":"back"}.get(key,key.lower()),
                    children=panel(0,0,w,48)+[text(label,4,0,w-8,48,28,folioKey=key)])

    disc = []
    # Run-length encode the pixel art so the renderer only sees solid spans.
    for dy in range(-12,13):
        start, last = -12, None
        for dx in range(-12,14):
            r = dx*dx+dy*dy
            shade = None
            if r<=156:
                shade = "#414850" if r>=133 else "#d1d6db"
                if 28<r<133:
                    if abs(dx+dy)<3: shade="#ffffff"
                    elif abs(dx+dy)<5: shade="#b6cfe2"
                    elif abs(dx-dy)<4: shade="#b9c0c6"
                if r<=28: shade=accent
                if r<=8: shade="#53585c"
                if r<=4: shade="#ffffff"
            if shade!=last:
                if last: disc.append(rect(317+6*start,168+6*dy,6*(dx-start),6,last))
                start,last=dx,shade
    player_top=[dict(use="paper"),rect(0,0,640,55,accent),
                text("Music",17,0,260,55,36,"#ffffff","left"),
                text("=play.m.position",380,0,240,55,32,"#ffffff","right"),
                *panel(31,76,578,317),*disc,
                *pixel(164,166,note,4),*pixel(432,117,note,4),
                text("=play.m.title",49,253,542,57,39),
                rect(64,318,512,14,"#7b8189"),rect(66,320,508,10,"#ffffff"),
                rect(66,320,"=round(508*play.m.progress)",10,accent,visible="=play.m.progress>0"),
                text("=play.m.elapsed",64,337,130,43,31,muted,"left"),
                text("=play.m.duration",446,337,130,43,31,muted,"right"),
                bevel(0,412,640,68),rect(0,412,640,2,"#767a80"),
                text("=play.m.empty?'TF2   /   Folio   /   Sound Studio':play.m.state",8,416,624,55,33)]
    player_bot=[dict(use="paper"),rect(0,0,640,55,accent),
                text("Tracks",16,0,266,55,35,"#ffffff","left"),
                group([button(314,3,80,"<","left"),text("=play.m.number",396,0,146,55,30,"#ffffff"),
                       button(544,3,80,">","right")],"=play.m.paged"),
                text("Add MP3 files to the folder above.",6,125,628,86,32,visible="=play.m.empty"),
                *media_rows[:4],rect(0,420,640,60,accent),
                music_key(10,162,"B","Back"),music_key(184,162,"X","Stop"),
                music_key(358,272,"Y","=play.m.repeat?'Repeat one':'Play in order'")]
    # Pixel shapes avoid relying on media glyphs in the DS BIOS typeface.
    skip=["##......#","##....###","##..#####","##.######","##..#####","##....###","##......#"]
    for x,label,action,pattern in ((30,"Previous","prev",skip),(438,"Next","next",[s[::-1] for s in skip])):
        player_bot.append(dict(x=x,y=329,w=172,h=80,onTap="do:deck:"+action,
                               children=[*panel(0,0,172,80),*pixel(68,10,"/".join(pattern),4),
                                         text(label,4,40,164,35,28)]))
    play_icon="#..../##.../###../####./#####/####./###../##.../#...."
    pause_icon="/".join(["##.##"]*9)
    player_bot.append(dict(x=213,y=324,w=214,h=90,onTap="do:deck:transport",
                           children=[*panel(0,0,214,90),rect(6,6,202,78,accent),
                                     *[group([dict(dot,fill="#ffffff") for dot in pixel(95,10,icon,5)],visible)
                                       for icon,visible in ((play_icon,"=!play.m.playing"),(pause_icon,"=play.m.playing"))],
                                     text("=play.m.playing?'Pause':'Play'",4,51,206,33,29,"#ffffff")]))
    media_bot += [group(media_rows,"=play.m.page!=7"),music_key(10,135,"B","Back"),
                  group([music_key(157,135,"X","Stop"),music_key(303,168,"Y","Preview")],"=play.m.music"),
                  group([control(160,140,"X  Edit","x"),control(315,150,"Y  Delete","y")],"=play.m.page==5"),
                  group([music_key(483,147,"A","=play.m.action")],"=play.m.page!=7")]
    typing=[control(157,145,"Y  Case","y"),control(314,150,"X  Erase","x"),control(477,153,"R  Done","next")]
    for i,c in enumerate("QWERTYUIOPASDFGHJKL-ZXCVBNM  .0123456789"):
        x,y=12+62*(i%10),80+82*(i//10)
        if i==28: continue
        width=120 if i==27 else 58
        label=("=play.m.lower?'"+c.lower()+"':'"+c+"'") if c.isalpha() else ("Space" if c==" " else "é" if i==29 else c)
        typing.append(dict(x=x,y=y,w=width,h=71,onTap=f"do:deck:k{i:02d}",
                           children=[*panel(0,0,width,71),rect(4,4,width-8,63,accent,visible=f"=play.m.key=={i}"),
                                     text(label,0,0,width,71,35,f"=play.m.key=={i}?'#ffffff':'#24242a'")]))
    media_bot.append(group(typing,"=play.m.page==7"))
    hall_top=[dict(use="paper"),rect(0,0,640,55,accent),
              text("Achievement Hall",16,0,396,55,37,"#ffffff","left"),
              text("Nintendo DS",423,0,197,55,31,"#ffffff","right"),
              *panel(26,73,588,322),
              text("=play.h.title",41,79,558,57,38),
              rect(50,137,540,2,"#a8a9aa"),
              group(pixel(84,157,cup,6),"=play.h.cart==''"),
              dict(src="=play.h.cart",fit="contain",x=70,y=149,w=115,h=115,visible="=play.h.cart!=''"),
              text("=play.h.count",211,145,359,50,39),
              rect(221,198,339,17,"#73767a"),rect(223,200,335,13,"#ffffff"),
              rect(223,200,"=round(335*play.h.progress)",13,accent,visible="=play.h.progress>0"),
              text("=play.h.points",211,218,359,45,31,muted),rect(50,269,540,2,"#a8a9aa"),
              text("=play.h.badge",42,270,556,44,34,visible="=play.h.detail"),
              dict(text("=play.h.description",46,309,548,78,29,muted,visible="=play.h.detail"),wrap=True,maxLines=2),
              text("=play.h.hint",36,283,568,85,31,muted,visible="=!play.h.detail"),
              bevel(0,412,640,68),rect(0,412,640,2,"#767a80"),text("=play.h.status",7,417,626,54,30)]
    hall_bot=[dict(use="paper"),rect(0,0,640,55,accent),
              text("=play.h.detail?'Achievements':'My games'",16,0,286,55,35,"#ffffff","left"),
              button(314,3,80,"<","left"),text("=play.h.pages",396,0,146,55,30,"#ffffff"),
              button(544,3,80,">","right"),rect(0,420,640,60,accent),
              text("=play.h.detail?'No matches. Press X to filter.':'No DS games found.'",12,138,616,92,34,visible="=play.h.empty"),
              music_key(43,242,"B","Back"),group([music_key(355,242,"A","Select")],"=!play.h.detail"),
              group([music_key(355,242,"X","='Filter   '+play.h.filter")],"=play.h.detail")]
    for i in range(4):
        k=f"play.h.{i}"
        corner=[]
        for x in (0,559):
            for y in (0,59):
                corner += [rect(x,y+(15 if y else 0),21,6,accent),rect(x+(15 if x else 0),y,6,21,accent)]
        row=[*panel(0,0,580,80),
             dict(src="="+k+"i",x=18,y=12,w=56,h=56,fit="contain",visible=f"={k}i!=''"),
             group(pixel(20,14,cup,3),f"={k}i=='' && {k}s!='Locked'"),
             group(pixel(25,16,lock,3),f"={k}i=='' && {k}s=='Locked'"),
             text("="+k+"n",92,"=play.h.detail?2:12",348,54,32,ink,"left"),
             text("="+k+"p",93,44,320,30,25,muted,"left"),
             text("="+k+"s",440,0,121,80,27,f"={k}s=='Earned'?'#16633a':({k}s=='Pending'?'#8c4c11':'#475763')","right"),
             group(corner,f"=play.h.index=={i}")]
        hall_bot.append(dict(x=30,y=65+i*88,w=580,h=80,children=row,onTap=f"do:deck:{i}",visible=f"={k}n!=''"))
    for side, nodes, lab, review_nodes, switch in (("top",top,page,recap,upper),("bottom",bottom,keys,nav,lower)):
        home[side] = [group(home[side],"=!play.list"),
                      group(nodes,"=play.list && !play.lab && !play.review && !play.switcher && !play.sheet && !play.hall"),
                      group(hall_top if side=="top" else hall_bot,"=play.hall"),
                      group(lab,"=play.list && play.lab"),group(review_nodes,"=play.review"),
                      group(switch,"=play.switcher"),group(media_top if side=="top" else media_bot,"=play.sheet && !play.m.player"),
                      group(player_top if side=="top" else player_bot,"=play.sheet && play.m.player")]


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
           text("Nintendo DS", 0, 0, 225, 42, 32, "#ffffff"),
           text("=empty?'0 / 0':str(cursor+1)+' / '+str(count)", 436, 0, 194, 42, 31, "#ffffff"),
           rect(130, 442, 380, 28, "#787b83"), rect(133, 445, 374, 22, "#ffffff"),
           rect(138, 448, 364, 19, "#28292c"), rail, rect(0, 460, 640, 20, "#c2c3c7"),
           text("=empty.title", 20, 125, 600, 65, 39, visible="=empty"),
           text("=empty.hint", 35, 196, 570, 120, 29, visible="=empty", wrap=True, maxLines=3)]
    bottom = [dict(use="paper"), *bar, text("L", 0, 0, 50, 60, 35, "#ffffff", onTap="l"),
              text("R", 525, 0, 50, 60, 35, "#ffffff", onTap="r"),
              image("hardware/search", 578, 5, 50, 50, onTap="select")]
    tabs = (("All", "nds", 76), ("Favorites", "favorites", 140),
            ("Recent", "recently-played", 107), ("Collections", "collections", 152))
    if not classic:
        tabs = (("All games", "nds", 160), ("Favorites", "favorites", 160), ("Recent", "recently-played", 155))
    x = 50
    for name, shelf, width in tabs:
        active = "=sys.id=='" + shelf + "'"
        bottom += [plate(x, 6, width-2, 48, visible=active),
                   text(name, x, 6, width-2, 48, 27 if classic else 30, active+"?'#222222':'#ffffff'", onTap="do:shelf:"+shelf)]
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
        # The renderer centres the disk and the measured label together.
        btn["children"].append(text(label, 5, 0, 140, 48, 27, folioKey=key))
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
    if classic:
        theme["input"]["library"]["collections"]="shelf:collections"
    theme["input"]["library"].update(left="prev", right="next", l="shelf:prev", r="shelf:next",
                                     swipeLeft="next", swipeRight="prev", up="prevLetter", down="nextLetter")
    theme["behavior"].update(scrollMs=65, wrap=True, launchMs=620, cues={"insert": 420}, fps=60)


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
        required = set("home home-extra word ds seal warning prompt outline language language-focus language-ok plate grid focus help".split())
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
                    play_log(theme)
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
