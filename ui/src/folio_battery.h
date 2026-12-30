#pragma once
#include <algorithm>
#include <charconv>
#include <cmath>
#include <deque>
#include <string>

namespace banana::folio
{
	// Linux power_supply units. The RK817 exposes averages, signed current
	// (negative out of the pack) and a coulomb counter in microamp-hours.
	struct Power {
		int percent = -1;
		bool charging = false; // existing notification policy includes external power
		bool plugged = false, full = false, discharging = false;
		static constexpr int unknown = -10000000;
		int current = unknown, voltage = -1, charge = -1, capacity = -1;
		int minutes = -1;
		bool mismatch() const {
			return percent >= 0 && capacity > 0 && charge >= 0 &&
				std::abs(100.0*charge/capacity-percent) > 5;
		}
	};

	inline int reading(const std::string& s,int low,int high,int missing=-1)
	{
		int value;
		auto end=s.data()+s.size();
		auto result=std::from_chars(s.data(),end,value);
		return result.ec==std::errc{} && result.ptr==end && value>=low && value<=high ? value : missing;
	}

	template<class Read>
	inline Power readBattery(Read get)
	{
		Power p;
		if(get("present")=="0") return p;
		p.percent=reading(get("capacity"),0,100);
		auto state=get("status");
		p.full=state=="Full";
		p.charging=state=="Charging" || p.full;
		p.discharging=state=="Discharging";
		p.current=reading(get("current_avg"),-5000000,5000000,Power::unknown);
		p.voltage=reading(get("voltage_avg"),2500000,4600000);
		p.capacity=reading(get("charge_full"),500000,8000000);
		p.charge=reading(get("charge_now"),0,p.capacity);
		return p;
	}

	// Read-only runtime estimate. Never feeds the gauge, LED or shutdown logic.
	// Compare actual counter loss over 2–3 minutes with the time-weighted
	// current. A counter rebase is not consumed charge.
	class Discharge {
		struct Point { double time; int charge, draw; };
		std::deque<Point> samples;
		int capacity=-1;
		double sleep=0;
		int minutes=-1;
	public:
		int observe(const Power& p,double now,double suspended)
		{
			if(p.charging || p.plugged || !p.discharging || p.percent<=5 ||
			   p.current==Power::unknown || p.current>-50000 || p.voltage<=3400000 ||
			   p.capacity<=0 || p.charge<=0 || p.mismatch()) {
				samples.clear();
				return minutes=-1;
			}
			if(!samples.empty()) {
				auto last=samples.back();
				const double dt=now-last.time;
				if(capacity!=p.capacity || std::abs(suspended-sleep)>0.5 || dt<0 || dt>30 ||
				   std::abs(-p.current-last.draw)>last.draw*.35 ||
				   p.charge>last.charge || last.charge-p.charge>5000000*(dt+8)/3600) {
					samples.clear();
					minutes=-1;
				} else if(dt<8) return minutes;
			}
			capacity=p.capacity;
			sleep=suspended;
			samples.push_back({now,p.charge,-p.current});
			while(now-samples.front().time>180) samples.pop_front();
			const double elapsed=now-samples.front().time;
			if(elapsed<120) return minutes=-1;
			double sum=0;
			for(size_t i=1;i<samples.size();++i)
				sum+=0.5*(samples[i].draw+samples[i-1].draw)*(samples[i].time-samples[i-1].time);
			double mean=sum/elapsed;
			double drain=(samples.front().charge-p.charge)*3600.0/elapsed;
			if(std::abs(mean-drain)>mean*.20 || std::abs(-p.current-mean)>mean*.35)
				return minutes=-1;
			double remaining=std::min(double(p.charge),p.percent*0.01*capacity);
			return minutes=int(remaining*60/std::max(mean,drain)/5)*5;
		}
	};
}
