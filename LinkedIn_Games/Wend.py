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
VOCABULARY='\nAt the seaside|bay sea sun sand wave boat sail tide fish reef pier gull surf cove beach shore shell ocean coral coast yacht spray cliff whale beach towel rock dunes crab anchor island breeze pebble seagull lobster dolphin lighthouse harbour surfboard swimmer\nIn the garden|bee bud fig oak pea pot rose seed leaf stem moss iris weed lily fern soil root plum vine rake lawn hose apple grass hedge plant shrub bloom tulip daisy petal spade berry melon peach carrot garden shovel flower cherry orchid radish willow bamboo blossom pumpkin compost sunflower lavender butterfly\nIn the kitchen|cup pan mug pot wok tin lid jar egg bowl fork oven rice soup stew salt tray milk cake lime dish knife spoon flour sauce toast plate bread fruit honey whisk cream pasta stove board sieve kettle pepper cheese cookie garlic butter grater toaster skillet apron spatula blender cupboard\nUp in space|sun sky gas orb red moon star belt dust ring mars dark rock glow comet earth orbit venus solar light sp
THEMES={}
for _line in VOCABULARY.strip().splitlines():
