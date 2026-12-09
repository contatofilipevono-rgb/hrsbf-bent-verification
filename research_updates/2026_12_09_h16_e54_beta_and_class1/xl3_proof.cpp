// Boolean degree-three Macaulay elimination with a checkable contradiction.
#include <cstdint>
#include <iostream>
#include <vector>

using Word = uint64_t;
struct Pivot {
    std::vector<Word> bits;
    std::vector<int> used;
    int row;
    int multiplier;
};

int main() {
    int n, cols, low, rows;
    if (!(std::cin >> n >> cols >> low >> rows)) return 1;
    const int words = (cols+63)/64;
    std::vector<std::vector<int>> m(n,std::vector<int>(low));
    std::vector<std::vector<int>> q(rows);
    for(auto& each:m) for(int& j:each) std::cin>>j;
    for(auto& eq:q) {
        int k; std::cin>>k;
        eq.resize(k);
        for(int& j:eq) std::cin>>j;
    }
    std::vector<int> at(cols,-1);
    std::vector<Pivot> piv;
    std::vector<Word> cur(words);
    std::vector<int> used;
    for(int v=-1;v<n;++v) {
        for(int i=0;i<rows;++i) {
            std::fill(cur.begin(),cur.end(),0);
            used.clear();
            int w=0;
            for(int col:q[i]) {
                int j=v<0?col:m[v][col];
                cur[j/64]^=Word(1)<<(j%64);
                if (j/64>w) w=j/64;
            }
            bool unity=false;
            for(;w>=0;) {
                if(!cur[w]) { --w; continue; }
                int col=64*w + 63-__builtin_clzll(cur[w]);
                if(col==0) { unity=true; break; }
                int id=at[col];
                if(id<0) {
                    at[col]=piv.size();
                    piv.push_back({std::vector<Word>(cur.begin(),cur.begin()+w+1),used,i,v});
                    break;
                }
                for(int j=0;j<=w;++j) cur[j]^=piv[id].bits[j];
                used.push_back(id);
            }
            if (unity) {
                std::vector<bool> selected(piv.size(),false);
                for (int j:used) selected[j]=!selected[j];
                std::cout<<"UNSAT "<<piv.size()<<"\n"<<i<<" "<<v<<"\n";
                for (int j=(int)piv.size()-1;j>=0;--j) {
                    if(!selected[j]) continue;
                    const auto& p=piv[j];
                    std::cout<<p.row<<" "<<p.multiplier<<"\n";
                    for(int k:p.used) selected[k]=!selected[k];
                }
                return 0;
            }
        }
        if(v%8==7) std::cerr<<"columns reduced after multiplier "<<v<<": "<<piv.size()<<"\n";
    }
    int linear=0,quad=0;
    for(int i=1;i<low;++i) if(at[i]>=0) {
        if(i<=n) ++linear;
        else ++quad;
    }
    std::cout<<"OPEN "<<piv.size()<<" "<<linear<<" "<<quad<<"\n";
    // For inspection: all derived rows with leading degree at most two.
    for(int i=1;i<low;++i) if(at[i]>=0) {
        const auto& p=piv[at[i]];
        std::cout<<i;
        for(int w=0;w<(int)p.bits.size();++w) {
            Word x=p.bits[w];
            while(x) {
                int j=__builtin_ctzll(x);
                std::cout<<" "<<64*w+j;
                x&=x-1;
            }
        }
        std::cout<<"\n";
    }
}
