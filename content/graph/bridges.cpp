#include <vector>
#include <random>
#include <algorithm>
#include <iostream>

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
vi bridges(vector<vi> &g) {
	int n = sz(g), ti = 0, cc = 0;
	vi num(n), st, comp(n);
	auto dfs = [&](auto &&self,int v,int p) -> int {
		int low = num[v] = ++ti;
		st.pb(v);
		for (int u : g[v]) {
			if (u == p) { p = -1; continue; }
			low = min(low,num[u] ? num[u] : self(self,u,v));
		}
		if (low == num[v]) {
			int u;
			do { u = st.back(); st.pop_back(); comp[u] = cc; } while (u != v);
			cc++;
		}
		return low;
	};
	rep(i,0,n) if (!num[i]) dfs(dfs,i,-1);
	return comp;
}
// end template //

int main() {
	cin.tie(0)->sync_with_stdio(0);
}
