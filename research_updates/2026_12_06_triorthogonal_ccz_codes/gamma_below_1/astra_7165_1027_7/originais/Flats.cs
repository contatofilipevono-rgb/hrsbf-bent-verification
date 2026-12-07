using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Numerics;
public class Flats {
 const int N=8192;
 readonly int[] pts, square=new int[N];
 readonly bool[] inside=new bool[N];
 readonly HashSet<string> processed=new HashSet<string>();
 readonly HashSet<string> dense5=new HashSet<string>();
 int best=0; int[] bestFlat=null;
 long full3=0, scanned3=0;
 Flats(string file) {
  pts=File.ReadAllText(file).Split((char[])null,StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
  foreach(int p in pts) inside[p]=true;
  for(int x=0;x<N;x++) {
   int s=0; for(int i=0;i<13;i++) if((x&(1<<i))!=0) s^=1<<(2*i);
   for(int i=24;i>=13;i--) if((s&(1<<i))!=0) s^=0x201b<<(i-13);
   square[x]=s;
  }
  if(pts.Length!=975 || pts.Any(x=>!inside[square[x]])) throw new Exception("puncture");
 }
 static int Top(int x) {return 1<<BitOperations.Log2((uint)x);}
 static int[] Basis(params int[] vectors) {
  int[] r=new int[13];
  foreach(int v in vectors) {
   int x=v;
   for(int i=12;i>=0;i--) if((x&(1<<i))!=0) {
    if(r[i]!=0) x^=r[i];
    else {r[i]=x;break;}
   }
  }
  for(int i=0;i<13;i++) if(r[i]!=0) for(int j=i+1;j<13;j++)
   if((r[j]&(1<<i))!=0) r[j]^=r[i];
  return r.Where(x=>x!=0).Reverse().ToArray();
 }
 static int[] Coset(int o,int[] b) {
  var a=new int[1<<b.Length]; a[0]=o; int len=1;
  foreach(int t in b){for(int i=0;i<len;i++)a[len+i]=a[i]^t;len*=2;}
  Array.Sort(a);return a;
 }
 static string Key(int[] a){return string.Join(",",a);}
 static int Reduce(int x,int[] b){foreach(int v in b) if((x&Top(v))!=0)x^=v;return x;}
 void Four(int origin,int a,int b,int c,int extra,int count) {
  int[] basis=Basis(a,b,c,extra);
  int o=Reduce(origin,basis);
  if(!processed.Add(o+"/"+Key(basis)))return;
  int[] counts=new int[N];
  foreach(int x in pts) counts[Reduce(x,basis)]++;
  if(counts[o]!=count)throw new Exception("flat counts");
  foreach(int p in pts){
   int z=Reduce(p,basis), t=counts[z]; if(z==o || t==0)continue;
   counts[z]=0;
   if(t+count<21)continue;
   int[] flat=Coset(origin,Basis(a,b,c,extra,z^o));
   if(flat.Length!=32 || flat.Count(x=>inside[x])!=t+count)throw new Exception("bad witness");
   for(int i=0;i<13;i++){
    if(!dense5.Add(Key(flat)))break;
    if(t+count>best){best=t+count;bestFlat=(int[])flat.Clone();}
    for(int j=0;j<flat.Length;j++) flat[j]=square[flat[j]];
    Array.Sort(flat);
   }
  }
 }
 void Three(int origin,int a,int b,int c) {
  full3++;
  int[] flat=Coset(origin,new[]{a,b,c});
  // Every Frobenius orbit retains a member of minimum first coordinate.
  int first=flat[0];
  for(int i=1;i<13;i++){
   for(int j=0;j<8;j++){
    flat[j]=square[flat[j]];
    if(flat[j]<first)return;
   }
  }
  scanned3++;
  int[] basis=Basis(a,b,c);
  int o=Reduce(origin,basis);
  int[] counts=new int[N]; foreach(int x in pts)counts[Reduce(x,basis)]++;
  foreach(int p in pts){
   int z=Reduce(p,basis),t=counts[z];if(z==o || t==0)continue;
   counts[z]=0;if(t>=4)Four(origin,a,b,c,z^o,t+8);
  }
 }
 void Run(){
  for(int a=1;a<N;a++){
   int[] pairs=pts.Where(x=>x<(x^a) && inside[x^a]).OrderBy(x=>x).ToArray();
   var planes=new Dictionary<int,List<int>>();
   for(int i=0;i<pairs.Length;i++)for(int j=i+1;j<pairs.Length;j++){
    int b=pairs[i]^pairs[j]; b=Math.Min(b,b^a); if(b<=a)continue;
    if(!planes.TryGetValue(b,out var list))planes.Add(b,list=new List<int>());
    list.Add(pairs[i]);
   }
   foreach(var kv in planes){
    int b=kv.Key;var list=kv.Value;
    for(int i=0;i<list.Count;i++)for(int j=i+1;j<list.Count;j++){
     int c=list[i]^list[j];c=Math.Min(Math.Min(c,c^a),Math.Min(c^b,c^a^b));
     if(c>b)Three(list[i],a,b,c);
    }
   }
  }
  Console.WriteLine("full affine binary 3-flats "+full3+" scanned after Frobenius filter "+scanned3);
  Console.WriteLine("distinct dense 4-flats scanned (partial orbits) "+processed.Count);
  Console.WriteLine("5-flats with >=21 points including all conjugates "+dense5.Count);
  Console.WriteLine("maximum intersection "+best+" physical weight "+(32-best));
  if(best<21) throw new Exception("no exact maximum witnessed");
  Console.WriteLine("plane "+Key(bestFlat));
  Console.WriteLine("Z "+Key(bestFlat.Where(x=>!inside[x]).ToArray()));
  File.WriteAllLines("planes21.txt",dense5.OrderBy(x=>x));
 }
 public static void Verify(string file){new Flats(file).Run();}
}
