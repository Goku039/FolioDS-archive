// Read-only RK817 fixtures. No sysfs writes, no wall-clock sleeps.
#include "folio_battery.h"
#include <cassert>
#include <iostream>
#include <map>

using namespace banana::folio;

int main()
{
	std::map<std::string,std::string> fields{
		{"capacity","63"}, {"status","Discharging"}, {"voltage_avg","3910000"},
		{"current_avg","-720000"}, {"charge_now","2520000"}, {"charge_full","4000000"}
	};
	auto read=[&] { return readBattery([&](const char* name){return fields[name];}); };
	auto p=read();
	assert(p.percent==63 && p.discharging && !p.charging && p.voltage==3910000);
	assert(p.current==-720000 && p.capacity==4000000 && p.charge==2520000);
	assert(!p.mismatch());
	fields["present"]="0";
	assert(read().percent==-1);
	fields["present"]="1";
	fields["status"]="Full";
	assert(read().full && read().charging && !read().discharging);
	fields["status"]="Charging";
	assert(read().charging && !read().full);
	fields["current_avg"]="absent";
	fields["charge_full"]="0";
	fields["voltage_avg"]="4400";
	assert(read().percent==63 && read().current==Power::unknown && read().voltage==-1 && read().charge==-1);
	for(auto bad: {"", "-1", "101", "0.5", "6junk", "999999999999999"}) {
		fields["capacity"]=bad;
		assert(read().percent==-1);
	}

	// 720 mA consumes 200 microamp-hours per second, leaving 3h30.
	auto steady=[&] {
		Discharge d;
		for(int t=0;t<=120;t+=2) {
			auto q=p;
			q.charge+=(120-t/8*8)*200;
			assert(d.observe(q,t,0)==(t==120?210:-1));
		}
		return d;
	};
	for(int i=0;i<17;++i) {
		auto d=steady();
		auto q=p;
		double t=122,sleep=0;
		switch(i) {
			case 0: q.charging=true; break;
			case 1: q.plugged=true; break; // draining with a cable
			case 2: q.current=Power::unknown; break;
			case 3: q.current=720000; break;
			case 4: q.voltage=3400000; break;
			case 5: q.charge=-1; break;
			case 6: q.capacity=4100000; break;
			case 7: q.percent=72; assert(q.mismatch()); break;
			case 8: q.charge+=1000; break;
			case 9: q.charge-=50000; break;
			case 10: sleep=1; break;
			case 11: t=151; break;
			case 12: t=1; break;
			case 13: q.current=-1700000; break;
			case 14: q.discharging=false; break;
			case 15: q.percent=5; q.charge=200000; break;
			case 16: q.current=-4000; break;
		}
		assert(d.observe(q,t,sleep)==-1);
		assert(d.observe(p,160,0)==-1);
	}
	for(int rate: {0,100,300}) {
		Discharge d;
		for(int t=0;t<=240;t+=8) {
			auto q=p;
			q.charge-=rate*t;
			assert(d.observe(q,t,0)==-1); // stalled or inconsistent counter
		}
	}
	auto d=steady();
	assert(d.observe(p,122,0)==210);
	assert(d.observe(p,130,8)==-1);
	for(int t=8;t<=3600;t+=8) {
		auto q=p;
		q.charge-=200*t;
		q.percent=(q.charge+20000)/40000;
		int minutes=d.observe(q,130+t,8);
		if(t<120) assert(minutes==-1);
		else assert(minutes%5==0 && minutes<=210-t/60 && minutes>=210-t/60-10);
	}
	std::cout<<"PASS gauge parsing, counter agreement, load, cable, suspend and discharge window\n";
}
