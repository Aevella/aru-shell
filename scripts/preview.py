"""Draw the README trace from the pinned Git catalog. macOS, Pillow, Python >=3.10."""
import json
import sys
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont
from aru_shell import ToolCLI

rows = json.loads(Path(sys.argv[1]).read_text())["tools"]
cli = ToolCLI(rows)
native = next(t for t in rows if t['name'] == 'git_show')
schema = json.dumps(native['inputSchema'], indent=2).splitlines()
line = next(x for x in cli.menu.splitlines() if x.startswith("git_show ")).split(" ·")[0]
command = "aru git_show --repo_path /demo --revision HEAD"
call = cli.parse(command)
assert call.arguments == {"repo_path": "/demo", "revision": "HEAD"}
colors = ["#121722","#1e2635","#344052","#a6b4cb","#f7f6ee","#93f5c5","#f6b490"]
bg, panel, rule, dim, white, mint, peach = colors

@lru_cache(None)
def font(size, mono, bold):
    family = 'Menlo' if mono else 'HelveticaNeue'
    return ImageFont.truetype('/System/Library/Fonts/'+family+'.ttc', size, index=int(bold))


def write(x, y, s, size=20, fill=white, mono=True, bold=False):
    f = font(size, mono, bold)
    assert x + f.getlength(s) < 1192, s
    d.text((x,y),s,font=f,fill=fill,anchor='lt')


def box(x,y,w,h,c):
    d.rounded_rectangle((x,y,x+w,y+h),12,c)


def frame(i):
    global d
    im = Image.new('RGB',(1200,604),bg)
    d = ImageDraw.Draw(im)
    write(48,40,"Aru Shell",46,white,False,True)
    write(910,54,"MCP   /   GIT     01",19,mint)
    box(44,122,442,415,panel)
    write(70,150,"14 functions",26,white,False,True)
    write(315,155,"git_show",19,peach)
    d.line((70,195,460,195),rule,2)
    for j,s in enumerate(schema[:12]):
        if len(s)>32: s=s[:30]+'…'
        write(69,217+24*j,s,18,mint if '"revision"' in s or '"repo_path"' in s else dim)
    write(532,150,"One command menu",26,white,False,True)
    for n,action in enumerate(["git_log", "git_show", "git_status"]):
        s=next(x for x in cli.menu.splitlines() if x.startswith(action+" ")).split(" ·")[0]
        write(533,213+34*n,s,19,mint if n==1 else dim)
    write(533,333,"MODEL CALL",16,peach)
    text=command[:max(0, i*2)]
    write(533,365,text+("▏" if len(text)<len(command) else ""),21,white)
    box(528,422,625,112,panel)
    if i>=25:
        write(549,444,"→  "+call.name,21,mint,True,True)
        write(549,484,json.dumps(call.arguments),20)
    else:
        write(550,462,"Waiting for the command…",20,dim)
    write(48,562,"Schema and menu excerpts",17,dim,False)
    write(532,562,"Validated locally. Your app decides whether to run it.",18,dim,False)
    return im

frames=[frame(i) for i in [25,0,*range(1,24),25]]
frames[0].save(sys.argv[2],save_all=True,append_images=frames[1:],duration=[1400,500]+[90]*23+[1800],loop=0,optimize=True)
