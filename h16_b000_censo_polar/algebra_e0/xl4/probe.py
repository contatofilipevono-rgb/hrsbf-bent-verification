import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from pencils import read_tables,ZS,bits,linear_combination,radical_basis,dot,insert
from parity import compile_tables
from random import Random
import numpy as np

def state_tables(T):
    polar,m=compile_tables(T)
    lift=np.array([[[(v>>j)&1 for v in r] for r in m] for j in range(56)],dtype=np.uint16)
    return np.concatenate((polar,lift),axis=0)

EQ=[0xe130000700e0,0x20400000]
CHART=radical_basis(EQ,104)
def probe(n=150):
    rng=Random(9)
    T=state_tables(read_tables())
    def random_state():
        x=linear_combination(CHART,rng.getrandbits(102))
        return np.bitwise_xor.reduce(T[list(bits(x))],axis=0)
    nonzero=np.zeros(35,dtype=int)
    high=np.zeros(35,dtype=int)
    for trial in range(n):
        points=[random_state()]
        for i in range(5):
            y=random_state()
            points += [v^y for v in points]
        parity=np.zeros(35,dtype=int)
        for v in points:
            s=(v==0).sum(axis=1)-(v==1).sum(axis=1)
            nonzero|=s&511
            parity ^= s&511
        high |= parity
    print([(hex(t),hex(int(a)),hex(int(b))) for t,a,b in zip(ZS,nonzero,high)],flush=True)

if __name__=='__main__':probe()
