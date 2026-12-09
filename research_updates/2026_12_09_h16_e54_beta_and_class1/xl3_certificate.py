"""Run full Boolean XL3 on a quadratic leaf and independently check any proof."""
import argparse
from itertools import combinations
import json
from pathlib import Path
import subprocess
from time import perf_counter


def check(rows, proof):
    accumulated = set()
    for source, multiplier in proof:
        for mon in rows[source]:
            accumulated ^= {mon | multiplier}
    assert accumulated == {0}


def run(active, rows, engine, logfile):
    assert all(m.bit_count()<=2 for row in rows for m in row)
    univ=[sum(1<<j for j in term) for d in range(4) for term in combinations(active,d)]
    indices={m:i for i,m in enumerate(univ)}
    low=1+len(active)+len(active)*(len(active)-1)//2
    table=[[indices[m|(1<<a)] for m in univ[:low]] for a in active]
    payload = [f"{len(active)} {len(univ)} {low} {len(rows)}"]
    payload += [" ".join(map(str,r)) for r in table]
    payload += [" ".join(map(str,[len(row),*(indices[m] for m in sorted(row))])) for row in rows]
    t=perf_counter()
    with logfile.open("w") as progress:
        raw=subprocess.run([str(engine.resolve())],input="\n".join(payload)+"\n",
                           text=True,stdout=subprocess.PIPE,stderr=progress,check=True).stdout
    status,*values=raw.splitlines()[0].split()
    result={"status":status,"rank":int(values[0]),"seconds":round(perf_counter()-t,3)}
    if status=="UNSAT":
        proof=[]
        for line in raw.splitlines()[1:]:
            row,i=map(int,line.split())
            assert 0<=row<len(rows) and -1<=i<len(active)
            proof.append((row,(1<<active[i]) if i>=0 else 0))
        check(rows,proof)
        result.update({"proof":[[i,hex(m)] for i,m in proof],"proof_verified":True})
    else:
        result.update({"linear_rows":int(values[1]),"quadratic_rows":int(values[2]),
                       "low_degree_rows":[[hex(univ[int(i)]) for i in line.split()[1:]]
                                          for line in raw.splitlines()[1:]]})
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source",type=Path)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--engine",type=Path,default=Path("gen34/xl3_engine"))
    args=ap.parse_args()
    control=run([0,1],[{1},{0,3}],args.engine,args.out.with_suffix(".control.log"))
    assert control["proof_verified"]
    source=json.loads(args.source.read_text())["after"]
    assert not source["cubics"]
    rows=[{int(m,16) for m in row} for row in source["quads"]]
    active=[i for i in range(111) if str(i) not in source["lin"]]
    result=run(active,rows,args.engine,args.out.with_suffix(".log"))
    args.out.write_text(json.dumps(result,indent=2)+"\n")
    print({k:v for k,v in result.items() if k not in ("low_degree_rows","proof")})
