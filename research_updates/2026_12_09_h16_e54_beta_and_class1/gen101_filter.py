"""Filter Gen44 roots by the intersection of the full quadratic span with the selected projection."""
from itertools import combinations
from functools import lru_cache
def bits(x):
 while x:
  b=x&-x;yield b.bit_length()-1;x^=b
def slot(t):
 if t==0:return 0
 if t.bit_count()==1:return t.bit_length()
 if t.bit_count()!=2:raise ValueError("degree above two")
 i,j=bits(t);return 112+j*(j-1)//2+i
def vector(pset):
 z=0
 for t in pset:z^=1<<slot(int(t))
 return z
def saturate(quads,forms,roots):
 """quads: ANF sets in native variables 0..110. forms: linear masks in bit order of roots."""
 L=list(map(int,forms));d=len(L);p={};eq=[]
 def add(x,y):
  while x:
   i=x.bit_length()
   if i not in p:p[i]=(x,y);return
   t,z=p[i];x^=t;y^=z
  if y:eq.append(y)
 for q in quads:add(vector(q),0)
 m=[0]+[1<<i for i in range(d)]+[(1<<i)|(1<<j) for i,j in combinations(range(d),2)]
 add(1,1)
 for i,x in enumerate(L):add(x<<1,1<<(1+i))
 for k,(x,y) in enumerate(combinations(L,2),1+d):
  add(vector((1<<i)|(1<<j) for i in bits(x) for j in bits(y)),1<<k)
 def ok(r):
  v=sum(1<<k for k,t in enumerate(m) if r&t==t)
  return all(not ((v&z).bit_count()&1) for z in eq)
 return [r for r in roots if ok(int(r))],eq
def filter_bt(sr,bt,tbl,s9,engine):
 eq0=engine.point_to_extra_lin_eqs(0,bt['z_dim'],bt['P_proj'],bt['f_act'])
 assert all(int(b)==0 for _,b in eq0)
 forms=[int(x) for x,b in eq0]
 for i in range(len(forms)):
  eq=engine.point_to_extra_lin_eqs(1<<i,bt['z_dim'],bt['P_proj'],bt['f_act'])
  assert [(int(x),int(y)) for x,y in eq]==[(m,int(j==i)) for j,m in enumerate(forms)]
 roots,eq=saturate((s9.row_to_pset(sr['_buf'],i,tbl) for i in sr['_quad_ids']),forms,bt['roots'])
 return dict(bt,roots=roots,n_roots=len(roots)),len(eq)
if __name__=='__main__':
 import json,numpy as np
 j=np.load('e3g_D3_r7.npz');a=j['rows'][:int(j['n'])]
 off=111*110*109//6
 mon=[sum(1<<i for i in s) for d in (2,1,0) for s in combinations(range(111),d)]
 Q=[[mon[i] for i in np.flatnonzero(np.unpackbits(row,bitorder='little')[off:])] for row in a]
 for name in ('orig11','lift10'):
  b=json.load(open(name+'.branch.json'))
  L=[int(x,16) for x in b['forms']]
  r,eq=saturate(Q,L,range(1<<len(L)))
  assert r==b['roots']
  print(name,len(eq),len(r),'PASS')
