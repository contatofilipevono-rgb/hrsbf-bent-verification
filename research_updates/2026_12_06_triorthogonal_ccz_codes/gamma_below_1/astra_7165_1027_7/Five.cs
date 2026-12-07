using System;
using System.IO;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using System.Collections.Generic;
public class Five {
 public static void Verify(string path){
 var lines=File.ReadAllLines(path).Select(line=>line.Split(' ')).ToArray();
 int n=lines.Length;
 ulong[] col=lines.Select(l=>ulong.Parse(l[3])).ToArray();
 int[] rep=lines.Select(l=>int.Parse(l[1])).ToArray(), id=lines.Select(l=>int.Parse(l[0])).ToArray();
 int[] color=lines.Select(l=>int.Parse(l[2])).ToArray();
 if(col.Contains(0UL)||col.Distinct().Count()!=n)throw new Exception("possible weight 1 or 2");
 int bbits=n>5000?30:28;
 uint[] bloom=new uint[1<<(bbits-5)]; uint mask=(1u<<bbits)-1;
 const int shift=44;
 int[] bins=new int[(1<<(64-shift))+1];
 for(int i=0;i<n;i++) for(int j=0;j<i;j++){
  ulong y=col[i]^col[j];bins[(int)(y>>shift)+1]++;
 }
 for(int i=1;i<bins.Length;i++)bins[i]+=bins[i-1];
 int[] cur=(int[])bins.Clone(); ulong[] pair=new ulong[bins[bins.Length-1]];
 for(int i=0;i<n;i++) for(int j=0;j<i;j++){
  ulong y=col[i]^col[j];pair[cur[(int)(y>>shift)]++]=y;
  uint bit=(uint)y&mask;bloom[bit>>5]|=1u<<(int)(bit&31);
 }
 Parallel.For(0,bins.Length-1,b=>Array.Sort(pair,bins[b],bins[b+1]-bins[b]));
 for(int i=1;i<pair.Length;i++)if(pair[i]==pair[i-1])throw new Exception("possible weight 4, 64-bit parity collision");
 bool Found(ulong y){
  uint bit=(uint)y&mask;if((bloom[bit>>5]&(1u<<(int)(bit&31)))==0)return false;
  int b=(int)(y>>shift);
  return Array.BinarySearch(pair,bins[b],bins[b+1]-bins[b],y)>=0;
 }
 foreach(ulong y in col)if(Found(y))throw new Exception("possible weight 3");
 long total=0,hits=0;
 int[] anchors=Enumerable.Range(0,n).Where(i=>id[i]==rep[i]).ToArray();
 Parallel.ForEach(anchors,new ParallelOptions{MaxDegreeOfParallelism=8},i=>{
   ulong[] a=Enumerable.Range(0,n).Where(j=>j!=i&&color[j]==color[i]&&rep[j]>=rep[i]).Select(j=>col[j]).ToArray();
   long local=0;
   for(int h=0;h<a.Length;h++){
    ulong u=col[i]^a[h];
    for(int l=0;l<h;l++)if(Found(u^a[l]))local++;
   }
   Interlocked.Add(ref total,(long)a.Length*(a.Length-1)/2);
   Interlocked.Add(ref hits,local);
 });
 Console.WriteLine("columns "+n+" distinct pair syndromes "+pair.Length+" triple probes "+total+" hits "+hits);
 if(hits!=0)throw new Exception("projection inconclusive on weight 5; must verify full syndromes");
 Console.WriteLine("certified all nonzero kernel vectors have weight >= 6");
 }
}
