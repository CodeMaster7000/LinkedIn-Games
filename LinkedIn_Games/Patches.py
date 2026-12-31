from __future__ import annotations
import argparse
import math
import random
import re
import secrets
import time
from dataclasses import dataclass,replace
LEVELS=('Easy','Medium','Hard')
LIMIT=1<<48
@dataclass(frozen=True)
class BoardID:
 mode:int
 level:int
 seed:int
 size:int=0
 def __post_init__(self):
  if self.level not in range(3):
   raise ValueError('Choose a valid Patchwork puzzle code and difficulty.')
  if not 0<=self.seed<LIMIT:
   raise ValueError('The seed must be between 0 and 281474976710655.')
  if self.size and self.size not in(6,7,8):
   raise ValueError('Only Patchwork has a custom size of 6, 7 or 8.')
 def code(self):
  head='P'+str(self.level+1)
  if self.size:
   head+=str(self.size)
  seed=f'{self.seed:012X}'
  return'-'.join((head,seed[:4],seed[4:8],seed[8:]))
 @classmethod
 def parse(cls,code:str):
  compact=re.sub('[\\s-]','',code.upper())
  m=re.fullmatch('(P)([123])([678]?)([A-F0-9]{12})',compact)
  if not m:
   raise ValueError('Use a full puzzle code, such as P2-0000-0000-002A.')
  return cls(2,int(m[2])-1,int(m[4],16),int(m[3]or 0))
@dataclass(frozen=True)
class Rect:
 top:int
 left:int
 bottom:int
 right:int
 @property
 def height(self)->int:
  return self.bottom-self.top+1
 @property
 def width(self)->int:
  return self.right-self.left+1
 @property
 def area(self)->int:
  return self.width*self.height
 @property
 def shape(self)->str:
  if self.height==self.width:
   return'square'
  return'tall'if self.height>self.width else'wide'
 def contains(self,row:int,col:int)->bool:
  return self.top<=row<=self.bottom and self.left<=col<=self.right
 def overlaps(self,other:Rect)->bool:
  return not(self.bottom<other.top or other.bottom<self.top or self.right<other.left or(other.right<self.left))
 def mask(self,size:int)->int:
  row_bits=(1<<self.width)-1
  return sum((row_bits<<row*size+self.left for row in range(self.top,self.bottom+1)))
 @classmethod
 def between(cls,start:tuple[int,int],end:tuple[int,int])->Rect:
  return cls(min(start[0],end[0]),min(start[1],end[1]),max(start[0],end[0]),max(start[1],end[1]))
@dataclass(frozen=True)
class Clue:
 row:int
 col:int
 area:int|None=None
 shape:str='any'
 def accepts(self,rect:Rect)->bool:
  return rect.contains(self.row,self.col)and(self.area is None or self.area==rect.area)and(self.shape=='any'or self.shape==rect.shape)
@dataclass(frozen=True)
class Puzzle:
 size:int
 clues:tuple[Clue,...]
 solution:tuple[Rect,...]
 seed:int=0
 difficulty:str='medium'
class SearchLimit(RuntimeError):
 pass
def solve(size:int,clues:tuple[Clue,...],limit:int=2,node_limit:int=30000)->list[tuple[Rect,...]]:
 if size<1 or limit<1 or node_limit<1:
  raise ValueError('Size, solution limit and node limit must be positive.')
 positions={(c.row,c.col)for c in clues}
 if len(positions)!=len(clues):
  raise ValueError('Clue positions must be distinct.')
 for c in clues:
  if not(0<=c.row<size and 0<=c.col<size):
   raise ValueError('Clue outside the board.')
  if c.shape not in{'any','square','tall','wide'}:
   raise ValueError('Unknown clue shape.')
  if c.area is not None and c.area<1:
   raise ValueError('Clue area must be positive.')
 candidates:list[tuple[int,Rect,int]]=[]
 columns:list[list[int]]=[[]for _ in range(len(clues)+size*size)]
 clue_bits=sum((1<<c.row*size+c.col for c in clues))
 for i,clue in enumerate(clues):
  for top in range(clue.row+1):
   for bottom in range(clue.row,size):
    height=bottom-top+1
    if clue.area is not None and clue.area%height:
     continue
    for left in range(clue.col+1):
     if clue.area is None:
      rights=range(clue.col,size)
     else:
      right=left+clue.area//height-1
      rights=(right,)if clue.col<=right<size else()
     for right in rights:
      rect=Rect(top,left,bottom,right)
      if not clue.accepts(rect):
       continue
      mask=rect.mask(size)
      if(mask&clue_bits).bit_count()!=1:
       continue
      idx=len(candidates)
      candidates.append((i,rect,mask))
      columns[i].append(idx)
      bits=mask
      while bits:
       bit=bits&-bits
       columns[len(clues)+bit.bit_length()-1].append(idx)
       bits^=bit
 solutions:list[tuple[Rect,...]]=[]
 chosen:dict[int,Rect]={}
 full=(1<<size*size)-1
 nodes=0
 def visit(occupied:int,used:int)->None:
  nonlocal nodes
  nodes+=1
  if nodes>node_limit:
   raise SearchLimit('Exact-cover search exhausted its node budget.')
  if occupied==full:
   if len(chosen)==len(clues):
    solutions.append(tuple((chosen[i]for i in range(len(clues)))))
   return
  best:list[int]|None=None
  for col,candidate_ids in enumerate(columns):
   covered=used>>col&1 if col<len(clues)else occupied>>col-len(clues)&1
   if covered:
    continue
   options=[idx for idx in candidate_ids if not candidates[idx][2]&occupied and(not used&1<<candidates[idx][0])]
   if not options:
    return
   if best is None or len(options)<len(best):
    best=options
    if len(best)==1:
     break
  for idx in best or():
   i,rect,mask=candidates[idx]
   chosen[i]=rect
   visit(occupied|mask,used|1<<i)
   del chosen[i]
   if len(solutions)>=limit:
    return
 visit(0,0)
 return solutions
