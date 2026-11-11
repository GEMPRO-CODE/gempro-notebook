from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMPILER = shutil.which('g++')


@unittest.skipUnless(COMPILER, 'g++ required')
class SuffixArrayTests(unittest.TestCase):
    def test_suffix_order_and_lcp(self):
        source = r'''
#include <cassert>
#include "strings/suffix-array.cpp"
void check(string s) {
    auto original=s;
    auto [sa,lcp]=sufArr(s);
    assert(s==original);
    int n=s.size();vi want(n);iota(all(want),0);
    sort(all(want),[&](int i,int j){return s.substr(i)<s.substr(j);});
    assert(sa==want && sz(lcp)==n && lcp[0]==0);
    for(int i=1;i<n;++i) {
        int k=0,a=sa[i-1],b=sa[i];
        while(a+k<n && b+k<n && s[a+k]==s[b+k])++k;
        assert(lcp[i]==k);
    }
}
int main() {
    for(int n=1;n<=10;++n) for(int mask=0;mask<(1<<n);++mask) {
        string s(n,'a');for(int i=0;i<n;++i)s[i]+=mask>>i&1;
        check(s);
    }
    mt19937 gen(906);
    for(int trial=0;trial<2000;++trial) {
        string s(1+gen()%150,0);
        for(char &c:s)c=gen()%(trial%2?4:128);
        check(s);
    }
    for(int n:{1,2,3,7,8,9,31,32,33,127,128,129}) {
        check(string(n,'x'));
        string s(n,'a');for(int i=0;i<n;++i)s[i]+=(i%3);
        check(s);
    }
    int n=200000;string s(n,'a');auto [sa,lcp]=sufArr(s);
    for(int i=0;i<n;++i)assert(sa[i]==n-1-i && lcp[i]==i);
}
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'test.cpp').write_text(source)
            result = subprocess.run(
                [COMPILER, '-std=c++20', '-O2', '-fsanitize=undefined',
                 '-fno-sanitize-recover=all', '-I', str(ROOT / 'content'),
                 str(path / 'test.cpp'), '-o', str(path / 'test')],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run([str(path / 'test')], capture_output=True,
                                    text=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr)
