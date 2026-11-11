#include <vector>
#include <string>
#include <numeric>
#include <algorithm>
#include <random>

using namespace std;

using ll = long long;
using ld = long double;
using pii = pair<int, int>;
using pll = pair<ll, ll>;
using vi = vector<int>;

#define pb push_back
#define eb emplace_back
#define fi first
#define se second
#define all(x) begin(x), end(x)
#define sz(x) (int)(x).size()
#define rep(i,a,b) for (int i = (a); i < (b); ++i)

mt19937 rng(random_device{}());

// begin template //
pair<vi,vi> sufArr(string &s) {
	int n = sz(s), k = 0;
	vi c(n), d(n), sa(n), sb(n), cnt(n+1);
	iota(all(sa),0);
	sort(all(sa),[&](int i,int j) { return s[i]<s[j]; });
	c[sa[0]] = 1;
	rep(i,1,n) c[sa[i]] = c[sa[i-1]]+(s[sa[i]] != s[sa[i-1]]);
	for (int k=1; c[sa[n-1]]<n; k*=2) {
		int j = 0; rep(i,n-k,n) sb[j++] = i;
		for (int i : sa) if (i >= k) sb[j++] = i-k;
		cnt.assign(n+1,0); for (int i : sb) cnt[c[i]+1]++;
		rep(i,0,n) cnt[i+1] += cnt[i];
		for (int i : sb) sa[cnt[c[i]]++] = i;
		auto C = [&](int i) { return i<n ? c[i] : 0; };
		d[sa[0]] = 1; rep(i,1,n) {
			int a = sa[i-1], b = sa[i];
			d[b] = d[a]+(c[a] != c[b] || C(a+k) != C(b+k));
		}
		c.swap(d);
	}
	d[0] = 0; rep(i,0,n) {
		if (c[i] == 1) { k = 0; continue; }
		int j = sa[c[i]-2];
		while (i+k<n && j+k<n && s[i+k] == s[j+k]) k++;
		d[c[i]-1] = k;
		if (k) k--;
	}
	return {sa,d};
}
// end template //
