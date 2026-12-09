#include <array>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>

using Word = uint64_t;
struct Monomial {
    std::array<int,3> vars;
    int degree;
};

int main() {
    int n,m,words,steps;
    if(std::scanf("%d %d %d %d",&n,&m,&words,&steps)!=4) return 1;
    int extent=n+1;
    std::vector<int> lookup(extent*extent*extent,-1);
    auto key = [extent](int a,int b,int c){return (a*extent+b)*extent+c;};
    std::vector<Monomial> mons;
    std::vector<std::vector<int>> incident(n);
    auto add = [&](std::array<int,3> v,int d){
        int id=mons.size();
        for(int j=0;j<d;j++) incident[v[j]].push_back(id);
        mons.push_back({v,d});
        lookup[key(v[0],v[1],v[2])]=id;
    };
    add({n,n,n},0);
    for(int a=0;a<n;a++) add({a,n,n},1);
    for(int a=0;a<n;a++) for(int b=a+1;b<n;b++) add({a,b,n},2);
    for(int a=0;a<n;a++) for(int b=a+1;b<n;b++) for(int c=b+1;c<n;c++) add({a,b,c},3);
    if(m!=int(mons.size())) return 2;
    std::vector<std::array<int,2>> ops(steps);
    for(auto &op:ops) if(std::scanf("%d %d",&op[0],&op[1])!=2) return 3;
    if(std::getchar()!='\n') return 4;
    std::vector<Word> data(size_t(m)*words);
    if(std::fread(data.data(),sizeof(Word),data.size(),stdin)!=data.size()) return 5;
    for(auto [i,j]:ops) {
        for(int src:incident[i]) {
            auto [v,d]=mons[src];
            std::array<int,3> w{n,n,n};
            int z=0;
            bool has_j=false;
            for(int k=0;k<d;k++) {
                if(v[k]==i) continue;
                has_j|=v[k]==j;
                w[z++]=v[k];
            }
            if(!has_j) {
                int k=z;
                while(k>0 && w[k-1]>j) {w[k]=w[k-1]; --k;}
                w[k]=j;
            }
            int dst=lookup[key(w[0],w[1],w[2])];
            if(dst<0 || dst==src) return 6;
            const Word *a=&data[size_t(src)*words];
            Word *b=&data[size_t(dst)*words];
            for(int k=0;k<words;k++) b[k]^=a[k];
        }
    }
    if(std::fwrite(data.data(),sizeof(Word),data.size(),stdout)!=data.size()) return 7;
}
