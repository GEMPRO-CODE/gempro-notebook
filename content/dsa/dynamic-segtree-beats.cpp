#include <algorithm>
#include <cassert>
#include <climits>
#include <vector>
using namespace std;
using ll = long long;

// begin template //
template<class S, auto op, auto e, class U, auto mapping, auto compose, auto id, auto init>
struct DynamicSegtreeBeats {
	struct Node { S s; U tag; int a = -1, b = -1; };
	vector<Node> t;
	ll n;
	DynamicSegtreeBeats(ll n): n(n) { make(0,n); }
	int make(ll l, ll r) {
		t.push_back({init(l,r),id()}); return int(t.size())-1;
	}
	void pull(int i) { t[i].s = op(t[t[i].a].s,t[t[i].b].s); }
	void set(ll p, S x) {
		walk(p,p+1,[&](int i) { t[i].s = x; t[i].tag = id(); return true; });
	}
	template<bool full=false> void apply(ll l, ll r, U u, int i=0, ll a=0, ll b=-1) {
		walk<true,full>(l,r,[&](int j) {
			if (!mapping(u,t[j].s)) return false;
			t[j].tag = compose(u,t[j].tag); return true;
		},i,a,b);
	}
	S query(ll l, ll r) {
		S ans = e();
		walk<false>(l,r,[&](int i) { ans = op(ans,t[i].s); return true; });
		return ans;
	}
	template<bool change=true, bool full=false> void walk(ll l, ll r, auto f, int i=0, ll a=0, ll b=-1) {
		if (!full && b < 0) b = n;
		if (!full && (l >= r || r <= a || b <= l)) return;
		if ((full || (l <= a && b <= r)) && f(i)) return;
		assert(b-a > 1);
		ll m = a+(b-a)/2;
		if (t[i].a < 0) {
			int x = make(a,m), y = make(m,b);
			t[i].a = x; t[i].b = y;
		}
		U u = t[i].tag; t[i].tag = id();
		apply<true>(a,m,u,t[i].a,a,m); apply<true>(m,b,u,t[i].b,m,b);
		walk<change,full>(l,r,f,t[i].a,a,m); walk<change,full>(l,r,f,t[i].b,m,b);
		if constexpr (change) pull(i);
	}
};
// end template //

// Example: range chmin and range sum, initially zero.
// Values must exceed LLONG_MIN; all arithmetic must fit in ll.
namespace chmin_sum {
struct S { ll sum, mx, second, count; };
S e() { return {0,LLONG_MIN,LLONG_MIN,0}; }
S leaf(ll x, ll count=1) { return {x*count,x,LLONG_MIN,count}; }
S init(ll l, ll r) { return leaf(0,r-l); }
S op(S a, S b) {
	if (!a.count) return b;
	if (!b.count) return a;
	if (a.mx < b.mx) swap(a,b);
	return {a.sum+b.sum,a.mx,
		max(a.second,a.mx == b.mx ? b.second : b.mx),
		a.count+(a.mx == b.mx ? b.count : 0)};
}
bool mapping(ll cap, S &s) {
	if (s.mx <= cap) return true;
	if (cap <= s.second) return false;
	s.sum -= (s.mx-cap)*s.count;
	s.mx = cap;
	return true;
}
ll compose(ll a, ll b) { return min(a,b); }
ll id() { return LLONG_MAX; }
using Tree = DynamicSegtreeBeats<S,op,e,ll,mapping,compose,id,init>;
}
