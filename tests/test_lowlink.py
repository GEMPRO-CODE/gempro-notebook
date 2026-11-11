from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMPILER = shutil.which('g++')


@unittest.skipUnless(COMPILER, 'g++ required')
class LowlinkTests(unittest.TestCase):
    def test_blocks_and_bridge_components_against_brute_force(self):
        source = '#include <bits/stdc++.h>\n#include <cassert>\n'
        for name in ('bridges.cpp', 'block-cut-tree.cpp'):
            text = (ROOT / 'content/graph' / name).read_text()
            source += text.split('// end template //')[0] + '\n' if name == 'bridges.cpp' else (
                text.split('// begin template //')[1].split('// end template //')[0] + '\n')
        source += r'''
int components(const vector<vi>& g,int mask) {
    int ans=0;
    while(mask) {
        ++ans;int s=__builtin_ctz(unsigned(mask));vi q{s};mask^=1<<s;
        for(int i=0;i<sz(q);++i)for(int u:g[q[i]])if(mask>>u&1)q.pb(u),mask^=1<<u;
    }
    return ans;
}
void check(int n,vector<pii> edges) {
    vector<vi> g(n);
    for(auto [u,v]:edges)g[u].pb(v),g[v].pb(u);
    auto original=g;auto comp=bridges(g);auto t=bct(g);assert(g==original);
    int base=components(g,(1<<n)-1);
    vector<vi> h(n);
    for(int e=0;e<sz(edges);++e) {
        vector<vi> without(n);
        for(int j=0;j<sz(edges);++j)if(e!=j){auto [u,v]=edges[j];without[u].pb(v);without[v].pb(u);}
        auto [u,v]=edges[e];bool bridge=components(without,(1<<n)-1)>base;
        assert((comp[u]!=comp[v])==bridge);
        if(!bridge)h[u].pb(v),h[v].pb(u);
    }
    for(int s=0;s<n;++s) {
        vi q{s},seen(n);seen[s]=1;
        for(int i=0;i<sz(q);++i)for(int u:h[q[i]])if(!seen[u])seen[u]=1,q.pb(u);
        for(int u=0;u<n;++u)assert((comp[s]==comp[u])==bool(seen[u]));
        bool art=components(g,((1<<n)-1)^(1<<s))>base;
        assert((sz(t[s])>1)==art);
    }
    // Maximal connected induced vertex sets without an articulation are blocks.
    vector<int> candidates;
    for(int mask=1;mask<(1<<n);++mask) {
        bool ok=components(g,mask)==1;
        for(int v=0;v<n && ok;++v)if(mask>>v&1)ok=components(g,mask^(1<<v))<=1;
        if(ok)candidates.pb(mask);
    }
    set<int> want,got;
    for(int mask:candidates) {
        bool maximal=true;
        for(int other:candidates)if(other!=mask && (other&mask)==mask)maximal=false;
        if(maximal)want.insert(mask);
    }
    for(int b=n;b<sz(t);++b) {
        int mask=0;assert(!t[b].empty());
        for(int u:t[b]) {
            assert(0<=u&&u<n&&!(mask>>u&1));mask|=1<<u;
            assert(count(all(t[u]),b)==1);
        }
        assert(got.insert(mask).second);
    }
    for(int u=0;u<n;++u)for(int b:t[u]) {
        assert(n<=b&&b<sz(t));assert(count(all(t[b]),u)==1);
    }
    assert(got==want);
    ll total=0;for(auto &a:t)total+=a.size();
    assert(total/2==sz(t)-base); // The incidence graph is a forest.
}
int main() {
    for(int n=0;n<=5;++n)for(int mask=0;mask<(1<<(n*(n-1)/2));++mask) {
        vector<pii> es;int k=0;
        for(int u=0;u<n;++u)for(int v=u+1;v<n;++v,++k)if(mask>>k&1)es.eb(u,v);
        check(n,es);
    }
    mt19937 gen(919);
    for(int it=0;it<500;++it) {
        int n=1+gen()%8;vector<pii> es;
        for(int u=0;u<n;++u)for(int v=u;v<n;++v)
            for(int copies=gen()%4;copies--;)es.eb(u,v);
        shuffle(all(es),gen);check(n,es);
    }
    check(4,{{0,1},{0,1},{1,2},{2,3},{3,1},{1,1}});
}
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'test.cpp').write_text(source)
            result = subprocess.run(
                [COMPILER, '-std=c++20', '-O2', '-fsanitize=undefined',
                 '-fno-sanitize-recover=all', str(path / 'test.cpp'), '-o', str(path / 'test')],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([str(path / 'test')], capture_output=True,
                                    text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
