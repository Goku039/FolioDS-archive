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

	assert(Shutdown::duration<1900);
	assert(Shutdown::ink(180)==0 && Shutdown::screens(180)==0);
	assert(Shutdown::ink(820)==1 && Shutdown::screens(820)==1);
	assert(Shutdown::ink(1110)==0 && Shutdown::screens(1110)>0);
	assert(Shutdown::screens(1220)==0 && Shutdown::dim(1440)==1);
	for(int j=0;j<3;++j) {
		float prev=55.f, peak=0;
		for(int ms=0;ms<=Shutdown::duration;++ms) {
			auto e=Shutdown::echo(ms,j);
			assert(e.offsetY<=prev && e.offsetY>=0 && std::abs(e.offsetX)<=45);
			assert(e.width>=17.999f && e.width<=33.001f);
			assert(e.alpha>=0 && e.alpha<=.46f);
			if(ms>=760) assert(e.alpha==0 && e.offsetY==0);
			peak=std::max(peak,e.alpha);
			prev=e.offsetY;
			assert(Shutdown::dim(ms)>=Shutdown::dim(ms-1));
		}
		assert(peak>.45f);
	}
	for(int w : {256,640,1024}) {
		int n=w*(w*3/4);
		std::vector<uint32_t> src(n,0xffc0dfafu), out(n+2,123);
		for(int ms : {0,90,180}) {
			Shutdown::clear(out.data()+1,src.data(),n,ms);
			assert(out.front()==123 && out.back()==123);
			uint32_t expected=ms==0?0xffc0dfafu:ms==90?0xffe0efd7u:0xffffffffu;
			assert(std::all_of(out.begin()+1,out.end()-1,[&](uint32_t v){return v==expected;}));
		}
	}
}
