#include <vector>
#include <random>
#include <iostream>
#include <algorithm>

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
vector<vi> bct(vector<vi> &g) {
	int n = sz(g), ti = 0;
	vector<vi> t(n);
	vi num(n), st;
	auto dfs = [&](auto &&self,int v,int p) -> int {
		int low = num[v] = ++ti;
		st.pb(v);
		for (int u : g[v]) {
			if (u == p) { p = -1; continue; }
			if (num[u]) low = min(low,num[u]);
			else {
				int x = self(self,u,v); low = min(low,x);
				if (x < num[v]) continue;
				int b = sz(t), w;
				t.pb({v}); t[v].pb(b);
				do {
					w = st.back(); st.pop_back();
					t[b].pb(w); t[w].pb(b);
				} while (w != u);
			}
		}
		return low;
	};
	rep(i,0,n) if (!num[i]) {
		dfs(dfs,i,-1); st.pop_back();
		if (t[i].empty()) t.pb({i}), t[i].pb(sz(t)-1);
	}
	return t;
}
// end template //

// Test at: https://judge.yosupo.jp/problem/biconnected_components

int main() {
	cin.tie(0)->sync_with_stdio(0);
	int n, m;
	cin >> n >> m;
	vector<vector<int>> g(n);
	for (int i = 0; i < m; i++) {
		int a, b;
		cin >> a >> b;
		g[a].push_back(b);
		g[b].push_back(a);
	}
	auto t = bct(g);
	cout << sz(t) - sz(g) << endl;
	for (int i = n; i < sz(t); i++) {
		cout << sz(t[i]) << ' ';
		for (int j: t[i]) cout << j << ' ';
		cout << endl;
	}
}
