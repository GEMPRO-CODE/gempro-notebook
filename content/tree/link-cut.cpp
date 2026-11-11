#include <algorithm>
#include <iostream>
#include <vector>
using namespace std;
using ll = long long;

// begin template //
template<class S, auto op, auto e>
struct LinkCut {
	struct Node { int c[2] = {}, p = 0; bool rev = 0;
		S val = e(), s[2] = {e(),e()};
		void flip() { swap(c[0],c[1]); swap(s[0],s[1]); rev ^= 1; }
	};
	vector<Node> t;
	vector<int> st;
	LinkCut(int n) : t(n+1) {}
	bool rt(int x) { int p = t[x].p; return t[p].c[0] != x && t[p].c[1] != x; }
	void pull(int x) {
		auto &v = t[x];
		for (int d : {0,1}) v.s[d] = op(op(t[v.c[d]].s[d],v.val),t[v.c[d^1]].s[d]);
	}
	void push(int x) {
		if (t[x].rev) for (int y : t[x].c) if (y) t[y].flip();
		t[x].rev = 0;
	}
	void rot(int x) {
		int p = t[x].p, g = t[p].p, d = t[p].c[1] == x;
		if (!rt(p)) t[g].c[t[g].c[1] == p] = x;
		t[t[p].c[d] = t[x].c[d^1]].p = p;
		t[x].p = g; t[x].c[d^1] = p; t[p].p = x;
		pull(p);
	}
	void splay(int x) {
		st = {x};
		for (int y = x; !rt(y); ) st.push_back(y = t[y].p);
		while (!st.empty()) push(st.back()), st.pop_back();
		while (!rt(x)) {
			int p = t[x].p, g = t[p].p;
			if (!rt(p)) rot((t[p].c[1] == x) ==
				(t[g].c[1] == p) ? p : x);
			rot(x);
		}
		pull(x);
	}
	void access(int x) {
		for (int u = x, y = 0; u; y = u, u = t[u].p)
			splay(u), t[u].c[1] = y, pull(u);
		splay(x);
	}
	void makeRoot(int x) { access(x); t[x].flip(); }
	int root(int x) {
		access(x);
		while (push(x),t[x].c[0]) x = t[x].c[0];
		splay(x); return x;
	}
	bool connected(int u, int v) { return root(u) == root(v); }
	bool link(int u, int v) {
		makeRoot(u); if (root(v) == u) return false;
		t[u].p = v; return true;
	}
	bool cut(int u, int v) {
		makeRoot(u); access(v);
		if (t[v].c[0] != u || t[u].c[1]) return false;
		t[v].c[0] = t[u].p = 0; pull(v); return true;
	}
	void set(int u, S val) { access(u); t[u].val = val; pull(u); }
	S query(int u, int v) { makeRoot(u); access(v); return t[v].s[0]; }
};
// end template //

// Test at https://judge.yosupo.jp/problem/dynamic_tree_vertex_set_path_composite

const ll MOD = 998244353;
struct Affine { ll a, b; };
Affine compose(Affine f, Affine g) { // f first, then g
	return {g.a*f.a%MOD, (g.a*f.b+g.b)%MOD};
}
Affine affineIdentity() { return {1, 0}; }
using PathComposite = LinkCut<Affine, compose, affineIdentity>;

int main() {
	ios::sync_with_stdio(false);
	cin.tie(nullptr);
	int n, q;
	cin >> n >> q;
	PathComposite t(n);
	for (int i = 1; i <= n; ++i) {
		ll a, b; cin >> a >> b;
		t.set(i, {a, b});
	}
	for (int i = 1; i < n; ++i) {
		int u, v; cin >> u >> v;
		t.link(u+1, v+1);
	}
	while (q--) {
		int type; cin >> type;
		if (type == 0) {
			int u, v, w, x; cin >> u >> v >> w >> x;
			t.cut(u+1, v+1); t.link(w+1, x+1);
		} else if (type == 1) {
			int p; ll a, b; cin >> p >> a >> b;
			t.set(p+1, {a, b});
		} else {
			int u, v; ll x; cin >> u >> v >> x;
			auto f = t.query(u+1, v+1);
			cout << (f.a*x+f.b)%MOD << '\n';
		}
	}
}
