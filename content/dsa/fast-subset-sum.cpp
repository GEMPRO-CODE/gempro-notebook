#include <vector>
#include <numeric>
#include <random>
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
#define rep(i,a,b) for (int i = (a); i < (b); i++)

mt19937 rng(random_device{}());

// begin template //
vi subSum(const vi &x) {
	vi f(reduce(all(x))+1,-1), q{0}, r;
	ll s = 0, d = 0;
	rep(i,0,sz(x)) if (int a = x[i]) {
		s += a;
		r.clear();
		for (int v : q) for (ll t : {v+d,s-v})
			while (a <= t && t <= s && f[t] < 0 &&
				(t == a || (f[t-a] >= 0 && f[t-a] < i)))
				f[t] = i, r.pb(t), t += d;
		swap(q,r);
		d = a;
	}
	return f;
}
// end template //

int main() {
	cin.tie(0)->sync_with_stdio(0);
}
