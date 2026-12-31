#pragma once
#include "../rnds/RndsUI.h"
#include <algorithm>
#include <cmath>

namespace banana::folio
{
	// The DS font has asymmetric leading. Measure visible ink in device pixels
	// once per raster, including padding, so descenders and scaled fonts work.
	inline float inkCenterY(const rnds::Bitmap& b)
	{
		if (b.empty() || !b.alpha) return b.h * .5f;
		auto visible = [](uint8_t a) { return a >= 128; };
		auto first = std::find_if(b.px.begin(), b.px.end(), visible);
		if (first == b.px.end()) return b.h * .5f;
		auto last = std::find_if(b.px.rbegin(), b.px.rend(), visible);
		int top = (first - b.px.begin()) / b.w;
		int bottom = b.h - (last - b.px.rbegin()) / b.w;
		return (top + bottom) * .5f;
	}

	// Draw the disk and 5x7 letter about the same pixel centre. Text advance
	// includes a side bearing that otherwise offsets the very narrow DS font.
	inline void keycap(rnds::Backend& be, char key, float x, float y, float scale, float alpha=1, bool inverse=false)
	{
		static constexpr int glyphs[][7] = {
			{14,17,17,31,17,17,17}, {30,17,17,30,17,17,30},
			{17,17,10,4,10,17,17}, {17,17,10,4,4,4,4}
		};
		int index = key=='A'?0:key=='B'?1:key=='X'?2:key=='Y'?3:-1;
		if(index<0 || !std::isfinite(scale) || scale<=0 || scale>8) return;
		const int dot=std::max(1,int(std::round(2*scale)));
		const int r=std::max(1,int(std::round(15*scale)));
		const int cx=int(std::round(x)), cy=int(std::round(y));
		int offset=dot&1;
		for(int j=-r;j<r+offset;++j) {
			float dy=j+.5f*(1-offset);
			int half=std::max(0,int(std::round(std::sqrt(r*r-dy*dy)-offset*.5f)));
			be.fill(cx-half,cy+j,2*half+offset,1,rnds::Color::hex(inverse?0xffffff:0x25262b,alpha));
		}
		for(int j=0;j<7;++j) for(int i=0;i<5;++i)
			if(glyphs[index][j] & (16>>i))
				be.fill(cx-5*dot/2+i*dot,cy-7*dot/2+j*dot,dot,dot,rnds::Color::hex(inverse?0x25262b:0xffffff,alpha));
	}
}
