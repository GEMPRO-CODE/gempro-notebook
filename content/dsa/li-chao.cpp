#include <vector>
#include <random>
#include <climits>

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
struct Line { ll a,b; ll operator()(int x) { return a*x+b; } };
struct LiChao {
	vector<Line> t;
	int n;
	LiChao(int n): t(4*n,{0,LLONG_MAX}), n(n) {}
	void insert(Line f) { insert(f,0,n,1); }
	void insert(Line f, int l, int r, int i) {
		int m = l+(r-l)/2;
		if (f(m) < t[i](m)) swap(f,t[i]);
		if (r-l == 1) return;
		if (t[i](l) < f(l)) insert(f,m,r,i*2+1);
		else insert(f,l,m,i*2);
	}
	Line query(int x) {
		Line f = t[1];
		for (int l=0,r=n,i=1; r-l > 1;) {
			int m = l+(r-l)/2;
			if (x < m) r = m, i *= 2;
			else l = m, i = i*2+1;
			if (t[i](x) < f(x)) f = t[i];
		}
		return f;
	}
};
// end template //
