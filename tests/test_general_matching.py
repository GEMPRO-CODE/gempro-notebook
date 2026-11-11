from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMPILER = shutil.which('g++')


@unittest.skipUnless(COMPILER, 'g++ required')
class GeneralMatchingTests(unittest.TestCase):
    def test_blossoms_against_subset_dp(self):
        source = '#include <bits/stdc++.h>\n#include <cassert>\n'
        source += (ROOT / 'content/graph/matching.cpp').read_text().split('// end template //')[0]
        source += r'''
void check(vector<vi> g) {
    int n=g.size();auto original=g;auto m=matching(g);assert(g==original);
    vector<int> adj(n),dp(1<<n);int size=0;
    assert(int(m.size())==n);
    for(int v=0;v<n;++v) {
        for(int u:g[v])if(v!=u)adj[v]|=1<<u;
        if(m[v]<0){assert(m[v]==-1);continue;}
        assert(m[v]<n && m[v]!=v && m[m[v]]==v);
        assert(count(g[v].begin(),g[v].end(),m[v]));++size;
    }
    for(int mask=1;mask<(1<<n);++mask) {
        int v=__builtin_ctz(unsigned(mask)),rest=mask^(1<<v);
        dp[mask]=dp[rest];
        for(int candidates=rest&adj[v];candidates;candidates&=candidates-1) {
            int u=__builtin_ctz(unsigned(candidates));
            dp[mask]=max(dp[mask],1+dp[rest^(1<<u)]);
        }
    }
    assert(size==2*dp.back());
}
int main() {
    for(int n=0;n<=6;++n)for(int mask=0;mask<(1<<(n*(n-1)/2));++mask) {
        vector<vi> g(n);int bit=0;
        for(int u=0;u<n;++u)for(int v=u+1;v<n;++v,++bit)
            if(mask>>bit&1)g[u].push_back(v),g[v].push_back(u);
        check(g);
    }
    mt19937 gen(938);
    for(int it=0;it<2000;++it) {
        int n=1+gen()%14;vector<vi> g(n);
        for(int u=0;u<n;++u)for(int v=u;v<n;++v)if(gen()%5<=unsigned(it%5)) {
            int copies=1+gen()%3;
            while(copies--)g[u].push_back(v),g[v].push_back(u);
        }
        for(auto &a:g)shuffle(a.begin(),a.end(),gen);
        check(g);
    }
    // Connected odd cycles and overlapping blossoms, in many vertex orders.
    vector<pair<int,int>> es={{0,1},{1,2},{2,0},{2,3},{3,4},{4,2},
        {4,5},{5,6},{6,4},{0,7},{3,8},{6,9},{7,8},{8,9}};
    for(int it=0;it<300;++it) {
        vector<int> p(10);iota(p.begin(),p.end(),0);shuffle(p.begin(),p.end(),gen);
        vector<vi> g(10);for(auto [u,v]:es)g[p[u]].push_back(p[v]),g[p[v]].push_back(p[u]);
        for(auto &a:g)shuffle(a.begin(),a.end(),gen);
        check(g);
    }
}
'''
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p / 'test.cpp').write_text(source)
            result = subprocess.run(
                [COMPILER, '-std=c++20', '-O2', '-fsanitize=undefined',
                 '-fno-sanitize-recover=all', str(p / 'test.cpp'), '-o', str(p / 'test')],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([str(p / 'test')], capture_output=True,
                                    text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
