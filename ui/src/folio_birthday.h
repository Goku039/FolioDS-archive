#pragma once
#include "../rnds/RndsUI.h"
#include <ctime>
#include <cmath>
#include <map>
#include <string>

namespace banana::folio
{
	// Read once with the existing settings snapshot. Never invent a Jan 1
	// birthday for a missing profile or advance Feb 29 in a non-leap year.
	struct Birthday
	{
		int month = 0, day = 0;
		static Birthday from(const std::map<std::string,std::string>& values)
		{
			auto number = [&](const char* key) {
				auto it = values.find(key);
				if (it == values.end() || it->second.size() > 2) return 0;
				int n = 0;
				for (char c : it->second) {
					if (c < '0' || c > '9') return 0;
					n = n*10 + c-'0';
				}
				return n;
			};
			return {number("folio_month"), number("folio_day")};
		}
		bool today(const std::tm& local) const
		{
			return day > 0 && local.tm_mon+1 == month && local.tm_mday == day;
		}
	};

	// A shared 15 x 15 sprite. Round the grid edges to avoid hairlines on
	// both panel sizes. Draw runs instead of allocating a texture per frame.
	inline void birthdayCake(rnds::Backend& be, float cx, float cy, float pixel, float opacity=1)
	{
		static constexpr const char* rows[] = {
			".......o.......",
			"......oyo......",
			"......ooo......",
			"......k.k......",
			"......kck......",
			"...rr.kck.rr...",
			".kkkkkkkkkkkkk.",
			"kwwwwwwwwwwwwwk",
			"kwppwwwpwwwppwk",
			"kppppwpppwppppk",
			"ksssssssssssssk",
			"kwwwwwwwwwwwwwk",
			"ksssssssssssssk",
			".kkkkkkkkkkkkk.",
			"bbbbbbbbbbbbbbb"
		};
		auto edge = [&](float center,int i) { return std::round(center+(i-7.5f)*pixel); };
		for (int y=0;y<15;++y) for (int x=0;x<15;) {
			int start=x;
			char id=rows[y][x++];
			while (x<15 && rows[y][x]==id) ++x;
			if (id=='.') continue;
			unsigned rgb=id=='o'?0xf58b13:id=='y'?0xffed72:id=='r'?0xdc253f:
				id=='c'?0x49bddd:id=='w'?0xffffff:id=='p'?0xff91ac:
				id=='s'?0xf6c77f:id=='b'?0x527995:0x523638;
			float l=edge(cx,start), t=edge(cy,y);
			be.fill(l,t,edge(cx,x)-l,edge(cy,y+1)-t,rnds::Color::hex(rgb,opacity));
		}
	}
}
