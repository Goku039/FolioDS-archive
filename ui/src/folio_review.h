#pragma once
#include "folio_shelf.h"
#include <algorithm>
#include <vector>

namespace banana::folio {
// Each session belongs to the local day on which it ended, like Play Calendar.
// Existing lifetime totals have no time distribution and must not be imported.
struct Journal {
	struct Event { long long seconds=0; bool cleared=false; };
	std::map<std::pair<int,std::string>,Event> events;
	static bool valid(int d) {
		if (d<19700101 || d>99991231) return false;
		std::tm t{};
		t.tm_year=d/10000-1900; t.tm_mon=d/100%100-1; t.tm_mday=d%100;
		t.tm_hour=12; t.tm_isdst=-1;
		return localDay(std::mktime(&t))==d;
	}
	bool read(const std::string& dir) {
		events.clear();
		std::string body,line;
		if (dir.empty() || !readCardText(dir+"/folio-review.tsv",body) ||
			(!body.empty() && body.back()!='\n')) return false;
		std::istringstream in(body);
		while (std::getline(in,line)) {
			std::istringstream row(line);
			int day;
			Event event;
			std::string id;
			if (!(row>>day>>event.seconds>>event.cleared) || row.get()!='\t' ||
				!std::getline(row,id) || !validKey(id) || !valid(day) ||
				event.seconds<0 || event.seconds>2147483647 ||
				!events.emplace(std::make_pair(day,id),event).second) return false;
		}
		return true;
	}
	bool record(const std::string& dir,const std::string& id,int day,long seconds,bool clear) {
		if (!validKey(id) || !valid(day) || seconds<0 || !read(dir)) return false;
		auto& e=events[{day,id}];
		if (seconds>2147483647-e.seconds) return false;
		e.seconds+=seconds;
		e.cleared|=clear;
		std::string body;
		for (const auto& [key,v]:events)
			body+=std::to_string(key.first)+"\t"+std::to_string(v.seconds)+"\t"+
				std::to_string(v.cleared)+"\t"+key.second+"\n";
		return replaceFile(dir+"/folio-review.tsv",body);
	}
};

struct Review {
	int year=0, month=0, page=0, today=0;
	bool error=false;
	Journal journal;
	using Scores=std::map<int,long long>;
	Scores scores, days;
	std::array<Scores,12> monthly;
	std::vector<int> ranking;
	long long total=0, previous=0;
	int cleared=0, busiest=0;
	static std::string label(int m) {
		static const char* names[]={"","Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"};
		return names[m];
	}
	std::string period() const { return (month ? label(month)+" " : "")+std::to_string(year); }
	void start(const std::string& dir,int date) {
		today=date; year=date/10000; month=page=0;
		error=!Journal::valid(date) || !journal.read(dir);
	}
	static int leader(const Scores& s) {
		int best=-1;
		for (auto [i,v]:s) if (best<0 || v>s.at(best)) best=i;
		return best;
	}
	template<class Entries> void update(const Entries& all) {
		scores.clear(); days.clear(); ranking.clear(); monthly={};
		previous=total=cleared=busiest=0;
		if (error) return;
		std::map<std::string,int> visible;
		for (const auto& g:all) visible[g.id]=g.order;
		std::set<int> wins;
		int selected=month ? year*12+month : year;
		for (const auto& [key,v]:journal.events) {
			auto it=visible.find(key.second);
			if (it==visible.end() || key.first>today) continue;
			int i=it->second, y=key.first/10000, m=key.first/100%100;
			int when=month ? y*12+m : y;
			if (when==selected-1) previous+=v.seconds;
			if (when!=selected) continue;
			if (v.cleared) wins.insert(i);
			if (!v.seconds) continue;
			scores[i]+=v.seconds;
			days[key.first]+=v.seconds;
			monthly[m-1][i]+=v.seconds;
			total+=v.seconds;
		}
		cleared=wins.size();
		busiest=leader(days);
		for (auto [i,v]:scores) ranking.push_back(i);
		std::stable_sort(ranking.begin(),ranking.end(),[&](int a,int b){ return scores.at(a)>scores.at(b); });
	}
	bool move(const std::string& arg) {
		const int pages=month?2:4;
		if (arg=="open" || arg=="right" || arg=="down") page=(page+1)%pages;
		else if (arg=="left" || arg=="up") page=(page+pages-1)%pages;
		else if (arg=="x") { month=month?0:year==today/10000?today/100%100:12; page=0; }
		else if (arg=="prev" || arg=="next") {
			int delta=arg=="prev"?-1:1;
			if (month) {
				int to=year*12+month-1+delta;
				if (to<1970*12 || to>today/10000*12+today/100%100-1) return false;
				year=to/12; month=to%12+1;
			} else {
				if (year+delta<1970 || year+delta>today/10000) return false;
				year+=delta;
			}
		} else return false;
		return true;
	}
};
}
