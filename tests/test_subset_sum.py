from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMPILER = shutil.which('g++')


@unittest.skipUnless(COMPILER, 'g++ required')
class SubsetSumTests(unittest.TestCase):
    def test_first_index_and_reconstruction(self):
        code = (ROOT / 'content/dsa/fast-subset-sum.cpp').read_text().split('int main()')[0]
        source = '#include <cassert>\n' + code + r'''
void check(const vi &x) {
    auto p = subSum(x);
    vi expected(accumulate(all(x),0)+1,-1);
    rep(i,0,sz(x)) if (x[i])
        for (int s=sz(expected)-1;s>=x[i];--s)
            if (expected[s]<0 && (s==x[i] || expected[s-x[i]]>=0))
                expected[s]=i;
    assert(p==expected);
    rep(s,1,sz(p)) if (p[s]>=0) {
        int last=sz(x);
        for (int t=s;t;t-=x[last]) {
            last=p[t];
            assert(last>=0 && x[last]>0 && x[last]<=t);
            assert(t==x[last] || p[t-x[last]]<last);
        }
    }
}
int main() {
    check({});
    rep(mask,0,1<<16) {
        vi x;
        rep(j,0,8) x.pb((mask >> (2*j)) & 3);
        check(x);
    }
    mt19937 gen(17);
    rep(i,0,1000) {
        vi x(gen()%35);
        for (int &a:x) a=gen()%100;
        check(x);
    }
    auto p=subSum(vi(200000,1));
    rep(i,1,200001) assert(p[i]==i-1);
}
'''
        with tempfile.TemporaryDirectory() as directory:
            exe = Path(directory) / 'test'
            subprocess.run([COMPILER, '-std=c++20', '-O2', '-fsanitize=undefined',
                            '-fno-sanitize-recover=all', '-x', 'c++', '-', '-o', exe],
                           input=source, text=True, check=True)
            subprocess.run([exe], check=True)
