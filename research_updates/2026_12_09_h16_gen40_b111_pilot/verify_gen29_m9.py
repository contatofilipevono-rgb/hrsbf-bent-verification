from verify_h16_two_cuts_and_multipliers import *
from collections import Counter
where={v:i for i,O in enumerate(supports) for v in O}
P={a:[where[sum(1<<((a*j)%16) for j in bits(min(O)))] for O in supports] for a in range(1,16,2)}
def act(c,a):return sum(1<<P[a][i] for i in bits(c))
def dot(a,b):return (a&b).bit_count()&1
def mask(I):return sum(1<<i for i in I)
A=mask([57,113]); T=mask([0,99]); L=mask(L_indices)
_,V=physical_fiber(0,A); assert len(V)==104
ELL=list(map(mask,[(53,67,76,103),(37,68,83,104),(55,69,78,89),(41,48,96,110),(74,93,97,109),(81,85,98,106),(80,86,91,107),(18,52,56,81,85,94,98,106)]))
for a,p in P.items():
    assert all({sum(1<<((a*j)%16) for j in bits(v)) for v in O}==supports[p[i]] for i,O in enumerate(supports))
    assert act(L,a)==L and act(K_MASK,a)==K_MASK and act(A,a)==A
    assert p[99]==99 and p[115]==115 and rank(V+[act(v,a) for v in V])==104
for j,d in enumerate(ELL):
    D=d^act(d,9)
    assert all(not dot(D,v) for v in V+[A])
    assert [dot(D,c) for c in lmask+[T]]==[int(k==j) for k in range(8)]
assert ELL[7]^act(ELL[7],9)==L
assert not any(dot(K_MASK,v) for v in V+[T,A])
assert [dot(K_MASK,d) for d in lmask]==[1,0,1,0,1,0,1]
assert all(layer_value(act(c,9))==layer_value(c) for c in lmask+[T,A]+V)
D=[v^act(v,9) for v in V]; r=rank(D)
assert r==38
assert rank(D+[T^act(T,9)])==r+1
for s in (0,1):
    for b in (0,1):
        fixed=[]
        for e in range(128):
            c=s*T^b*A^xor_selected(lmask,e)
            assert rank(D+[c^act(c,9)])==r+int(bool(e or s))
            if not(e or s):fixed.append(e)
        print('sector',s,b,'fixed labels',fixed,'fixed-fiber dimension',104-r if fixed else None)
print('PASS universal eight forms, K, all 512 fibers')
