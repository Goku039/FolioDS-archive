#include "folio_alarm.h"
#include "folio_birthday.h"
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
	// Feed real calendar boundaries without changing the machine clock.
	// Midnight UTC on 1 Jan 2026 through the last minute of 2029.
	DailyReminder midnight;
	auto leap = Birthday::from({{"folio_month","2"},{"folio_day","29"}});
	unsigned fired=0, birthdays=0;
	for (std::time_t tick=1767225600; tick<1893456000; tick+=60) {
		std::tm local{};
		assert(gmtime_r(&tick, &local));
		const bool firstMinute = tick%86400==0;
		const Alarm daily{0,0,true};
		assert(midnight.due(daily,local)==firstMinute);
		assert(!midnight.due(daily,local));
		if (firstMinute) {
			++fired;
			if (leap.today(local)) ++birthdays;
		}
	}
	assert(fired==1461 && birthdays==1);
	std::cout<<"PASS four simulated calendar years, daily midnight, leap day and repeat suppression\n";
	std::cout<<"PASS all 2880 time/switch values, bad inputs, duplicate minute and next day\n";
}