def _partition(size:int,rng:random.Random)->list[Rect]:
 regions=[Rect(0,0,size-1,size-1)]
 target=max(6,size*size//4)
 while len(regions)<target:
  choices=[]
  for i,r in enumerate(regions):
   splits=[]
   for cut in range(r.top,r.bottom):
    a,b=(Rect(r.top,r.left,cut,r.right),Rect(cut+1,r.left,r.bottom,r.right))
    if min(a.area,b.area)>=2:
     splits.append((a,b))
   for cut in range(r.left,r.right):
    a,b=(Rect(r.top,r.left,r.bottom,cut),Rect(r.top,cut+1,r.bottom,r.right))
    if min(a.area,b.area)>=2:
     splits.append((a,b))
   if splits:
    choices.append((i,splits))
  if not choices:
   break
  i,splits=rng.choices(choices,weights=[regions[j].area for j,_ in choices])[0]
  a,b=rng.choice(splits)
  regions[i]=a
  regions.append(b)
 rng.shuffle(regions)
 return regions
def generate_puzzle(size:int=6,seed:int=0,difficulty:str='medium')->Puzzle:
 if size not in(6,7,8):
  raise ValueError('Choose board size 6, 7 or 8.')
 if difficulty not in('easy','medium','hard'):
  raise ValueError('Choose easy, medium or hard.')
 rng=random.Random(seed)
 for _ in range(60):
  regions=_partition(size,rng)
  clues=tuple((Clue(rng.randint(r.top,r.bottom),rng.randint(r.left,r.right),r.area,r.shape)for r in regions))
  try:
   found=solve(size,clues,node_limit=8000)
  except SearchLimit:
   continue
  if len(found)==1:
   break
 else:
  regions=[Rect(0,col,size-1,col)for col in range(size)]
  clues=tuple((Clue(0,col,size,'tall')for col in range(size)))
 steps=[(i,'shape')for i in range(len(clues))]
 if difficulty!='easy':
  steps+=[(i,'area')for i in range(len(clues))]
 rng.shuffle(steps)
 removal_budget={'easy':len(clues)//2,'medium':len(clues),'hard':2*len(clues)}[difficulty]
 removed=0
 for i,field in steps:
  if removed>=removal_budget:
   break
  candidate=list(clues)
  candidate[i]=replace(clues[i],**{field:None if field=='area'else'any'})
  try:
   unique=len(solve(size,tuple(candidate),node_limit=8000))==1
  except SearchLimit:
   unique=False
  if unique:
   clues=tuple(candidate)
   removed+=1
 return Puzzle(size,clues,tuple(regions),seed,difficulty)
class Patchwork:
 def __init__(self,puzzle:Puzzle):
  self.puzzle=puzzle
  self.placed:dict[int,Rect]={}
  self.history:list[dict[int,Rect]]=[]
 def validate(self,rect:Rect)->tuple[int|None,str]:
  n=self.puzzle.size
  if not(0<=rect.top<=rect.bottom<n and 0<=rect.left<=rect.right<n):
   return(None,'Keep the rectangle inside the board.')
  included=[i for i,c in enumerate(self.puzzle.clues)if rect.contains(c.row,c.col)]
  if len(included)!=1:
   return(None,'Each patch needs exactly one clue.')
  i=included[0]
  clue=self.puzzle.clues[i]
  if clue.area is not None and rect.area!=clue.area:
   return(None,f'This clue needs {clue.area} cells. You selected {rect.area}.')
  if clue.shape!='any'and rect.shape!=clue.shape:
   return(None,f'This clue needs a {clue.shape} patch.')
  if any((rect.overlaps(old)for old in self.placed.values())):
   return(None,'Patches cannot overlap. Click an existing patch to erase it.')
  return(i,'')
 def _remember(self)->None:
  self.history.append(self.placed.copy())
 def place(self,rect:Rect)->str:
  i,error=self.validate(rect)
  if error:
   return error
  self._remember()
  assert i is not None
  self.placed[i]=rect
  return''
 def erase(self,row:int,col:int)->bool:
  for i,rect in self.placed.items():
   if rect.contains(row,col):
    self._remember()
    del self.placed[i]
    return True
  return False
 def undo(self)->bool:
  if not self.history:
   return False
  self.placed=self.history.pop()
  return True
 def reset(self):
  self.placed.clear()
  self.history.clear()
 @property
 def covered(self)->int:
  return sum((r.area for r in self.placed.values()))
 @property
 def complete(self)->bool:
  return self.covered==self.puzzle.size**2
 def mistakes(self)->list[int]:
  return[i for i,r in self.placed.items()if r!=self.puzzle.solution[i]]
def make(spec):
 return Patchwork(generate_puzzle(spec.size or 6+spec.level,spec.seed,LEVELS[spec.level].lower()))
class Session:
 def __init__(self,spec):
  self.spec=spec
  self.game=make(spec)
  self.n=self.game.puzzle.size
  self.elapsed=0.0
  self.started=None
  self.hints=0
  self.tip=''
  self.bad=False
  self.mark=None
 def begin(self):
  if self.started is None and(not self.game.complete):
   self.started=time.monotonic()
 def pause(self):
  self.elapsed=self.seconds()
  self.started=None
 def seconds(self):
  return self.elapsed+(time.monotonic()-self.started if self.started is not None else 0)
 def clear(self):
  self.mark=None
  self.tip=''
  self.bad=False
BG='#f7f6f0'
WHITE='#ffffff'
INK='#172f2d'
DIM='#526763'
LINE='#d6dcd4'
FAINT='#e9ede6'
GREEN='#176551'
ALERT='#a7392d'
ACCENT='#326846'
COLOURS=(('#bce7d5','#1a7056'),('#ffe0ae','#91550a'),('#c9dffa','#285b91'),('#f5cecf','#99413d'),('#dfd5f8','#684998'),('#dce8aa','#5a701c'),('#bbe5e9','#22697c'),('#f9d3b2','#9a4e13'))
RULES=('Cover every cell with non-overlapping rectangles.','Drag between opposite corners. Each rectangle must contain exactly one clue. Click a placed rectangle to remove it.','A number gives the area in cells. A shape sets the proportions. A tall or wide box must be strictly taller or wider. A dot leaves both choices open.','A check identifies rectangles that would block the unique solution. A hint outlines the next patch or shows a misplaced one. Press Hint again to apply it.','Move with arrows. Press Space at each corner to draw, or Delete to erase.')
class Gridroom:
 def __init__(self,root,spec):
  import tkinter as tk
  import tkinter.font as font
  self.tk,self.root,self.font=(tk,root,font)
  self.family=next((f for f in('Inter','Avenir Next','Segoe UI','Helvetica','DejaVu Sans','Arial')if f in font.families(root)),'TkDefaultFont')
  self.fonts={}
  root.title('Gridroom  ·  Patchwork')
  root.configure(bg=BG)
  root.minsize(710,525)
  sw,sh=(root.winfo_screenwidth(),root.winfo_screenheight())
  fac=min(1.08,(sw-32)/1000,(sh-85)/740)
  w,h=(int(1000*fac),int(740*fac))
  root.geometry(f'{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 2 - 15)}')
  self.cv=tk.Canvas(root,bg=BG,bd=0,highlightthickness=0,takefocus=True)
  self.cv.pack(fill='both',expand=True)
  self.scale,self.dx,self.dy=(1.0,0.0,0.0)
  self.recent=set()
  self.seen=set()
  self.buttons=[]
  self.hover=None
  self.down=None
  self.keyboard=False
  self.modal=False
  self.ready=False
  self.cv.bind('<Configure>',self.resize)
  self.cv.bind('<ButtonPress-1>',self.press)
  self.cv.bind('<B1-Motion>',self.drag)
  self.cv.bind('<ButtonRelease-1>',self.release)
  self.cv.bind('<Motion>',self.motion)
  self.cv.bind('<Leave>',self.leave)
  self.cv.bind('<Button-3>',self.cancel)
  root.bind('<KeyPress>',self.key)
  self.load_board(spec)
  self.cv.focus_set()
  self.tick()
 def cancel_gesture(self):
  self.anchor=self.focus=self.selected=self.down=None
  self.trace=[]
 @staticmethod
 def signature(session):
  game=session.game
  return(game.puzzle.size,frozenset(game.puzzle.clues))
 def load_board(self,spec,fresh=False):
  board=Session(spec)
  if fresh:
   for _ in range(24):
    if self.signature(board)not in self.seen:
     break
    spec=replace(spec,seed=self.fresh_seed())
    board=Session(spec)
  self.s=board
  self.game,self.n=(board.game,board.n)
  self.seen.add(self.signature(board))
  self.recent.add(spec.seed)
  self.accent=ACCENT
  self.cancel_gesture()
  self.cursor=0
  self.keyboard=False
  self.hover=None
  self.draw()
 def fresh_seed(self):
  while True:
   seed=secrets.randbits(48)
   if seed not in self.recent:
    return seed
 def new(self,level=None):
  spec=self.s.spec
  self.load_board(replace(spec,level=spec.level if level is None else level,seed=self.fresh_seed()),fresh=True)
 def resize(self,e):
  if e.width<50 or e.height<50:
   return
  self.scale=min(e.width/1000,e.height/740)
  self.dx,self.dy=((e.width-1000*self.scale)/2,(e.height-740*self.scale)/2)
  self.fonts.clear()
  self.ready=True
  self.draw()
 def coords(self,*vals):
  return[v*self.scale+(self.dx if not k%2 else self.dy)for k,v in enumerate(vals)]
 def point(self,e):
  return((e.x-self.dx)/self.scale,(e.y-self.dy)/self.scale)
 def face(self,px,bold):
  key=(round(px*self.scale),bold)
  if key not in self.fonts:
   self.fonts[key]=self.font.Font(root=self.root,family=self.family,size=-max(8,key[0]),weight='bold'if bold else'normal')
  return self.fonts[key]
 def label(self,x,y,text,size=16,fill=INK,bold=False,anchor='center',width=None,fit=None,**kw):
  face=self.face(size,bold)
  if fit is not None:
   while size>9 and face.measure(str(text))>fit*self.scale:
    size-=1
    face=self.face(size,bold)
  return self.cv.create_text(*self.coords(x,y),text=text,anchor=anchor,font=face,fill=fill,width=0 if width is None else width*self.scale,**kw)
 def box(self,x,y,w,h,fill,r=0,border=None,weight=1,**kw):
  opts=dict(fill=fill,outline=border or'',width=max(1,weight*self.scale),**kw)
  if r==0:
   return self.cv.create_rectangle(*self.coords(x,y,x+w,y+h),**opts)
  r=min(w/2,h/2,r)
  path=(x+r,y,x+w-r,y,x+w,y,x+w,y+r,x+w,y+h-r,x+w,y+h,x+w-r,y+h,x+r,y+h,x,y+h,x,y+h-r,x,y+r,x,y)
  return self.cv.create_polygon(*self.coords(*path),smooth=True,splinesteps=20,**opts)
 def circle(self,x,y,r,fill,border='',weight=1):
  self.cv.create_oval(*self.coords(x-r,y-r,x+r,y+r),fill=fill,outline=border,width=max(1,self.scale*weight))
 def stroke(self,xy,colour,weight=1,**kw):
  self.cv.create_line(*self.coords(*xy),fill=colour,width=max(1,weight*self.scale),capstyle='round',joinstyle='round',**kw)
 def icon(self,kind,x,y,col,k=1.0):
  def line(*pts):
   self.stroke([v*k+(x if i%2==0 else y)for i,v in enumerate(pts)],col,1.9*k)
  if kind=='undo':
   line(-2,-6,-8,-1,-2,4)
   line(-7,-1,2,-1,5,0,7,3,7,6)
  elif kind=='hint':
   self.circle(x,y-2*k,5.8*k,'',col,1.8*k)
   line(-2,6,2,6)
   line(-1,9,1,9)
  elif kind=='check':
   line(-7,0,-2,5,7,-5)
  elif kind=='reset':
   line(-7,-6,-7,0,-1,0)
   self.cv.create_arc(*self.coords(x-7*k,y-7*k,x+7*k,y+7*k),start=205,extent=309,outline=col,style='arc',width=max(1,1.8*k*self.scale))
  elif kind=='plus':
   line(-6,0,6,0)
   line(0,-6,0,6)
  elif kind=='help':
   self.circle(x,y,8*k,'',col,1.6)
   self.label(x,y,'?',12*k,col,True)
  elif kind=='code':
   self.box(x-7*k,y-7*k,10*k,11*k,'',1.5,col,1.4)
   self.box(x-3*k,y-3*k,10*k,11*k,WHITE,1.5,col,1.4)
  elif kind=='time':
   self.circle(x,y,7*k,'',col,1.6)
   line(0,-4,0,0,3,2)
  elif kind=='star':
   pts=[]
   for j in range(10):
    angle=(j/5-0.5)*math.pi
    d=(10 if not j%2 else 4.8)*k
    pts.extend((x+d*math.cos(angle),y+d*math.sin(angle)))
   self.cv.create_polygon(*self.coords(*pts),fill=col,outline='')
 def button(self,name,text,x,y,w,h,action,*,style='normal',icon=None,disabled=False,size=15):
  over=self.hover==name and(not disabled)
  fg,bg,edge=(INK,WHITE,LINE)
  if style=='primary':
   bg,fg,edge=('#225448'if over else INK,WHITE,None)
  elif style=='current':
   bg,fg,edge=(self.accent,WHITE,None)
  elif style=='tab':
   bg,fg,edge=(FAINT if over else BG,DIM,None)
  elif style=='plain':
   bg,fg,edge=(FAINT if over else WHITE,DIM,None)
  elif style=='segment':
   bg,fg,edge=('#dfe5de'if over else FAINT,INK,None)
  elif over:
   bg,edge=(FAINT,'#9eafa4')
  if disabled:
   fg,bg,edge=('#98a6a0',BG,LINE)
  self.box(x,y,w,h,bg,10,edge)
  cx=x+w/2
  if icon:
   tw=self.face(size,True).measure(text)/self.scale
   self.icon(icon,cx-tw/2-6,y+h/2,fg,0.91)
   cx+=12
  self.label(cx,y+h/2,text,size,fg,True,fit=w-(35 if icon else 8))
  if not disabled:
   self.buttons.append((name,x,y,w,h,action))
 def button_at(self,x,y):
  return next((b for b in reversed(self.buttons)if b[1]<=x<b[1]+b[3]and b[2]<=y<b[2]+b[4]),None)
 def time_text(self):
  value=int(self.s.seconds())
  return f'{value // 60:02d}:{value % 60:02d}'
 def tick(self):
  if self.ready:
   self.cv.itemconfigure('timer',text=self.time_text())
  self.root.after(300,self.tick)
 def draw(self):
  if not self.ready:
   return
  g,s=(self.game,self.s)
  self.buttons=[]
  self.cv.delete('all')
  self.box(40,28,16,16,'#f2a471',4)
  self.box(60,28,16,36,'#1b6256',4)
  self.box(40,48,16,16,'#618ab7',4)
  self.label(88,46,'Gridroom',25,INK,True,'w')
  self.button('help','How to play',823,25,137,42,self.help,icon='help',style='tab')
  self.stroke((40,90,960,90),LINE)
  self.box(40,112,558,589,WHITE,22,LINE)
  self.icon('time',74,144,DIM)
  self.label(91,144,self.time_text(),15,INK,True,'w',tags='timer')
  self.button('code',s.spec.code(),355,125,228,38,self.code_dialog,icon='code',style='plain',size=14)
  self.x0,self.y0,self.side=(73,175,492)
  self.step=self.side/self.n
  self.draw_patches()
  if self.keyboard:
   self.ring(self.cursor,INK,2,2,dashed=True)
  self.label(636,133,'Patchwork',38,INK,True,'w')
  self.label(958,137,f'{self.n} × {self.n}',16,DIM,True,'e')
  self.label(638,170,RULES[0],17,DIM,False,'nw',width=321)
  self.box(636,234,324,48,FAINT,12)
  for i,level in enumerate(LEVELS):
   self.button('level'+str(i),level,640+i*106,238,104,40,lambda i=i:self.pick_level(i),style='current'if s.spec.level==i else'segment')
  self.side_panel()
  if g.complete:
   self.box(636,490,324,52,'#dcefe1',12)
   self.icon('check',659,516,GREEN)
   msg='Solved!  '+self.time_text()+f'  •  {s.hints} hint'+(''if s.hints==1 else's')
   self.label(679,516,msg,16,GREEN,True,'w',fit=271)
  else:
   self.label(637,513,self.status_text(),15,ALERT if s.bad else INK,False,'w',width=320)
  for i,(name,title,act,icon)in enumerate((('undo','Undo',self.undo,'undo'),('hint','Hint',self.hint,'hint'),('reset','Restart',self.reset,'reset'),('check','Check',self.check,'check'))):
   off=name=='undo'and(not g.history)or(name in('hint','check')and g.complete)
   self.button(name,title,636+167*(i%2),551+47*(i//2),157,40,act,icon=icon,disabled=off)
  self.button('new','New puzzle',636,650,324,51,self.new,style='primary',icon='plus',size=17)
  self.label(42,720,'Click the puzzle code to copy or replay a board.',13,DIM,False,'w')
  self.label(958,720,'N   New puzzle       H   Hint       U   Undo',13,DIM,False,'e')
 def status_text(self):
  if self.anchor is not None and self.focus is not None:
   r=self.rect()
   return f'{r.width} wide × {r.height} high  =  {r.area} cells'
  return self.s.tip or'Drag from corner to corner. Click a patch to erase it.'
 def side_panel(self):
  g,s=(self.game,self.s)
  self.box(636,302,324,175,WHITE,15,LINE)
  self.label(656,329,'Cells covered',16,DIM,True,'w')
  self.label(939,329,f'{g.covered} / {self.n * self.n}',18,self.accent,True,'e')
  self.stroke((656,352,940,352),LINE)
  self.label(664,379,'6',17,INK,True)
  self.label(685,379,'Exactly six cells',15,INK,False,'w')
  for k,(shape,title)in enumerate((('square','Square'),('wide','Wide'),('tall','Tall'))):
   self.shape(664+k*102,411,shape,17)
   self.label(683+k*102,411,title,14,INK,False,'w')
  self.circle(664,445,3.8,INK)
  self.label(685,445,'Any size or proportion',15,INK,False,'w')
 def center(self,cell):
  r,c=divmod(cell,self.n)
  return(self.x0+(c+0.5)*self.step,self.y0+(r+0.5)*self.step)
 def cell_at(self,x,y):
  c=math.floor((x-self.x0)/self.step)
  r=math.floor((y-self.y0)/self.step)
  if 0<=r<self.n and 0<=c<self.n:
   return r*self.n+c
  return None
 def ring(self,cell,color,thick,inset,dashed=False):
  x,y=self.center(cell)
  d=self.step-2*inset
  self.box(x-d/2,y-d/2,d,d,'',10,color,thick,**{'dash':(4,3)}if dashed else{})
 def rect(self):
  return Rect.between(divmod(self.anchor,self.n),divmod(self.focus,self.n))
 def region(self,r,margin,fill,edge,weight=2,dashed=False):
  a,b,d=(self.x0,self.y0,self.step)
  self.box(a+r.left*d+margin,b+r.top*d+margin,r.width*d-2*margin,r.height*d-2*margin,fill,7,edge,weight,**{'dash':(6,4)}if dashed else{})
 def shape(self,x,y,shape,size,color=INK):
  w,h={'tall':(0.55,1.12),'wide':(1.12,0.55),'square':(0.88,0.88)}[shape]
  self.box(x-size*w/2,y-size*h/2,size*w,size*h,'',1.5,color,1.9)
 def draw_patches(self):
  g,s,d=(self.game,self.s,self.step)
  x,y=(self.x0,self.y0)
  self.box(x,y,self.side,self.side,'#fcfcf8',0,'#9eafa4',1.5)
  for i in range(1,self.n):
   self.stroke((x+i*d,y,x+i*d,y+self.side),LINE)
   self.stroke((x,y+i*d,x+self.side,y+i*d),LINE)
  for i,r in g.placed.items():
   self.region(r,2.4,*COLOURS[i%len(COLOURS)])
   for row in range(r.top+1,r.bottom+1):
    for col in range(r.left+1,r.right+1):
     self.circle(x+col*d,y+row*d,1.8,COLOURS[i%len(COLOURS)][1])
  if s.mark:
   tag,rects=s.mark
   for rect in rects:
    color=GREEN if tag=='put'else ALERT
    self.region(rect,5,'',color,3,True)
  if self.anchor is not None and self.focus is not None:
   r=self.rect()
   error=g.validate(r)[1]
   self.region(r,3,'',ALERT if error else GREEN,3,True)
  for i,clue in enumerate(g.puzzle.clues):
   x,y=self.center(clue.row*self.n+clue.col)
   if i in g.placed:
    shade,ink=COLOURS[i%len(COLOURS)]
   else:
    shade,ink=('#e7ede6',INK)
   self.circle(x,y,d*0.338,WHITE if i in g.placed else shade)
   icon=clue.shape!='any'
   if clue.area is not None:
    self.label(x,y-d*0.1 if icon else y,str(clue.area),round(d*(0.25 if icon else 0.29)),ink,True)
   if icon:
    dy=d*0.145 if clue.area is not None else 0
    self.shape(x,y+dy,clue.shape,d*(0.157 if dy else 0.28),ink)
   elif clue.area is None:
    self.circle(x,y,4.5,ink)
 def pick_level(self,i):
  if i!=self.s.spec.level:
   self.new(i)
 def dialog(self,title):
  tk=self.tk
  self.cancel_gesture()
  self.draw()
  self.s.pause()
  self.modal=True
  top=tk.Toplevel(self.root)
  top.title(title)
  top.configure(bg=WHITE)
  top.resizable(False,False)
  top.transient(self.root)
  top.grab_set()
  top.bind('<Escape>',lambda e:top.destroy())
  body=tk.Frame(top,padx=26,pady=23,bg=WHITE)
  body.pack(fill='both',expand=True)
  tk.Label(body,text=title,bg=WHITE,fg=INK,font=self.face(22,True)).pack(anchor='w',pady=(0,12))
  return(top,body)
 def show_dialog(self,top):
  top.update_idletasks()
  x=self.root.winfo_rootx()+(self.root.winfo_width()-top.winfo_reqwidth())//2
  y=self.root.winfo_rooty()+(self.root.winfo_height()-top.winfo_reqheight())//2
  top.geometry(f'+{max(0, x)}+{max(0, y)}')
  self.root.wait_window(top)
  self.modal=False
  self.cv.focus_set()
  if self.s.elapsed:
   self.s.begin()
 def explain(self,body,msg,bold=False):
  self.tk.Label(body,text=msg,bg=WHITE,fg=INK if bold else DIM,font=self.face(15,bold),wraplength=int(425*self.scale),justify='left').pack(anchor='w',pady=(0,12))
 def help(self):
  from tkinter import ttk
  top,body=self.dialog('How to play '+'Patchwork')
  for i,line in enumerate(RULES):
   self.explain(body,line,not i)
  self.explain(body,'Restart clears this attempt. You can load the same starting board again with its code.')
  ttk.Button(body,text='Got it',command=top.destroy).pack(anchor='e')
  self.show_dialog(top)
 def code_dialog(self):
  from tkinter import ttk
  top,body=self.dialog('Puzzle code')
  self.explain(body,'Copy this code to share the starting board, or paste another code to play it. Loading starts a fresh attempt on the chosen board.')
  entry=ttk.Entry(body,width=27,font=self.face(17,True))
  entry.pack(fill='x',pady=5)
  entry.insert(0,self.s.spec.code())
  entry.selection_range(0,'end')
  entry.focus_set()
  msg=self.tk.StringVar()
  self.tk.Label(body,textvariable=msg,fg=DIM,bg=WHITE,font=self.face(13,False),wraplength=360).pack(anchor='w',pady=8)
  def copy():
   self.root.clipboard_clear()
   self.root.clipboard_append(self.s.spec.code())
   msg.set('Current board code copied.')
  def load(event=None):
   try:
    spec=BoardID.parse(entry.get())
   except ValueError as exc:
    msg.set(str(exc))
    return
   top.destroy()
   self.load_board(spec)
  entry.bind('<Return>',load)
  ttk.Button(body,text='Copy current code',command=copy).pack(side='left')
  ttk.Button(body,text='Load board',command=load).pack(side='right')
  self.show_dialog(top)
 def motion(self,e):
  button=self.button_at(*self.point(e))
  new=button[0]if button else None
  if self.hover!=new:
   self.hover=new
   self.cv.configure(cursor='hand2'if new else'')
   self.draw()
 def leave(self,event):
  if self.hover:
   self.hover=None
   self.draw()
 def cancel(self,e=None):
  self.cancel_gesture()
  self.s.clear()
  self.draw()
 def tell(self,text,bad=False):
  self.s.tip,self.s.bad=(text,bad)
  self.draw()
 def press(self,e):
  if self.modal:
   return
  self.cv.focus_set()
  x,y=self.point(e)
  button=self.button_at(x,y)
  if button:
   self.down=button
   return
  cell=self.cell_at(x,y)
  if cell is None or self.game.complete:
   return
  if self.keyboard and self.selected is None:
   self.cancel_gesture()
  self.keyboard=False
  self.s.begin()
  self.cursor=cell
  self.pointer(cell)
  self.draw()
 def pointer(self,cell):
  self.anchor=self.focus=cell
 def drag(self,e):
  if self.down or self.anchor is None or self.keyboard:
   return
  cell=self.cell_at(*self.point(e))
  if cell==self.focus:
   return
  self.focus=cell
  if cell is not None:
   self.cursor=cell
  self.draw()
 def release(self,e):
  x,y=self.point(e)
  if self.down:
   b=self.down
   self.down=None
   button=self.button_at(x,y)
   if button and button[0]==b[0]:
    self.hover=None
    self.cv.configure(cursor='')
    b[-1]()
   return
  if self.anchor is None or self.keyboard:
   return
  cell=self.cell_at(x,y)
  if cell is None:
   self.cancel_gesture()
   self.tell('Selection cancelled.')
   return
  origin=self.anchor
  self.focus=cell
  self.cursor=cell
  self.place()
 def place(self):
  g=self.game
  r=self.rect()
  self.cancel_gesture()
  if r.area==1 and g.erase(r.top,r.left):
   self.after_move('Patch removed.')
   return
  err=g.place(r)
  if err:
   self.tell(err,True)
  else:
   self.after_move()
 def after_move(self,text=''):
  self.s.clear()
  if self.game.complete:
   self.s.pause()
  elif self.s.elapsed:
   self.s.begin()
  self.tell(text)
 def undo(self):
  self.cancel_gesture()
  if self.game.undo():
   self.after_move('Move undone.')
  else:
   self.s.clear()
   self.tell('No moves to undo.')
 def reset(self):
  self.cancel_gesture()
  self.game.reset()
  self.s.clear()
  self.s.started=None
  self.s.elapsed=self.s.hints=0
  self.tell('Same board, fresh attempt.')
 def check(self):
  self.cancel_gesture()
  g,s=(self.game,self.s)
  if g.complete:
   self.draw()
   return
  s.clear()
  bad=g.mistakes()
  if bad:
   s.mark=('bad',tuple((g.placed[i]for i in bad)))
   self.tell('The red outlines show patches that need changing.',True)
  else:
   self.tell('All placed patches fit the solution.')
 def hint(self):
  self.cancel_gesture()
  s,g=(self.s,self.game)
  if g.complete:
   return
  s.begin()
  s.hints+=1
  if s.mark and s.mark[0]in('put','erase'):
   task,(r,)=s.mark
   if task=='put':
    g.place(r)
   else:
    g.erase(r.top,r.left)
   self.after_move('Hint applied.')
  elif g.mistakes():
   s.mark=('erase',(g.placed[g.mistakes()[0]],))
   self.tell('Remove the red patch, or press Hint again to erase it.')
  else:
   r=min((r for i,r in enumerate(g.puzzle.solution)if i not in g.placed),key=lambda r:r.area)
   s.mark=('put',(r,))
   self.tell('Draw the green outline, or press Hint again to place it.')
 def key(self,e):
  if self.modal:
   return
  key=e.keysym.lower()
  if key=='escape':
   self.cancel()
   return
  shortcuts={'h':self.hint,'u':self.undo,'r':self.reset,'n':self.new,'l':self.code_dialog,'c':self.check,'question':self.help}
  if key=='z'and e.state&(4|8):
   self.undo()
   return
  if key in shortcuts:
   shortcuts[key]()
   return
  if self.game.complete:
   return
  if key not in('left','right','up','down','space','return','backspace','delete'):
   return
  if not self.keyboard and self.anchor is not None:
   self.cancel_gesture()
  self.keyboard=True
  changes={'left':(0,-1),'right':(0,1),'up':(-1,0),'down':(1,0)}
  if key in changes:
   dr,dc=changes[key]
   r,c=divmod(self.cursor,self.n)
   if not(0<=r+dr<self.n and 0<=c+dc<self.n):
    return
   cell=(r+dr)*self.n+c+dc
   if self.anchor is not None:
    self.focus=cell
   self.cursor=cell
  elif key in('space','return'):
   self.s.begin()
   if self.anchor is not None:
    self.place()
   else:
    self.anchor=self.focus=self.cursor
  else:
   self.cancel_gesture()
   if self.game.erase(*divmod(self.cursor,self.n)):
    self.after_move('Patch removed.')
  self.draw()
  return'break'
def self_test():
 import unittest
 class EngineTests(unittest.TestCase):
  def test_codes(self):
   for m in(2,):
    for level in range(3):
     for seed in(0,1,500,LIMIT-1):
      spec=BoardID(m,level,seed,8)
      self.assertEqual(BoardID.parse(spec.code().lower()),spec)
   for code in('P2-1234','F4-0000-0000-0000','X1BBBBCCCCDDDD','F16-0123-4567-89AB'):
    with self.assertRaises(ValueError):
     BoardID.parse(code)
  def test_patch_solver(self):
   self.assertEqual(len(solve(2,(Clue(0,0,4),))),1)
   self.assertEqual(len(solve(2,(Clue(0,0,2),Clue(1,1,2)))),2)
   self.assertEqual(solve(2,(Clue(0,0,3),)),[])
   with self.assertRaises(SearchLimit):
    solve(2,(Clue(0,0,4),),node_limit=1)
   with self.assertRaises(ValueError):
    solve(2,(Clue(0,0),Clue(0,0)))
  def test_patch_constraints(self):
   g=Patchwork(Puzzle(3,(Clue(0,0,shape='wide'),Clue(2,2,6)),(Rect(0,0,0,2),Rect(1,0,2,2))))
   for bad in(Rect(-1,0,0,0),Rect(0,0,2,2),Rect(1,0,1,1),Rect(0,0,2,0),Rect(2,2,2,2)):
    self.assertTrue(g.place(bad))
   self.assertFalse(g.history)
   self.assertEqual(g.place(Rect(0,0,0,1)),'')
   self.assertEqual(g.mistakes(),[0])
   self.assertIn('overlap',g.place(Rect(0,1,2,2)))
   self.assertTrue(g.erase(0,1))
   self.assertTrue(g.undo())
   self.assertEqual(g.covered,2)
  def test_unique_patchwork(self):
   for n in(6,7,8):
    for level in range(3):
     for seed in(3,7,42):
      g=make(BoardID(2,level,seed,n))
      p=g.puzzle
      self.assertEqual(solve(n,p.clues),[p.solution])
      for r in p.solution:
       self.assertEqual(g.place(r),'')
      self.assertTrue(g.complete)
      self.assertFalse(g.mistakes())
      g.reset()
      self.assertFalse(g.complete)
  def test_repeatable(self):
   for level in range(3):
    for mode in(2,):
     key=BoardID(mode,level,165)
     a,b=(make(key),make(BoardID.parse(key.code())))
     self.assertEqual(a.puzzle,b.puzzle)
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(EngineTests)
 return unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
def main():
 ap=argparse.ArgumentParser(description='Gridroom | Patchwork')
 ap.add_argument('--difficulty',choices=('easy','medium','hard'),default='medium')
 ap.add_argument('--size',type=int,choices=(6,7,8),default=0,help='Optional fixed Patchwork size. Defaults to 6, 7 or 8 by level.')
 ap.add_argument('--seed',type=int,help='A non-negative integer below 2**48.')
 ap.add_argument('--code',help='Replay a complete board code. Overrides the other settings.')
 ap.add_argument('--self-test',action='store_true',help='Run engine tests without a display.')
 args=ap.parse_args()
 if args.self_test:
  return 0 if self_test()else 1
 try:
  if args.code:
   spec=BoardID.parse(args.code)
  else:
   spec=BoardID(2,LEVELS.index(args.difficulty.title()),args.seed if args.seed is not None else secrets.randbits(48),args.size)
 except ValueError as exc:
  ap.error(str(exc))
 try:
  import tkinter as tk
 except ImportError:
  ap.exit(1,'Gridroom requires Python with Tkinter. On Debian or Ubuntu install python3-tk.\n')
 try:
  root=tk.Tk()
 except tk.TclError as exc:
  ap.exit(1,f'Gridroom needs a graphical desktop and Tk. {exc}\n')
 Gridroom(root,spec)
 root.mainloop()
 return 0
if __name__=='__main__':
 raise SystemExit(main())