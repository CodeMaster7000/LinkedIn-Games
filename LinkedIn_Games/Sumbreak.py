from __future__ import annotations
import argparse
import math
import random
import re
import secrets
import time
from dataclasses import dataclass,replace
from functools import lru_cache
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
   raise ValueError('Choose a valid Fuse puzzle code and difficulty.')
  if not 0<=self.seed<LIMIT:
   raise ValueError('The seed must be between 0 and 281474976710655.')
  if self.size:
   raise ValueError('Board size is determined by difficulty.')
 def code(self):
  head='F'+str(self.level+1)
  seed=f'{self.seed:012X}'
  return'-'.join((head,seed[:4],seed[4:8],seed[8:]))
 @classmethod
 def parse(cls,code:str):
  compact=re.sub('[\\s-]','',code.upper())
  m=re.fullmatch('(F)([123])([678]?)([A-F0-9]{12})',compact)
  if not m:
   raise ValueError('Use a full puzzle code, such as F2-0000-0000-002A.')
  return cls(0,int(m[2])-1,int(m[4],16),int(m[3]or 0))
@lru_cache(maxsize=12)
def neighbours(n):
 return tuple((tuple((r*n+c for r,c in((i//n-1,i%n),(i//n+1,i%n),(i//n,i%n-1),(i//n,i%n+1))if 0<=r<n and 0<=c<n))for i in range(n*n)))
Tile=int|tuple[str,int]
State=tuple[Tile,...]
Move=tuple[int,int]
def combine(a:Tile,b:Tile):
 if not a or not b:
  return 0
 if isinstance(a,tuple):
  a,b=(b,a)
 if isinstance(a,tuple):
  return 0
 if isinstance(b,tuple):
  op,k=b
  return a+k if op=='+'else a*k
 return 2*a if a==b else 0
def merged(board:State,n:int,src:int,dst:int)->State|None:
 if not(0<=src<n*n and dst in neighbours(n)[src]):
  return None
 value=combine(board[src],board[dst])
 if not value:
  return None
 new=list(board)
 new[src],new[dst]=(0,value)
 return tuple(new)
def fuse_moves(board,n):
 for src,val in enumerate(board):
  if val:
   for dst in neighbours(n)[src]:
    if combine(val,board[dst]):
     yield(src,dst)
def fuse_board(level,seed):
 rng=random.Random(seed)
 n=(4,4,5)[level]
 count=rng.randint(*((9,12),(13,16),(18,21))[level])
 adj=neighbours(n)
 for _ in range(120):
  goal=rng.randrange(n*n)
  board=[0]*(n*n)
  board[goal]=rng.choice(((16,24,32,40,48,64),(32,48,64,80,96,128),(64,96,128,160,192,256))[level])
  reverse=[]
  wild=0
  max_wild=(rng.randrange(2),2,4)[level]
  while len(reverse)<count-1:
   options=[(i,j)for i,v in enumerate(board)if type(v)is int and v>=2 and(v%2==0 or wild<max_wild)for j in adj[i]if not board[j]]
   if not options:
    break
   dst,src=rng.choices(options,weights=[board[i]**0.74 for i,j in options])[0]
   total=board[dst]
   if wild<max_wild and(total%2 or rng.random()<0.15):
    wild+=1
    divisors=[k for k in(2,3,4)if total%k==0 and total>k]
    if divisors and rng.random()<0.5:
     k=rng.choice(divisors)
     a,b=(total//k,('×',k))
    else:
     k=rng.randint(1,min(5,total-1))
     a,b=(total-k,('+',k))
    if rng.random()<0.5:
     a,b=(b,a)
   else:
    a=b=total//2
   board[dst],board[src]=(a,b)
   reverse.append((src,dst))
  if len(reverse)==count-1 and wild>=level:
   factor=rng.choice((1,1,2,3,4,5,7,9))if level==0 else 1
   for i,tile in enumerate(board):
    if isinstance(tile,int):
     board[i]=tile*factor
    elif tile[0]=='+':
     board[i]=('+',tile[1]*factor)
   return(n,tuple(board),tuple(reversed(reverse)),goal)
 path=snake(n,rng)[:count]
 fallback=[0]*(n*n)
 proof=[]
 fallback[path[0]]=1
 for k,cell in enumerate(path[1:]):
  fallback[cell]=1<<k
  proof.append((path[k],cell))
 return(n,tuple(fallback),tuple(proof),path[-1])
class Fuse:
 def __init__(self,spec):
  self.n,self.initial,proof,self.star=fuse_board(spec.level,spec.seed)
  self.state=self.initial
  self.history=[]
  self.routes={}
  self.remember(self.state,proof)
  self.initial_count=sum(map(bool,self.state))
 def remember(self,state,route):
  for k,move in enumerate(route):
   self.routes[state]=route[k:]
   state=merged(state,self.n,*move)
   if state is None:
    raise RuntimeError('Invalid merge certificate.')
  if sum(map(bool,state))!=1:
   raise RuntimeError('Incomplete merge certificate.')
  self.routes[state]=()
 @property
 def complete(self):
  return sum(map(bool,self.state))==1
 def play(self,src,dst):
  new=merged(self.state,self.n,src,dst)
  if new is None:
   return False
  self.history.append(self.state)
  self.state=new
  return True
 def route(self,budget=22000):
  n,known=(self.n,self.routes)
  adj=neighbours(n)
  failed=set()
  mask_adj=[sum((1<<j for j in ns))for ns in adj]
  def search(state):
   nonlocal budget
   if state in known:
    return known[state]
   if state in failed:
    return None
   budget-=1
   if budget<0:
    raise SearchLimit
   bits=sum((1<<k for k,v in enumerate(state)if v))
   if bits.bit_count()==1:
    return()
   todo=bits&-bits
   unseen=bits^todo
   while todo:
    b=todo&-todo
    nb=mask_adj[b.bit_length()-1]&unseen
    todo=todo^b|nb
    unseen^=nb
   if unseen:
    failed.add(state)
    return None
   moves=list(fuse_moves(state,n))
   moves.sort(key=lambda m:4*(mask_adj[m[0]]&bits).bit_count()-(mask_adj[m[1]]&bits).bit_count()+2*isinstance(state[m[0]],tuple)+2*isinstance(state[m[1]],tuple))
   for move in moves:
    child=merged(state,n,*move)
    result=search(child)
    if result is not None:
     return(move,)+result
   failed.add(state)
   return None
  answer=search(self.state)
  if answer is not None:
   self.remember(self.state,answer)
  return answer
 def rewind(self):
  for i in range(len(self.history)-1,-1,-1):
   if self.history[i]in self.routes:
    count=len(self.history)-i
    self.state=self.history[i]
    del self.history[i:]
    return count
  return 0
 def undo(self):
  if self.history:
   self.state=self.history.pop()
   return True
  return False
 def reset(self):
  self.state=self.initial
  self.history.clear()
def snake(n,rng):
 path=[r*n+(c if r%2==0 else n-1-c)for r in range(n)for c in range(n)]
 adj=neighbours(n)
 for _ in range(n*n*6):
  if rng.getrandbits(1):
   path.reverse()
  pivot=rng.choice([v for v in adj[path[-1]]if v!=path[-2]])
  k=path.index(pivot)+1
  path[k:]=path[k:][::-1]
 return path
class SearchLimit(RuntimeError):
 pass
def make(spec):
 return Fuse(spec)
class Session:
 def __init__(self,spec):
  self.spec=spec
  self.game=make(spec)
  self.n=self.game.n
  self.elapsed=0.0
  self.started=None
  self.hints=0
  self.tip=''
  self.bad=False
  self.mark=None
  self.rewind=False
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
  self.bad=self.rewind=False
BG='#f7f6f0'
WHITE='#ffffff'
INK='#172f2d'
DIM='#526763'
LINE='#d6dcd4'
FAINT='#e9ede6'
GREEN='#176551'
ALERT='#a7392d'
ACCENT='#b74425'
RULES=('Merge matching neighbours until one tile remains.','Drag one tile onto an equal neighbour, or click the two in order. The total stays where you drop it.','Move only up, down, left or right. Empty squares stay empty. A + or × tile works with any number in either direction. Two special tiles can’t merge.','Finish anywhere to win. For a bonus, finish on the star. A hint shows a move that leads to a win, which may finish off the star. Rewind returns to a known solvable position.','Use the arrows to navigate. Press Space to select a tile, then an arrow to merge.')
class Gridroom:
 def __init__(self,root,spec):
  import tkinter as tk
  import tkinter.font as font
  self.tk,self.root,self.font=(tk,root,font)
  self.family=next((f for f in('Inter','Avenir Next','Segoe UI','Helvetica','DejaVu Sans','Arial')if f in font.families(root)),'TkDefaultFont')
  self.fonts={}
  root.title('Gridroom  ·  Fuse')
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
  return(game.n,game.initial,game.star)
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
  self.draw_fuse()
  if self.keyboard:
   self.ring(self.cursor,INK,2,2,dashed=True)
  self.label(636,133,'Fuse',38,INK,True,'w')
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
   if g.state[g.star]:
    msg='Star finish!  '+self.time_text()+f'  •  {s.hints} hint'+(''if s.hints==1 else's')
   self.label(679,516,msg,16,GREEN,True,'w',fit=271)
  else:
   self.label(637,513,self.status_text(),15,ALERT if s.bad else INK,False,'w',width=320)
  for i,(name,title,act,icon)in enumerate((('undo','Undo',self.undo,'undo'),('hint','Rewind'if s.rewind else'Hint',self.hint,'hint'),('reset','Restart',self.reset,'reset'),('check','Check',self.check,'check'))):
   off=name=='undo'and(not g.history)or(name in('hint','check')and g.complete)
   self.button(name,title,636+167*(i%2),551+47*(i//2),157,40,act,icon=icon,disabled=off)
  self.button('new','New puzzle',636,650,324,51,self.new,style='primary',icon='plus',size=17)
  self.label(42,720,'Click the puzzle code to copy or replay a board.',13,DIM,False,'w')
  self.label(958,720,'N   New puzzle       H   Hint       U   Undo',13,DIM,False,'e')
 def status_text(self):
  return self.s.tip or'Drag matching tiles together, or click a pair in order.'
 def side_panel(self):
  g,s=(self.game,self.s)
  self.box(636,302,324,175,WHITE,15,LINE)
  left=sum(map(bool,g.state))
  self.label(656,329,'Tiles left',16,DIM,True,'w')
  self.label(939,329,str(left),23,self.accent,True,'e')
  self.box(656,353,284,7,FAINT,3)
  done=(g.initial_count-left)/(g.initial_count-1)
  if done:
   self.box(656,353,284*done,7,self.accent,3)
  self.icon('star',666,390,'#ad6713')
  self.label(686,390,'Bonus finish square',15,INK,True,'w')
  msg='+ and × work with any number. Two special tiles can’t merge.'if any((isinstance(v,tuple)for v in g.initial))else'The sum stays on the drop square. Empty spaces stay empty.'
  self.label(656,415,msg,15,DIM,False,'nw',width=285)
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
 def draw_fuse(self):
  g=self.game
  d=self.step-9
  self.box(self.x0-4,self.y0-4,self.side+8,self.side+8,'#e5e9e1',17)
  for i,tile in enumerate(g.state):
   x,y=self.center(i)
   if not tile:
    self.box(x-d/2,y-d/2,d,d,'#f1f3ed',11)
    if i==g.star:
     self.icon('star',x,y,'#cb863a',1.6)
    else:
     self.circle(x,y,2.2,'#bfcbc3')
    continue
   if isinstance(tile,tuple):
    col,ink,value=('#2d625b',WHITE,f'{tile[0]}{tile[1]}')
   else:
    colours=(('#ffefd2','#704621'),('#ffdfac','#724216'),('#ffca88','#703b0d'),('#f8a468','#622b0d'),('#ea7853','#4c2516'),('#bb4b30',WHITE),('#883736',WHITE),('#552f3d',WHITE))
    col,ink=colours[min(tile.bit_length()-1,7)]
    value=str(tile)
   self.box(x-d/2,y-d/2,d,d,col,11)
   self.label(x,y,value,round(d*0.36),ink,True,fit=d*0.81)
   if i==g.star:
    self.icon('star',x+d*0.34,y-d*0.34,ink,0.85)
  if self.selected is not None:
   self.ring(self.selected,INK,3,5)
   for other in neighbours(self.n)[self.selected]:
    if combine(g.state[self.selected],g.state[other]):
     self.ring(other,GREEN,2,7,True)
  pair=self.s.mark
  if self.anchor is not None and self.focus is not None and(self.anchor!=self.focus):
   pair=(self.anchor,self.focus)
  if pair:
   a,b=pair
   valid=merged(g.state,self.n,a,b)is not None
   color=GREEN if valid else ALERT
   self.ring(a,color,3,5)
   self.ring(b,color,3,5)
   ax,ay=self.center(a)
   bx,by=self.center(b)
   size=max(1,math.dist((ax,ay),(bx,by)))
   dx,dy=((bx-ax)/size,(by-ay)/size)
   mx,my=((ax+bx)/2,(ay+by)/2)
   self.circle(mx,my,16,color)
   self.stroke((mx-dx*8,my-dy*8,mx+dx*9,my+dy*9),WHITE,2.5,arrow='last',arrowshape=tuple((max(1,int(t*self.scale))for t in(7,8,4))))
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
  top,body=self.dialog('How to play '+'Fuse')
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
  self.pair_from=self.selected
  if not self.game.state[cell]:
   self.cancel_gesture()
   self.tell('Choose a numbered or special tile.',True)
   return
  if self.selected is None:
   self.selected=cell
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
  self.anchor=self.focus=None
  if origin!=cell:
   self.move_fuse(origin,cell)
  elif self.pair_from is None:
   self.selected=origin
   self.tell('Choose a neighbouring tile, or click again to cancel.')
  elif self.pair_from==cell:
   self.selected=None
   self.tell('')
  else:
   self.move_fuse(self.pair_from,cell)
 def move_fuse(self,a,b):
  self.cancel_gesture()
  self.s.clear()
  if not self.game.play(a,b):
   self.tell('Merge equal neighbours, or pair a special tile with a number.',True)
   return
  if not self.game.complete and(not any(fuse_moves(self.game.state,self.n))):
   self.tell('No merges left. Undo a move or use Hint to recover.',True)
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
 def find_route(self):
  try:
   route=self.game.route()
  except SearchLimit:
   self.s.rewind=True
   self.tell('Search limit reached. Rewind to a known solvable position.',True)
   return None
  if not route:
   self.s.rewind=True
   self.tell('This position is blocked. Rewind to a solvable board.',True)
  return route
 def check(self):
  self.cancel_gesture()
  g,s=(self.game,self.s)
  if g.complete:
   self.draw()
   return
  s.clear()
  route=self.find_route()
  if route:
   self.tell(f'Solvable in {len(route)} more merges.')
 def hint(self):
  self.cancel_gesture()
  s,g=(self.s,self.game)
  if g.complete:
   return
  s.begin()
  s.hints+=1
  if s.rewind:
   count=g.rewind()
   s.clear()
   self.tell(f'Rewound {count} move'+(''if count==1 else's')+'. Press Hint for a move.')
  elif s.mark:
   self.move_fuse(*s.mark)
  else:
   route=self.find_route()
   if route:
    s.mark=route[0]
    self.tell('Follow the arrow, or press Hint again to merge.')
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
   if self.selected is not None:
    self.move_fuse(self.selected,cell)
   self.cursor=cell
  elif key in('space','return'):
   self.s.begin()
   if self.game.state[self.cursor]:
    self.selected=self.cursor if self.selected is None else None
  self.draw()
  return'break'
def self_test():
 import unittest
 class EngineTests(unittest.TestCase):
  def test_codes(self):
   for m in(0,):
    for level in range(3):
     for seed in(0,1,500,LIMIT-1):
      spec=BoardID(m,level,seed,0)
      self.assertEqual(BoardID.parse(spec.code().lower()),spec)
   for code in('P2-1234','F4-0000-0000-0000','X1BBBBCCCCDDDD','F16-0123-4567-89AB'):
    with self.assertRaises(ValueError):
     BoardID.parse(code)
  def test_fuse_rules(self):
   self.assertEqual(merged((3,3,4,0),2,0,1),(0,6,4,0))
   self.assertIsNone(merged((2,2,2,2),2,1,2))
   self.assertIsNone(merged((2,3,2,2),2,0,1))
   self.assertIsNone(merged((2,0,0,2),2,0,3))
   self.assertIsNone(merged((2,0,0,2),2,0,1))
   self.assertEqual(combine(('+',3),5),8)
   self.assertEqual(combine(5,('×',3)),15)
   self.assertFalse(combine(('×',2),('+',4)))
  def test_fuse_proofs(self):
   for level in range(3):
    for seed in range(60):
     f=Fuse(BoardID(0,level,seed))
     for a,b in f.route():
      self.assertTrue(f.play(a,b))
     self.assertTrue(f.complete)
     self.assertTrue(f.state[f.star])
     self.assertTrue(f.undo())
     self.assertFalse(f.complete)
     f.reset()
     self.assertEqual(f.state,f.initial)
     self.assertFalse(f.history)
  def test_recovery(self):
   f=Fuse(BoardID(0,0,17))
   f.n=2
   f.initial=f.state=(2,2,0,4)
   f.routes={}
   self.assertEqual(f.route(),((0,1),(1,3)))
   self.assertTrue(f.play(1,0))
   with self.assertRaises(SearchLimit):
    f.route(0)
   self.assertIsNone(f.route())
   self.assertEqual(f.rewind(),1)
   self.assertEqual(f.state,f.initial)
  def test_repeatable(self):
   for level in range(3):
    for mode in(0,):
     key=BoardID(mode,level,165)
     a,b=(make(key),make(BoardID.parse(key.code())))
     self.assertEqual((a.star,a.initial),(b.star,b.initial))
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(EngineTests)
 return unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
def main():
 ap=argparse.ArgumentParser(description='Gridroom | Fuse')
 ap.add_argument('--difficulty',choices=('easy','medium','hard'),default='medium')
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
   spec=BoardID(0,LEVELS.index(args.difficulty.title()),args.seed if args.seed is not None else secrets.randbits(48),0)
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