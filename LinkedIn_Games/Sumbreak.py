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
