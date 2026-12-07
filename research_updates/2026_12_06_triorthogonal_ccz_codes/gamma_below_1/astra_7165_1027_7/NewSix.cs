using System;
using System.Linq;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using System.Collections.Generic;
public class NewSix {
 const int M=13, buckets=64, shards=4, size=1<<25;
 class Item { public int id,rep,next,tag; public ulong h;}
 static bool Canon(int i,int j,int k,int[] group,int[] rot){
  if(group[j]!=group[i])return true;
  for(int a=1;a<M;a++){
   int x=rot[i*M+a],y=rot[j*M+a],z=rot[k*M+a];
   if(y!=i && z!=i)continue;
   int lo=Math.Min(x,y==i?z:y),hi=Math.Max(x,y==i?z:y);
   if(lo<j || (lo==j&&hi<k)) return false;
  }
  return true;
 }
 public static void Verify(string file,int start=0,int end=buckets*shards,int workers=4){
  var rows=File.ReadAllLines(file).Select(line=>line.Split(' ')).Select(p=>new Item{id=int.Parse(p[0]),rep=int.Parse(p[1]),next=int.Parse(p[2]),h=ulong.Parse(p[3]),tag=int.Parse(p[4])}).OrderBy(x=>x.id==x.next?10000:x.rep).ThenBy(x=>x.id).ToArray();
  int n=rows.Length;
  var idx=Enumerable.Range(0,n).ToDictionary(i=>rows[i].id);
  var rot=new int[n*M];var hash=new ulong[n*M];var word=new int[n];var group=rows.Select(x=>x.rep).ToArray();
  for(int i=0;i<n;i++){
   int x=i; for(int r=0;r<M;r++){rot[i*M+r]=x;hash[i*M+r]=rows[x].h;word[i]|=(int)(rows[x].h&1)<<r;x=idx[rows[x].next];}
   if(x!=i)throw new Exception("orbit");
  }
  var orient=new int[1<<M];
  for(int x=0;x<orient.Length;x++){int min=x;
   for(int r=1;r<M;r++){int y=((x>>r)|(x<<(M-r)))&8191;if(y<min){min=y;orient[x]=r;}}
  }
  var groups=Enumerable.Range(0,buckets).Select(b=>Enumerable.Range(0,n).Where(i=>rows[i].tag==b).Reverse().ToArray()).ToArray();
  int[] tag=rows.Select(x=>x.tag).ToArray();
  var anchors=Enumerable.Range(0,n).Where(i=>rows[i].rep==rows[i].id && rows[i].next!=rows[i].id).ToArray();
  long total=0,hits=0,within=0;int complete=0;
  Parallel.For(start,end,new ParallelOptions{MaxDegreeOfParallelism=workers},()=>new ulong[size],(part,state,table)=>{
   int bucket=part/shards,shard=part%shards;
   Array.Clear(table,0,table.Length);long count=0,dup=0,internalHits=0;bool zero=false;
   foreach(int i in anchors){
    int wanted=tag[i]^bucket;
    for(int j=i+1;j<n-1;j++){
     int w=word[i]^word[j], gi=i*M,gj=j*M;
     foreach(int k in groups[wanted^tag[j]]){
      if(k<=j)break;
      if(!Canon(i,j,k,group,rot))continue;
      int signature=w^word[k],r=orient[signature],gk=k*M;
      ulong key=hash[gi+r]^hash[gj+r]^hash[gk+r];
      if(signature==0||signature==8191){
       ulong first=key;
       for(int t=1;t<M;t++){
        ulong v=hash[gi+t]^hash[gj+t]^hash[gk+t];if(v==first && t!=0)internalHits+=((int)(first&3)==shard?1:0);
        if(v<key)key=v;
       }
      }
      if((int)((key>>59)&3)!=shard)continue;
      count++;
      if(key==0){if(zero)dup++;zero=true;continue;}
      int at=(int)((key>>32)&(size-1));
      while(table[at]!=0 && table[at]!=key)at=(at+1)&(size-1);
      if(table[at]==key)dup++;else table[at]=key;
     }
    }
   }
   if(count>size*0.92)throw new Exception("insufficient bucket capacity");
   Interlocked.Add(ref total,count);Interlocked.Add(ref hits,dup);Interlocked.Add(ref within,internalHits);
   int done=Interlocked.Increment(ref complete);
   if((done%32)==0)Console.WriteLine("buckets "+done+" / "+(end-start));
   return table;
  },table=>{});
  Console.WriteLine("buckets ["+start+","+end+") triple orbits "+total+" between-key hits "+hits+" within-orbit hits "+within);
  if(start==0&&end==buckets*shards && total*M!=(long)n*(n-1)*(n-2)/6)throw new Exception("triple count mismatch");
  if(hits!=0||within!=0)throw new Exception("projected collision requires full check");
  if(start==0&&end==buckets*shards)Console.WriteLine("certified no weight-six kernel vector");
 }
}
