#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>

namespace banana::folio {
// The menu clears to the same white as boot. Three pairs of screen outlines
// return to the mark. The ink lifts first, then both LCDs dim together.
// Absolute timestamps allow the presenter to drop frames on a busy system.
struct Shutdown {
	static constexpr int clearMs = 180;
	static constexpr int duration = 1440;
	struct Echo { float offsetX, offsetY, width, alpha; };
	static float ramp(double t, double start, double end) {
		float x = float(std::clamp((t-start)/(end-start),0.,1.));
		return x*x*(3.f-2.f*x);
	}
	static float ink(double t) {
		return ramp(t,clearMs,375)*(1-ramp(t,860,1110));
	}
	static float screens(double t) {
		return ramp(t,clearMs,345)*(1-ramp(t,1010,1220));
	}
	static float dim(double t) { return ramp(t,1080,duration); }
	static Echo echo(double t, int j) {
		const double start=205+(2-j)*65;
		const float u=ramp(t,start,start+425);
		const float distance=1-u*u*u;
		return {(j-1)*45.f*distance,55.f*distance,
			18.f+15.f*std::sin(3.14159265f*std::min(1.f,(1-u)*3.5f)),
			.46f*ramp(t,start,start+130)*(1-ramp(t,start+300,start+425))};
	}

	// Only the first 180 ms need the original menu pixels.
	static void clear(uint32_t* out,const uint32_t* src,int count,double t) {
		const uint32_t k=uint32_t(std::lround(256*ramp(t,0,clearMs)));
		for(int i=0;i<count;++i) {
			const uint32_t p=src[i];
			auto channel=[&](int shift) {
				return (((((p>>shift)&255u)*(256-k)+255*k)+128)>>8)<<shift;
			};
			out[i]=0xff000000u|channel(16)|channel(8)|channel(0);
		}
	}
};
}
