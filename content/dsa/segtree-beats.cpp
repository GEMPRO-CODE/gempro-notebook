#include <cassert>
#include <vector>
using namespace std;
using ll = long long;

// begin template //
template<class S, auto op, auto e, class U, auto mapping, auto compose, auto id, auto init>
struct SegtreeBeats {
	vector<S> t;
	vector<U> d;
	int n;
	SegtreeBeats(int n): t(4*n,e()), d(4*n,id()), n(n) { build(1,0,n); }
	void build(int i, int l, int r) {
		if (r-l == 1) { t[i] = init(l,r); return; }
		int m = l+(r-l)/2;
		build(i*2,l,m); build(i*2+1,m,r); pull(i);
	}
	void pull(int i) { t[i] = op(t[i*2],t[i*2+1]); }
	void set(int p, S x) {
		walk(p,p+1,[&](int i) { t[i] = x; d[i] = id(); return true; });
	}
	template<bool full=false> void apply(int l, int r, U u, int i=1, int a=0, int b=-1) {
		walk<true,full>(l,r,[&](int j) {
			if (!mapping(u,t[j])) return false;
			d[j] = compose(u,d[j]); return true;
		},i,a,b);
	}
	S query(int l, int r) {
		S ans = e();
		walk<false>(l,r,[&](int i) { ans = op(ans,t[i]); return true; });
		return ans;
	}
	template<bool change=true, bool full=false> void walk(int l, int r, auto f, int i=1, int a=0, int b=-1) {
		if (!full && b < 0) b = n;
		if (!full && (l >= r || r <= a || b <= l)) return;
		if ((full || (l <= a && b <= r)) && f(i)) return;
		assert(b-a > 1);
		int m = a+(b-a)/2;
		U u = d[i]; d[i] = id();
		apply<true>(a,m,u,i*2,a,m); apply<true>(m,b,u,i*2+1,m,b);
		walk<change,full>(l,r,f,i*2,a,m); walk<change,full>(l,r,f,i*2+1,m,b);
		if constexpr (change) pull(i);
	}
};
// end template //
