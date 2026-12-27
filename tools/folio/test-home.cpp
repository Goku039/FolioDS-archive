// c++ -std=c++17 -O2 tools/folio/test-home.cpp -o /tmp/folio-test-home && /tmp/folio-test-home
#include "../../ui/src/folio_tick.h"
#include "../../ui/src/folio_shutdown.h"
#include <cassert>
#include <vector>

int main() {
	using namespace banana::folio;
	HomeTick t;
	int reads=0;
	bool lid=false;
	auto away=[&] { ++reads; return lid; };
	assert(!t.advance(100,true,away));
	for(int i=0;i<60;i++) assert(!t.advance(100,true,away));
	assert(reads==1 && t.advance(101,true,away));
	assert(!t.advance(101,true,away));
	assert(!t.advance(105,true,away));
	assert(!t.advance(90,true,away));
	assert(!t.advance(91,false,away));
	assert(!t.advance(92,true,away));
	assert(t.advance(93,true,away));
	lid=true;
	assert(!t.advance(94,true,away));
	assert(!t.advance(95,true,away));
	lid=false;
	assert(!t.advance(96,true,away));
	assert(t.advance(97,true,away));

	for(int w : {256,640,1024}) {
		int h=w*3/4;
		std::vector<uint32_t> src(w*h,0xffc0dfafu), a(w*h), b(w*h);
		for(int ms : {0,120,480,660,740,820,1200}) {
			Shutdown::frame(a.data(),src.data(),w,h,false,ms);
			Shutdown::frame(b.data(),src.data(),w,h,true,ms);
			if (!ms) assert(a==src && b==src);
			for(int y=0;y<h;++y)
				for(int x=0;x<w;++x) assert(a[y*w+x]==b[(h-y-1)*w+x]);
			bool black=std::all_of(a.begin(),a.end(),[](uint32_t v){return v==0xff000000u;});
			assert(black==(ms>=Shutdown::duration));
		}
	}
}
