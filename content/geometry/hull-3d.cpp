#include <algorithm>
#include <array>
#include <bitset>
#include <cassert>
#include <climits>
#include <cmath>
#include <cstdint>
#include <limits>
#include <numeric>
#include <random>
#include <string>
#include <tuple>
#include <vector>

using namespace std;
using ll = long long;
using ld = long double;
using vi = vector<int>;
#define all(x) begin(x), end(x)
#define sz(x) (int)(x).size()
#define rep(i,a,b) for (int i = (a); i < (b); ++i)

#include <unordered_set>

// begin template //
struct Point3 {
	ll x,y,z;
	Point3 operator-(Point3 b) const { return {x-b.x,y-b.y,z-b.z}; }
	Point3 operator^(Point3 b) const { return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x}; }
	__int128 operator*(Point3 b) const { return (__int128)x*b.x+(__int128)y*b.y+(__int128)z*b.z; }
	bool operator==(const Point3&) const = default;
};
__int128 volume6(Point3 a, Point3 b, Point3 c, Point3 d) { return ((b-a)^(c-a))*(d-a); }
vector<array<int,3>> hull3D(const vector<Point3> &p) {
	int n = sz(p);
	if (n < 4) return {};
	vi id(n); iota(all(id),0);
	rep(k,1,4) {
		int i = k;
		while (i < n && (k == 1 ? p[id[i]] == p[0] : k == 2 ?
			((p[id[1]]-p[0])^(p[id[i]]-p[0])) == Point3{} :
			!volume6(p[0],p[id[1]],p[id[2]],p[id[i]]))) ++i;
		if (i == n) return {};
		swap(id[k],id[i]);
	}
	vector<array<int,3>> f = {{id[0],id[1],id[2]},{id[0],id[3],id[1]},
		{id[0],id[2],id[3]},{id[1],id[3],id[2]}};
	if (volume6(p[0],p[id[1]],p[id[2]],p[id[3]]) > 0)
		for (auto &t : f) swap(t[1],t[2]);
	rep(k,4,n) {
		unordered_set<uint64_t> boundary;
		int keep = 0;
		for (auto t : f) {
			if (volume6(p[t[0]],p[t[1]],p[t[2]],p[id[k]]) <= 0) f[keep++] = t;
			else rep(j,0,3) {
				uint64_t a = t[j], b = t[(j+1)%3];
				if (!boundary.erase((b<<32)|a)) boundary.insert((a<<32)|b);
			}
		}
		f.resize(keep);
		for (auto e : boundary) f.push_back({int(e>>32),int(uint32_t(e)),id[k]});
	}
	return f;
}
// end template //
