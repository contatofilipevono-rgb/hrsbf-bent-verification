using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
public class Periods {
 class Cell{
  public int o,t;public int[] b;
  public Cell(int point,int[] vectors,int count){
   b=Basis(vectors);o=Reduce(point,b);t=count;
  }
  public string Key(){return o+"/"+string.Join(",",b);}
 }
 static int Reduce(int x,int[] b){foreach(int v in b)x=Math.Min(x,x^v);return x;}
 static int[] Basis(int[] vs){
  var b=new List<int>();
  foreach(int x in vs){
   int u=Reduce(x,b.ToArray());if(u==0)continue;
   for(int i=0;i<b.Count;i++)b[i]=Math.Min(b[i],b[i]^u);
   b.Add(u);b.Sort((a,c)=>c.CompareTo(a));
  }return b.ToArray();
 }
 static Dictionary<string,Cell> Grow(Dictionary<string,Cell> cells,int[] pts,int v,int target){
  var result=new Dictionary<string,Cell>();
  foreach(var d in cells.Values){
   var count=new Dictionary<int,int>();
   foreach(int x in pts){int z=Reduce(x,d.b);count.TryGetValue(z,out int n);count[z]=n+1;}
   if(count[d.o]!=d.t)throw new Exception("cell occupancy");
   if(d.t>=target){
    for(int x=0;x<8192;x++) if(x<(x^v)&&Reduce(x,d.b)==x&&!count.ContainsKey(x))count[x]=0;
   }
   foreach(var kv in count)if(kv.Key!=d.o && kv.Value+d.t>=target){
    var extended=new Cell(d.o,d.b.Append(d.o^kv.Key).ToArray(),kv.Value+d.t);
    result.TryAdd(extended.Key(),extended);
   }
  }
  return result;
 }
 public static void Verify(string file){
  int[] pts=File.ReadAllText(file).Split((char[])null,StringSplitOptions.RemoveEmptyEntries).Select(int.Parse).ToArray();
  var gamma=new HashSet<int>(pts);
  int[] sq=new int[8192];
  for(int x=0;x<8192;x++){
   int s=0;for(int j=0;j<13;j++)if((x&(1<<j))!=0)s^=1<<(2*j);
   for(int j=24;j>=13;j--)if((s&(1<<j))!=0)s^=0x201b<<(j-13);
   sq[x]=s;
  }
  if(gamma.Any(x=>!gamma.Contains(sq[x])))throw new Exception("Frobenius");
  var done=new HashSet<int>();int dirs=0;
  long[] totals=new long[7];
  for(int v=1;v<8192;v++){
   if(done.Contains(v))continue;
   int next=v;do{done.Add(next);next=sq[next];}while(next!=v);
   dirs++;
   int[] paired=pts.Where(x=>x<(x^v)&&gamma.Contains(x^v)).OrderBy(x=>x).ToArray();
   var lookup=new HashSet<int>(paired);
   var cells=new Dictionary<string,Cell>();
   for(int i=0;i<paired.Length;i++)for(int j=0;j<i;j++)for(int k=0;k<j;k++){
    int a=paired[i],b=paired[j],c=paired[k],t=a^b^c;
    if(t>a&&lookup.Contains(t)){
     var d=new Cell(a,new[]{a^b,a^c},4);cells.Add(d.Key(),d);
    }
   }
   totals[2]+=cells.Count;
   int[] targets={6,8,13,21};
   for(int k=0;k<4;k++){
    cells=Grow(cells,paired,v,targets[k]);totals[k+3]+=cells.Count;
   }
   if(cells.Count!=0)throw new Exception("surviving 6-flat for direction "+v);
  }
  if(done.Count!=8191||dirs!=631)throw new Exception("direction coverage");
  Console.WriteLine("direction representatives "+dirs+" quotient flats per search stage "+string.Join(",",totals.Skip(2)));
  Console.WriteLine("certified no 7-flat with 21 complete punctured pairs parallel to one of its directions");
 }
}
