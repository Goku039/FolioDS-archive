#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace banana::folio {
// Two halves of one closing handheld, aligned at the physical hinge.
// Frames use a snapshot and elapsed time. Even a skipped frame ends in black.
struct Shutdown {
	static constexpr int duration = 820;
	static double ease(double t) {
		t=std::clamp(t,0.,1.);
		return t*t*(3.-2.*t);
	}
	static void frame(uint32_t* out, const uint32_t* src, int w, int h, bool lower, double ms) {
		const uint32_t black=0xff000000u;
		std::fill_n(out,w*h,black);
		if(ms>=duration || w<=0 || h<=0) return;
		const double fold=ease(ms/480.);
		int half=std::lround(w*(.5-.44*fold));
		int high=std::lround(h*(1.-.89*fold));
		int edge=std::max(1,h/192);
		int gap=std::lround(edge*3*fold);
		if(ms>480) high=std::lround(high*(1.-ease((ms-480)/180)));
		if(ms>660) half=std::lround(half*(1.-ease((ms-660)/140)));
		int light=std::lround(255*(1.-ease(ms/455)));
		int glow=std::lround(255*ease(ms/210)*(1.-ease((ms-730)/90)));
		auto dim=[](uint32_t p,int k) {
			auto channel=[&](int n){return ((((p>>n)&255u)*k+127)/255)<<n;};
			return 0xff000000u | channel(16) | channel(8) | channel(0);
		};
		const int left=std::max(0,w/2-half), right=w-left;
		for(int d=0;d<std::max(high,edge) && d+gap<h;++d) {
			int y=lower ? gap+d : h-1-gap-d;
			for(int x=left;x<right;++x) {
				int i=y*w+x;
				bool rim=d<edge || d>=high-edge || x<left+edge || x>=right-edge;
				out[i]=rim && ms>=60 ? dim(ms<660?0xb2d9f0:0x88edb5,glow) : dim(src[i],light);
			}
		}
	}
};
}
