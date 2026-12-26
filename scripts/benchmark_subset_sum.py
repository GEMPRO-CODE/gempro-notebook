#!/usr/bin/env python3
"""Compare the notebook's reconstructing subset sum with GNU dynamic_bitset."""

import argparse
import json
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CPP = r'''
#include <bits/stdc++.h>
#include <cassert>
#include <fstream>
#include <sys/resource.h>
#include <tr2/dynamic_bitset>
using namespace std;
using vi=vector<int>;
using ll=long long;
#define pb push_back
#define all(x) begin(x),end(x)
#define sz(x) int((x).size())
#define rep(i,a,b) for(int i=a;i<b;++i)
namespace notebook {
NOTEBOOK
}
vi gnuSum(vi x) {
    int s=reduce(all(x));
    std::tr2::dynamic_bitset<> bs(s+1);bs[0]=1;
    vi p(s+1,-1);
    rep(i,0,sz(x)) {
        auto add=bs<<x[i];add-=bs;
        for(auto j=add.find_first();j<add.size();j=add.find_next(j))p[j]=i;
        bs|=add;
    }
    return p;
}
vector<pair<string,vi>> cases() {
    vector<pair<string,vi>> c;
    auto add=[&](string name,vi x){c.emplace_back(name,move(x));};
    mt19937 gen(1431);
    auto random=[&](int n,int lo,int hi){vi x(n);for(int &v:x)v=lo+gen()%(hi-lo+1);return x;};
    add("empty",{});
    add("one zero",{0});
    add("100k zeros",vi(100000,0));
    add("single large value",{8000000});
    add("2k ones",vi(2000,1));
    add("30k ones",vi(30000,1));
    add("20k binary values",random(20000,0,1));
    add("8k small random [0,31]",random(8000,0,31));
    add("4k repeated 63",vi(4000,63));
    add("4k repeated 64",vi(4000,64));
    add("4k repeated 65",vi(4000,65));
    add("1k repeated 1024",vi(1000,1024));
    add("5k random [32,96]",random(5000,32,96));
    auto x=random(1200,1,1000);
    add("1.2k medium random",x);
    sort(all(x));add("medium ascending",x);
    reverse(all(x));add("medium descending",x);
    add("80 large random [1,100k]",random(80,1,100000));
    add("8 huge random [500k,1m]",random(8,500000,1000000));
    x.clear();for(int i=0;i<20;++i)x.push_back(1<<i);
    add("powers of two ascending",x);
    reverse(all(x));add("powers of two descending",x);
    shuffle(all(x),gen);add("powers of two shuffled",x);
    x.clear();for(int v=1,i=0;i<13;++i,v*=3)x.push_back(v);
    add("sparse powers of three",x);
    x=vi(2000,1);x.insert(x.begin(),1000000);add("large first, then ones",x);
    reverse(all(x));add("ones, then large last",x);
    x.clear();for(int i=0;i<20;++i)x.push_back(1<<i);
    x.resize(2020,0);add("dense sums, then 2k zeros",x);
    x.clear();for(int i=0;i<14;++i)x.push_back(64<<i);
    add("64-aligned powers",x);
    x.resize(2014,0);add("sparse sums, then 2k zeros",x);
    x=random(2000,0,5);for(int &v:x)v=array{0,1,63,64,65,1024}[v];
    add("mixed zero and word boundaries",x);
    return c;
}
void verify(const vi &x,const vi &p) {
    assert(sz(p)==accumulate(all(x),0)+1 && p[0]==-1);
    for(int s=1;s<sz(p);++s)if(p[s]>=0) {
        int i=p[s],prev=s-x[i];
        assert(i<sz(x) && x[i]>0 && prev>=0);
        assert(!prev || (p[prev]>=0 && p[prev]<i));
    }
}
int main(int argc,char **argv) {
    auto c=cases();string action=argv[1];
    if(action=="list") {
        for(int i=0;i<sz(c);++i) {
            auto &[name,x]=c[i];cout<<i<<'\t'<<name<<'\t'<<x.size()<<'\t'<<accumulate(all(x),0)<<'\n';
        }
        return 0;
    }
    if(action=="check") {
        mt19937 gen(1432);
        for(int trial=0;trial<2000;++trial) {
            vi x(gen()%30);for(int &v:x)v=gen()%16;
            auto a=notebook::subSum(x),b=gnuSum(x);assert(a==b);verify(x,a);
            vector<bool> reachable(a.size());reachable[0]=true;
            for(int v:x)for(int s=sz(a)-1;s>=v;--s)reachable[s]=reachable[s]||reachable[s-v];
            for(int s=1;s<sz(a);++s)assert(reachable[s]==(a[s]>=0));
        }
        for(auto &[name,x]:c) {
            auto a=notebook::subSum(x),b=gnuSum(x);assert(a==b);verify(x,a);
        }
        cout<<"Verified 2000 brute-force cases and all benchmark predecessor arrays.\n";return 0;
    }
    auto &x=c.at(stoi(argv[2])).second;
    auto start=chrono::steady_clock::now();
    auto p=action=="linear" ? notebook::subSum(x) : gnuSum(x);
    double seconds=chrono::duration<double>(chrono::steady_clock::now()-start).count();
    rusage usage{};getrusage(RUSAGE_SELF,&usage);
    long rss=usage.ru_maxrss;
#ifdef __linux__
    // VmHWM excludes the Python parent's inherited getrusage high-water mark.
    ifstream status("/proc/self/status");string line;
    while(getline(status,line))if(line.rfind("VmHWM:",0)==0)rss=stol(line.substr(6));
#endif
#ifdef __APPLE__
    rss/=1024;
#endif
    uint64_t checksum=0;
    for(int v:p)checksum=checksum*1000003+uint64_t(v+1);
    cout<<setprecision(12)<<seconds<<' '<<rss<<' '<<checksum<<'\n';
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repeats', type=int, default=5)
    parser.add_argument('--output', type=Path, default=ROOT / 'out/subset-sum-benchmark.json')
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error('--repeats must be positive')
    compiler = shutil.which('g++')
    if not compiler:
        parser.error('g++ with libstdc++ is required')
    source = (ROOT / 'content/dsa/fast-subset-sum.cpp').read_text()
    snippet = source.split('// begin template //')[1].split('// end template //')[0]
    results = []
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        (path / 'bench.cpp').write_text(CPP.replace('NOTEBOOK', snippet))
        subprocess.run([compiler, '-std=c++20', '-O2', str(path / 'bench.cpp'),
                        '-o', str(path / 'bench')], check=True)
        def run(*params):
            return subprocess.check_output([str(path / 'bench'), *map(str, params)], text=True)
        print(run('check').strip(), flush=True)
        cases = [line.split('\t') for line in run('list').splitlines()]
        for case, name, n, total in cases:
            samples = {'linear': [], 'gnu': []}
            checksums = set()
            for repeat in range(args.repeats):
                # Alternate order, with a fresh process for each memory measurement.
                for kind in (('linear', 'gnu') if repeat % 2 == 0 else ('gnu', 'linear')):
                    seconds, rss, checksum = run(kind, case).split()
                    samples[kind].append({'seconds': float(seconds), 'peak_rss_kib': int(rss)})
                    checksums.add(checksum)
            if len(checksums) != 1:
                raise RuntimeError(f'Result mismatch in {name}')
            item = {'name': name, 'n': int(n), 'sum': int(total), 'samples': samples}
            for kind in samples:
                item[kind + '_ms'] = statistics.median(s['seconds'] for s in samples[kind]) * 1000
                item[kind + '_rss_mib'] = statistics.median(s['peak_rss_kib'] for s in samples[kind]) / 1024
            item['gnu_over_linear'] = item['gnu_ms'] / item['linear_ms']
            results.append(item)
            print(f"{name:34} {item['linear_ms']:9.3f} {item['gnu_ms']:9.3f} ms  "
                  f"GNU/linear={item['gnu_over_linear']:.2f}", flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = {'compiler': subprocess.check_output([compiler, '--version'], text=True).splitlines()[0],
              'platform': platform.platform(), 'flags': ['-std=c++20', '-O2'],
              'repeats': args.repeats,
              'memory_metric': 'peak process RSS; Linux /proc/self/status VmHWM, otherwise getrusage',
              'cases': results}
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    rows = ['| Input | n | Sum | Current (ms) | GNU (ms) | GNU/current | Current RSS (MiB) | GNU RSS (MiB) |',
            '|---|---:|---:|---:|---:|---:|---:|---:|']
    for r in results:
        rows.append(f"| {r['name']} | {r['n']} | {r['sum']} | {r['linear_ms']:.3f} | "
                    f"{r['gnu_ms']:.3f} | {r['gnu_over_linear']:.2f}× | "
                    f"{r['linear_rss_mib']:.2f} | {r['gnu_rss_mib']:.2f} |")
    args.output.with_suffix('.md').write_text('\n'.join(rows) + '\n')
    print(f'Results: {args.output}', flush=True)


if __name__ == '__main__':
    main()
