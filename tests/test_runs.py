from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMPILER = shutil.which('g++')


@unittest.skipUnless(COMPILER, 'g++ required')
class RunsTests(unittest.TestCase):
    def test_minimal_period_and_maximality(self):
        code = (ROOT / 'content/strings/runs.cpp').read_text().split('int main()')[0]
        source = '#include <cassert>\n' + code + r'''
void check(string s) {
    auto copy=s;auto got=getRuns(s);assert(copy==s);
    set<tiii> expected,actual(got.begin(),got.end());assert(actual.size()==got.size());
    int n=s.size();
    for(int l=0;l<n;++l)for(int r=l+2;r<=n;++r) {
        int p=1;
        for(;p<r-l;++p) {
            bool period=true;for(int i=l+p;i<r;++i)period &= s[i]==s[i-p];
            if(period)break;
        }
        if(2*p>r-l)continue;
        if(l && s[l-1]==s[l+p-1])continue;
        if(r<n && s[r]==s[r-p])continue;
        expected.emplace(p,l,r);
    }
    assert(actual==expected);
}
int main() {
    for(int n=0;n<=12;++n)for(int mask=0;mask<(1<<n);++mask) {
        string s(n,'a');for(int i=0;i<n;++i)s[i]+=mask>>i&1;
        check(s);
    }
    mt19937 gen(926);
    for(int it=0;it<1500;++it) {
        string s(gen()%40,0);for(char &c:s)c=gen()%(it%2?3:128);
        check(s);
    }
    for(string s:{"abcabcabc", "mississippi", "abababacabababa", "aaaaabaaaaa"})check(s);
    for(int n:{1,2,3,31,32,33,63,64,65})check(string(n,'a'));
    string s(200000,'a');auto a=getRuns(s);
    assert((a==vector<tiii>{{1,0,200000}}));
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
