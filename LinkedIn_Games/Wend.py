from __future__ import annotations
import argparse
import itertools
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
   raise ValueError('Choose a valid Word Trails puzzle code and difficulty.')
  if not 0<=self.seed<LIMIT:
   raise ValueError('The seed must be between 0 and 281474976710655.')
  if self.size:
   raise ValueError('Board size is determined by difficulty.')
 def code(self):
  head='T'+str(self.level+1)
  seed=f'{self.seed:012X}'
  return'-'.join((head,seed[:4],seed[4:8],seed[8:]))
 @classmethod
 def parse(cls,code:str):
  compact=re.sub('[\\s-]','',code.upper())
  m=re.fullmatch('(T)([123])([678]?)([A-F0-9]{12})',compact)
  if not m:
   raise ValueError('Use a full puzzle code, such as T2-0000-0000-002A.')
  return cls(1,int(m[2])-1,int(m[4],16),int(m[3]or 0))
@lru_cache(maxsize=12)
def neighbours(n):
 return tuple((tuple((r*n+c for r,c in((i//n-1,i%n),(i//n+1,i%n),(i//n,i%n-1),(i//n,i%n+1))if 0<=r<n and 0<=c<n))for i in range(n*n)))
VOCABULARY='\nAt the seaside|bay sea sun sand wave boat sail tide fish reef pier gull surf cove beach shore shell ocean coral coast yacht spray cliff whale beach towel rock dunes crab anchor island breeze pebble seagull lobster dolphin lighthouse harbour surfboard swimmer\nIn the garden|bee bud fig oak pea pot rose seed leaf stem moss iris weed lily fern soil root plum vine rake lawn hose apple grass hedge plant shrub bloom tulip daisy petal spade berry melon peach carrot garden shovel flower cherry orchid radish willow bamboo blossom pumpkin compost sunflower lavender butterfly\nIn the kitchen|cup pan mug pot wok tin lid jar egg bowl fork oven rice soup stew salt tray milk cake lime dish knife spoon flour sauce toast plate bread fruit honey whisk cream pasta stove board sieve kettle pepper cheese cookie garlic butter grater toaster skillet apron spatula blender cupboard\nUp in space|sun sky gas orb red moon star belt dust ring mars dark rock glow comet earth orbit venus solar light space pluto alien lunar night probe flare cloud crater rocket planet meteor saturn galaxy nebula cosmos vacuum uranus gravity eclipse jupiter neptune asteroid sunlight telescope\nWild animals|ape bat cat cow dog elk emu fox hen owl pig ram rat yak ant bee wolf lion deer frog hare seal bear mole duck swan goat boar toad lynx crab mouse horse tiger zebra otter snake panda whale koala camel eagle goose moose rabbit lizard jaguar badger monkey parrot beaver weasel cheetah giraffe penguin elephant kangaroo\nWeather watch|air sun fog dew ice sky hot wet dry low rain wind hail snow mist heat cold gale gust calm warm cloud sunny storm frost sleet humid flash windy breeze shower winter summer spring autumn thunder rainbow drizzle tornado cyclone sunshine blizzard lightning\nMusic room|pop rap key bow mic drum bass beat horn jazz tune harp rock note song band solo duet bell reed folk piano chord choir flute scale voice tempo viola brass organ cello sound stage banjo blues opera rhythm guitar violin singer melody studio chorus trumpet concert cymbal ukulele harmony keyboard trombone\nIn the city|bus car cab map van zoo tram park road shop bank lane cafe mall taxi sign flat path gate town train tower hotel metro house block plaza store light river track street garden office tunnel square bridge market school museum station library theatre hospital building crossing\nOn the move|car cab bus jet van bike boat ship taxi tram tyre road rail wing seat sail port ride fuel wheel train ferry plane truck track brake route pedal coach motor engine ticket driver rocket runway bridge flight helmet subway scooter bicycle airport station trolley carriage sailboat aircraft\nSports day|bat net run ski gym mat pad tie cup win goal team ball game race golf kick swim jump pass play ring club pool dive fast hoop puck track coach score court skate field match medal relay rugby serve throw point pitch cycle sprint player tennis racket boxing runner hockey soccer cricket stadium football baseball\nWoodland walk|oak ash elm fir log nut ant bee fox owl den bat mud fog bark nest bird frog moss pine fern path pond leaf tree wood hare bear deer cone rock seed hill wolf trail acorn brook grass plant birch maple river creek shade glade roots robin stream forest branch fungus timber insect rabbit squirrel mushroom woodland woodpecker\nOn the farm|cow pig hay ram ewe hen egg oat mud dog barn pony duck milk lamb goat corn cart gate bull wool shed yard pear soil farm bean field straw horse fence wheat sheep grain goose apple dairy chick grass plough butter cattle donkey farmer stable potato garden tractor chicken harvest orchard pasture rooster\nUnder the sea|cod ray eel fin sea net kelp tuna crab seal fish reef wave clam salt sand tide deep ship blue shark whale coral squid shell ocean coast pearl beach diver shoal anchor oyster salmon turtle shrimp sponge dolphin octopus lobster seaweed starfish seahorse jellyfish\nSweet treats|jam ice pie bun nut bar cake tart mint plum pear milk lime soda cone bake chip roll puff sugar cream apple honey lemon peach fudge icing candy wafer mango syrup cocoa jelly sweet berry cookie pastry cherry banana coffee muffin carrot toffee orange waffle dessert biscuit caramel pancake cupcake brownie chocolate\nArt studio|ink pen pot dye red oil wax art blue pink gold line grey clay glue tape draw card foam wood bowl bead brush chalk green paper paint print shape easel black white craft ruler stamp sketch yellow purple orange pencil canvas crayon ribbon silver colour pastel marker collage palette picture stencil charcoal\nAround the house|bed tap rug mat cup tub bin key fan pan pot door wall roof sink lamp oven sofa desk hall bath step room lock seat tile loft gate shelf chair clock table stair glass floor plant light frame radio couch towel mirror window carpet pillow drawer kettle shower garden kitchen bedroom blanket picture cupboard\nMountain trail|map bag hat sun tent boot camp hike hill peak rope lake pine snow rock path pack wood fork mist fire rain walk ridge trail climb river cliff torch trees stone boots cabin slope compass summit forest valley stream jacket bridge camera bottle canyon glacier shelter backpack mountain waterfall\nSchool bag|pen bag art gym lab sum map pad ink box book desk glue note page text test card read tape exam bell hall club file play rule word ruler paper class maths lunch chalk sport music board drama novel story study atlas learn pencil eraser lesson folder marker school science history library teacher student compass notebook homework\nSky and flight|jet air sky sun fog bat owl bee kite bird wind wing blue star moon rain duck dove swan nest hawk gale crow flight cloud plane goose raven eagle robin glider rocket engine runway pilot pigeon falcon parrot balloon sparrow airport thunder rainbow chicken aircraft\nMaking things|saw nut cut dig pin tin awl pot nail wire wood bolt glue tape tool iron sand file pipe tile wall clay drill screw brush paint brick stone board metal glass steel ruler craft cable mallet hammer ladder wrench timber chisel shovel pliers handle garden workshop toolbox scissors\n'
THEMES={}
for _line in VOCABULARY.strip().splitlines():
 _name,_words=_line.split('|')
 THEMES[_name]=tuple(dict.fromkeys(_words.upper().split()))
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
@lru_cache(maxsize=96)
def lengths_for(theme,n):
 bank=THEMES[theme]
 allowed=sorted({len(w)for w in bank if(3 if n==4 else 4)<=len(w)<=n+3})
 counts={k:sum((len(w)==k for w in bank))for k in allowed}
 return tuple((group for count in range(n-1,n+1)for group in itertools.combinations_with_replacement(allowed,count)if sum(group)==n*n and all((group.count(k)<=counts[k]for k in group))))
def word_paths(text,n,word,cap=128):
 found=[]
 adj=neighbours(n)
 def walk(path,seen):
  if len(path)==len(word):
   found.append(path)
   return
  for p in adj[path[-1]]:
   if len(found)>=cap:
    break
   if not seen&1<<p and text[p]==word[len(path)]:
    walk(path+(p,),seen|1<<p)
 for i,c in enumerate(text):
  if c==word[0]and len(found)<cap:
   walk((i,),1<<i)
 return tuple(found)
def trail_board(level,seed):
 rng=random.Random(seed)
 n=4+level
 theme=rng.choice([k for k in THEMES if lengths_for(k,n)])
 bank=THEMES[theme]
 lengths=list(rng.choice(lengths_for(theme,n)))
 rng.shuffle(lengths)
 chosen=[]
 for size in lengths:
  chosen.append(rng.choice([w for w in bank if len(w)==size and w not in chosen]))
 for _ in range(40):
  order=snake(n,rng)
  board=['']*(n*n)
  paths=[]
  for word in chosen:
   cells,order=(order[:len(word)],order[len(word):])
   if rng.getrandbits(1):
    cells.reverse()
   paths.append(tuple(cells))
   for cell,letter in zip(cells,word):
    board[cell]=letter
  text=''.join(board)
  if all((len(word_paths(text,n,w,2))==1 for w in chosen)):
   break
 slots=list(zip(chosen,paths))
 rng.shuffle(slots)
 return(n,theme,text,tuple((w for w,_ in slots)),tuple((p for _,p in slots)))
class Trails:
 def __init__(self,spec):
  self.n,self.theme,self.text,self.words,proof=trail_board(spec.level,spec.seed)
  self.options=tuple((tuple(dict.fromkeys((p,)+word_paths(self.text,self.n,w)))for w,p in zip(self.words,proof)))
  self.found={}
  self.history=[]
 @property
 def complete(self):
  return len(self.found)==len(self.words)
 @property
 def used(self):
  return{cell for path in self.found.values()for cell in path}
 def completion(self,fixed=None):
  chosen=(self.found if fixed is None else fixed).copy()
  used={c for p in chosen.values()for c in p}
  def fit():
   if len(chosen)==len(self.words):
    return chosen.copy()
   pool,i=min(((tuple((p for p in paths if used.isdisjoint(p))),k)for k,paths in enumerate(self.options)if k not in chosen),key=lambda x:len(x[0]))
   for path in pool:
    chosen[i]=path
    used.update(path)
    result=fit()
    if result:
     return result
    used.difference_update(path)
    del chosen[i]
   return None
  return fit()
 def submit(self,path):
  path=tuple(path)
  if not path or any((not 0<=c<len(self.text)for c in path)):
   return(None,'Stay inside the grid.')
  if len(path)!=len(set(path))or not self.used.isdisjoint(path):
   return(None,'Use each letter just once.')
  if any((b not in neighbours(self.n)[a]for a,b in zip(path,path[1:]))):
   return(None,'Move only up, down, left or right.')
  word=''.join((self.text[c]for c in path))
  if word not in self.words:
   return(None,f"{word[:12]} isn't a hidden word here.")
  i=self.words.index(word)
  if i in self.found:
   return(None,'You already found that word.')
  if not self.completion({**self.found,i:path}):
   return(None,f'Right word! Trace {word} a different way so the rest fit.')
  self.history.append(self.found.copy())
  self.found[i]=path
  return(i,word)
 def undo(self):
  if self.history:
   self.found=self.history.pop()
   return True
  return False
 def reset(self):
  self.found.clear()
  self.history.clear()
def make(spec):
 return Trails(spec)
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
ACCENT='#295e9c'
COLOURS=(('#bce7d5','#1a7056'),('#ffe0ae','#91550a'),('#c9dffa','#285b91'),('#f5cecf','#99413d'),('#dfd5f8','#684998'),('#dce8aa','#5a701c'),('#bbe5e9','#22697c'),('#f9d3b2','#9a4e13'))
RULES=('Find the hidden words and use every letter once.','Drag through letters to spell a word in the theme. Turn as often as you like, moving only up, down, left or right. Release to submit.','Backtrack along your trail to correct a slip. Each letter belongs to one word. Each blank in the list stands for one letter.','A hint reveals one more letter of a target word. Trace the whole word, including the highlighted part. The last hint can place the word for you.','Use the arrows to move and Space to begin a path. Use arrows to trace, Backspace to shorten and Enter to submit.')
class Gridroom:
 def __init__(self,root,spec):
  import tkinter as tk
  import tkinter.font as font
  self.tk,self.root,self.font=(tk,root,font)
  self.family=next((f for f in('Inter','Avenir Next','Segoe UI','Helvetica','DejaVu Sans','Arial')if f in font.families(root)),'TkDefaultFont')
  self.fonts={}
  root.title('Gridroom  ·  Word Trails')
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
  return(game.n,game.text)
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
  self.draw_trails()
  if self.keyboard:
   self.ring(self.cursor,INK,2,2,dashed=True)
  self.label(636,133,'Word Trails',38,INK,True,'w')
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
  if self.trace:
   return'Tracing  '+''.join((self.game.text[i]for i in self.trace))
  return self.s.tip or'Drag through neighbouring letters. Release to submit.'
 def side_panel(self):
  g,s=(self.game,self.s)
  self.box(636,302,324,175,WHITE,15,LINE)
  self.label(654,326,g.theme,17,self.accent,True,'w',fit=220)
  self.label(940,326,f'{len(g.found)} / {len(g.words)}',15,DIM,True,'e')
  for i,word in enumerate(g.words):
   h=min(32,122/len(g.words))
   y=348+(i+0.46)*h
   done=i in g.found
   colour=COLOURS[i][1]if done else DIM
   if done:
    self.icon('check',664,y,colour,0.8)
   else:
    self.label(664,y,str(i+1),12,DIM,True)
   prefix=''
   if s.mark and s.mark[0]==i:
    prefix=word[:len(s.mark[1])]
   for j,letter in enumerate(word):
    x=689+j*23
    if done or j<len(prefix):
     self.label(x,y,letter,min(16,h-2),colour if done else self.accent,True)
    else:
     self.stroke((x-7,y+5,x+7,y+5),'#a7b3ad',1.6)
   self.label(940,y,str(len(word)),13,DIM,False,'e')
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
 def draw_trails(self):
  g,d=(self.game,self.step)
  for i in range(self.n*self.n):
   x,y=self.center(i)
   self.box(x-d/2+3,y-d/2+3,d-6,d-6,'#f2f3ed',11)
  def ribbon(path,bg,edge,stipple=False):
   pts=[v for c in path for v in self.center(c)]
   r=d*0.345
   if len(path)>1:
    self.stroke(pts,bg,2*r)
   for c in path:
    x,y=self.center(c)
    self.circle(x,y,r,bg)
   if stipple:
    for c in path:
     self.circle(*self.center(c),r,'',edge,2)
   x,y=self.center(path[0])
   self.circle(x-r*0.68,y-r*0.68,4.2,edge)
  inks={}
  for k,path in g.found.items():
   fill,ink=COLOURS[k]
   ribbon(path,fill,ink)
   inks.update({c:ink for c in path})
  if self.s.mark:
   ribbon(self.s.mark[1],'#ffe7a7','#a45d0b',True)
  if self.trace:
   ribbon(self.trace,'#c1dafe','#255b9d',True)
  for i,letter in enumerate(g.text):
   self.label(*self.center(i),letter,min(38,round(d*0.35)),inks.get(i,INK),True)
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
  top,body=self.dialog('How to play '+'Word Trails')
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
  if cell in self.game.used:
   self.cancel_gesture()
   self.tell('That letter already belongs to a word.',True)
   return
  self.trace=[cell]
 def extend(self,cell):
  if not self.trace or cell is None or cell==self.trace[-1]:
   return
  last=self.trace[-1]
  r,c=divmod(last,self.n)
  rr,cc=divmod(cell,self.n)
  if r!=rr and c!=cc:
   return
  step=(1 if r==rr else self.n)*(1 if cell>last else-1)
  for nxt in range(last+step,cell+step,step):
   if len(self.trace)>=2 and nxt==self.trace[-2]:
    self.trace.pop()
   elif nxt in self.game.used or nxt in self.trace:
    return
   else:
    self.trace.append(nxt)
 def drag(self,e):
  if self.down or self.anchor is None or self.keyboard:
   return
  cell=self.cell_at(*self.point(e))
  if cell==self.focus:
   return
  self.focus=cell
  if cell is not None:
   self.cursor=cell
   self.extend(cell)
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
  self.extend(cell)
  if self.trace[-1]!=cell:
   self.cancel_gesture()
   self.tell('Join adjacent letters without crossing a used cell.',True)
  else:
   self.submit()
 def submit(self):
  path=self.trace[:]
  self.cancel_gesture()
  if not path:
   self.draw()
   return
  idx,msg=self.game.submit(path)
  if idx is not None:
   self.after_move(f'Found {msg}!')
  else:
   self.tell(msg,True)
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
  remaining=len(g.words)-len(g.found)
  self.tell(f'All found words fit. {remaining} left to find.')
 def hint(self):
  self.cancel_gesture()
  s,g=(self.s,self.game)
  if g.complete:
   return
  s.begin()
  s.hints+=1
  if s.mark:
   i,prefix=s.mark
  else:
   i,prefix=(next((i for i in range(len(g.words))if i not in g.found)),())
  full=g.completion()[i]
  if len(prefix)==len(full):
   self.trace=list(full)
   self.submit()
  else:
   s.mark=(i,full[:len(prefix)+1])
   self.tell('Trace from the dot. Hint again reveals another letter.'if len(prefix)+1<len(full)else'Word revealed. Trace it or press Hint to place it.')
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
   if self.trace:
    self.extend(cell)
    cell=self.trace[-1]
   self.cursor=cell
  elif key in('space','return'):
   self.s.begin()
   if self.trace:
    self.submit()
   elif self.cursor not in self.game.used:
    self.trace=[self.cursor]
  elif self.trace:
   self.trace.pop()
   if self.trace:
    self.cursor=self.trace[-1]
  self.draw()
  return'break'
def self_test():
 import unittest
 class EngineTests(unittest.TestCase):
  def test_codes(self):
   for m in(1,):
    for level in range(3):
     for seed in(0,1,500,LIMIT-1):
      spec=BoardID(m,level,seed,0)
      self.assertEqual(BoardID.parse(spec.code().lower()),spec)
   for code in('P2-1234','F4-0000-0000-0000','X1BBBBCCCCDDDD','F16-0123-4567-89AB'):
    with self.assertRaises(ValueError):
     BoardID.parse(code)
  def test_words(self):
   for level in range(3):
    for seed in range(25):
     t=Trails(BoardID(1,level,seed))
     self.assertEqual(len(set(t.words)),len(t.words))
     self.assertEqual(sum(map(len,t.words)),t.n*t.n)
     self.assertIsNone(t.submit([0,0])[0])
     self.assertIsNone(t.submit([0,t.n+1])[0])
     self.assertFalse(t.history)
     for i,p in t.completion().items():
      self.assertEqual(t.submit(p),(i,t.words[i]))
      self.assertIsNone(t.submit(p)[0])
     self.assertTrue(t.complete)
     self.assertEqual(len(t.used),t.n*t.n)
     self.assertTrue(t.undo())
     self.assertFalse(t.complete)
     t.reset()
     self.assertFalse(t.used)
  def test_trail_ambiguity(self):
   t=Trails(BoardID(1,0,2))
   t.n,t.text,t.words=(2,'ABBC',('AB','BC'))
   t.options=(((0,1),(0,2)),((2,3),))
   self.assertIsNone(t.submit((0,2))[0])
   self.assertFalse(t.found)
   t.options=(t.options[0],((1,3),(2,3)))
   self.assertEqual(t.submit((0,2))[0],0)
   self.assertEqual(t.submit((1,3))[0],1)
   self.assertTrue(t.complete)
  def test_repeatable(self):
   for level in range(3):
    for mode in(1,):
     key=BoardID(mode,level,165)
     a,b=(make(key),make(BoardID.parse(key.code())))
     self.assertEqual((a.theme,a.text,a.words),(b.theme,b.text,b.words))
 suite=unittest.defaultTestLoader.loadTestsFromTestCase(EngineTests)
 return unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()
def main():
 ap=argparse.ArgumentParser(description='Gridroom | Word Trails')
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
   spec=BoardID(1,LEVELS.index(args.difficulty.title()),args.seed if args.seed is not None else secrets.randbits(48),0)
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