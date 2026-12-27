#pragma once
#include <cstdio>
#include <ctime>
#include <string>

namespace banana::folio {
// Local time, shared by the editor and launcher. Store the switch and time
// together so an interrupted save cannot enable a different alarm.
struct Alarm {
	int hour=7, minute=0;
	bool enabled=false;

	static Alarm parse(const std::string& value) {
		if(value.size()!=7 || (value[0]!='0' && value[0]!='1') || value[1]!='@' || value[4]!=':') return {};
		for(int i:{2,3,5,6}) if(value[i]<'0' || value[i]>'9') return {};
		int h=10*(value[2]-'0')+value[3]-'0', m=10*(value[5]-'0')+value[6]-'0';
		if(h>23 || m>59) return {};
		return {h,m,value[0]=='1'};
	}
	std::string encode() const {
		char value[32];
		std::snprintf(value,sizeof(value),"%d@%02d:%02d",int(enabled),hour,minute);
		return value;
	}
};

struct DailyReminder {
	int lastDay=-1, lastTime=-1;
	bool due(const Alarm& a,const std::tm& local) {
		if(!a.enabled || local.tm_hour!=a.hour || local.tm_min!=a.minute) return false;
		const int day=local.tm_year*366+local.tm_yday, minute=a.hour*60+a.minute;
		if(day==lastDay && lastTime==minute) return false;
		lastDay=day;
		lastTime=minute;
		return true;
	}
};
}
