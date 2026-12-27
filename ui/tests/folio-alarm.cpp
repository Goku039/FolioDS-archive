#include "folio_alarm.h"
#include <cassert>
#include <iostream>
using namespace banana::folio;

int main() {
	for (int h=0; h<24; ++h) for (int m=0; m<60; ++m) for (bool on : {false,true}) {
		Alarm a{h,m,on};
		auto b=Alarm::parse(a.encode());
		assert(b.hour==h && b.minute==m && b.enabled==on);
	}
	for (auto s: {"1@24:00","1@11:60","1@-1:00","1@11:29!","1@2:03","","X@11:00"})
		assert(!Alarm::parse(s).enabled);
	DailyReminder d;
	std::tm t{};
	t.tm_year=126; t.tm_yday=100; t.tm_hour=7; t.tm_min=59;
	Alarm a{8,0,true};
	assert(!d.due(a,t));
	t.tm_hour=8; t.tm_min=0;
	assert(!d.due({8,0,false},t));
	assert(d.due(a,t) && !d.due(a,t));
	t.tm_min=1;
	assert(!d.due(a,t));
	t.tm_min=0;
	assert(!d.due(a,t));
	t.tm_yday++;
	assert(d.due(a,t));
	std::cout<<"PASS all 2880 time/switch values, bad inputs, duplicate minute and next day\n";
}
