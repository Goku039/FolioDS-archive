#pragma once
#include "library.h"
#include "expr.h"
#include "folio_shelf.h"
#include <algorithm>
#include <ctime>

namespace banana {
namespace folio {

// A filtered view of the mounted DS shelf. Copies in Recent, Search and
// Favorites never contribute a second time. No card access while paging.
struct PlayLog
{
	enum Mode { Home, More, Time, Ranking, Count, Recent, Tracker, Calendar, Pins, Picker };
	Mode mode = Home;
	static constexpr int rows = 5;
	struct Entry { std::string title; long seconds; int plays; time_t last; int order; std::string id; };
	std::vector<Entry> games, all;
	std::string dir;
	Choices choices;
	bool writable = false, failed = false, historyError = false;
	int filter = 0, slot = 0, dayIndex = 0;
	std::map<int,std::vector<int>> records;
	std::vector<int> dates;
	int first = 0, lastDay = 0;
	static const char* mark(int v)
	{
		static const char* names[] = {"Unmarked","Next Up","Playing","Cleared"};
		return names[v];
	}
	int status() const { return size() ? choices.status(games[cursor].id) : 0; }
	int day() const { return dates.empty() ? 0 : dates[dayIndex]; }
	std::string dateLabel() const
	{
		int d = day();
		if (!d) return "No recorded days";
		char text[24];
		snprintf(text,sizeof(text),"%02d/%02d/%04d",d/100%100,d%100,d/10000);
		return text;
	}
	int cursor = 0;
	long long total = 0;

	bool listing() const { return mode >= Time; }
	int size() const { return (int)games.size(); }
	int page() const { return cursor / rows; }
	void reset()
	{
		mode = Home; games.clear(); all.clear(); cursor = 0; total = 0;
		choices = {}; dates.clear(); records.clear();
	}

	void sort()
	{
		if (mode == Time)
			std::sort(games.begin(), games.end(), [](const Entry& a, const Entry& b) { return a.order < b.order; });
		else if (listing())
			std::stable_sort(games.begin(), games.end(), [this](const Entry& a, const Entry& b) {
				if (mode == Recent && a.last != b.last) return a.last > b.last;
				if (mode == Count && a.plays != b.plays) return a.plays > b.plays;
				if (a.seconds != b.seconds) return a.seconds > b.seconds;
				return a.order < b.order;
			});
	}
	void load(const Library* lib)
	{
		all.clear();
		total = 0;
		if (lib) for (int i = 0; i < lib->shelfCount(); ++i) {
			const auto& shelf = lib->shelf(i);
			if (shelf.def.id != "nds" || shelf.favorites || shelf.apps) continue;
			for (const auto& g : shelf.games) {
				all.push_back({g.title, std::max(0L,g.seconds), std::max(0,g.plays), g.last, (int)all.size(),g.rel});
				total += all.back().seconds;
			}
		}
		choices = {};
		writable = choices.read(dir);
		if (!writable) choices = {};
		if (mode==Calendar) calendar();
		refresh();
	}
	void calendar()
	{
		records.clear(); dates.clear(); dayIndex=0;
		PlayDays history;
		historyError = !history.read(dir);
		if (historyError) history.days.clear();
		std::map<std::string,int> visible;
		for (const auto& g : all) {
			visible[g.id]=g.order;
			if (g.plays && localDay(g.last)) history.days[localDay(g.last)].insert(g.id);
		}
		for (const auto& d : history.days) {
			for (const auto& id : d.second) {
				auto g = visible.find(id);
				if (g!=visible.end()) records[d.first].push_back(g->second);
			}
			if (records.count(d.first)) dates.push_back(d.first);
		}
		std::reverse(dates.begin(),dates.end());
	}
	void refresh()
	{
		games.clear();
		if (mode==Tracker) {
			for (const auto& g : all) if (!filter || choices.status(g.id)==filter) games.push_back(g);
		} else if (mode==Pins) {
			for (const auto& id : choices.pins) {
				auto it = std::find_if(all.begin(),all.end(),[&](const Entry& g) { return g.id==id; });
				if (it!=all.end()) games.push_back(*it);
				else games.push_back({id.empty()?"Add a game":"Unavailable",0,0,0,-1,""});
			}
		} else if (mode==Calendar) {
			first=lastDay=0;
			if (day()) {
				for (int i : records.at(day())) games.push_back(all[i]);
				std::tm tm{};
				tm.tm_year=day()/10000-1900; tm.tm_mon=day()/100%100-1;
				tm.tm_hour=12; tm.tm_mday=1; tm.tm_isdst=-1;
				std::mktime(&tm);
				first=tm.tm_wday;
				tm.tm_mon++; tm.tm_mday=0; tm.tm_isdst=-1;
				std::mktime(&tm);
				lastDay=tm.tm_mday;
			}
		} else {
			games = all;
			if (mode<=Recent) sort();
		}
		cursor = std::clamp(cursor, 0, std::max(0, size()-1));
	}
	void enter(int tile)
	{
		mode=tile==0 ? Time : tile==1 ? Tracker : tile==2 ? Calendar : Pins;
		failed=false;
		cursor=filter=slot=0;
		if (mode==Calendar) calendar();
		refresh();
	}
	void back()
	{
		if (mode==Picker) { mode=Pins; cursor=slot; }
		else { mode=More; cursor=0; }
		failed=false;
		refresh();
	}
	bool commit(Choices next)
	{
		// A card change or a failed read must never erase another profile.
		Choices current;
		failed = !writable || !current.read(dir) || current.marks!=choices.marks ||
			current.pins!=choices.pins || !next.save(dir);
		if (!failed) choices=std::move(next);
		refresh();
		return true;
	}
	std::string jump(const std::string& arg) const
	{
		if (size() && ((arg=="open" && (mode==Calendar || mode==Pins)) || (mode==Tracker && arg=="y")))
			return games[cursor].id;
		return {};
	}
	static std::string duration(long long seconds)
	{
		if (seconds < 60) return std::to_string(seconds)+"s";
		std::string mins = std::to_string(seconds/60%60)+"m";
		return seconds < 3600 ? mins : std::to_string(seconds/3600)+"h "+mins;
	}
	static std::string date(time_t t)
	{
		std::tm tm{};
		char text[20];
		return t > 0 && localtime_r(&t, &tm) && std::strftime(text,sizeof(text),"%m/%d/%Y",&tm)
			? text : "-";
	}
	bool move(const std::string& arg)
	{
		failed=false;
		if (mode==Tracker && arg=="x") {
			filter=(filter+1)%4; cursor=0; refresh(); return true;
		}
		if (games.empty()) return false;
		if (mode==Calendar && (arg=="left" || arg=="right" || arg=="prev" || arg=="next")) {
			int to=dayIndex+((arg=="prev" || arg=="left") ? 1 : -1);
			if (to<0 || to>=(int)dates.size()) return false;
			dayIndex=to; cursor=0; refresh(); return true;
		}
		if (mode==Pins) {
			if (arg=="x" || (arg=="open" && choices.pins[cursor].empty())) {
				slot=cursor; cursor=0; mode=Picker; refresh(); return true;
			}
			if (arg=="y" && !choices.pins[cursor].empty()) {
				auto next=choices; next.pins[cursor].clear(); return commit(next);
			}
		}
		if (arg=="open") {
			if (mode==Picker || mode==Tracker) {
				auto id=games[cursor].id;
				if (!validKey(id)) { failed=true; return true; }
				auto next=choices;
				if (mode==Picker) {
					next.pins[slot]=id;
					mode=Pins; cursor=slot;
				} else {
					int changed=(status()+1)%4;
					if (changed) next.marks[id]=changed;
					else next.marks.erase(id);
				}
				return commit(next);
			}
			if (mode>Recent) return false;
			mode = mode==Time ? Ranking : mode==Ranking ? Count : mode==Count ? Recent : Time;
			cursor = 0;
			sort();
			return true;
		}
		int old = cursor;
		if (arg == "up") cursor--;
		else if (arg == "down") cursor++;
		else if (arg == "left" || arg == "prev" || arg == "pageUp") { if (!page()) return false; cursor -= rows; }
		else if (arg == "right" || arg == "next" || arg == "pageDown") { if ((page()+1)*rows >= size()) return false; cursor += rows; }
		else if (arg.size()==1 && arg[0]>='0' && arg[0]<'0'+rows) {
			int to = page()*rows + arg[0]-'0';
			if (to >= size()) return false;
			cursor = to;
		} else return false;
		cursor = std::clamp(cursor, 0, size()-1);
		return old != cursor;
	}
	bool read(const std::string& key, EV& out) const
	{
		if (key=="tracker") out=EV(mode==Tracker);
		else if (key=="calendar") out=EV(mode==Calendar);
		else if (key=="pins") out=EV(mode==Pins);
		else if (key=="picker") out=EV(mode==Picker);
		else if (key=="stats") out=EV(mode>=Time && mode<=Recent);
		else if (key=="error") out=EV(mode==Calendar ? historyError : (failed || !writable));
		else if (key=="cleared") out=EV(mode==Tracker && status()==3);
		else if (key=="mark") out=EV(mark(status()));
		else if (key=="filter") out=EV(filter ? mark(filter) : "All games");
		else if (key=="slot") out=EV((mode==Pins ? cursor : slot)+1);
		else if (key=="pinned") out=EV(mode==Pins && !choices.pins[cursor].empty());
		else if (key=="day") out=EV(dateLabel());
		else if (key=="dayCount") out=EV((int)dates.size());
		else if (key.size()==4 && key[0]=='d' && key[1]>='0' && key[1]<='4' && key[2]>='0' && key[2]<='9') {
			int d=(key[1]-'0')*10+key[2]-'0'-first+1;
			bool valid=d>=1 && d<=lastDay;
			if (key[3]=='n') out=EV(valid ? std::to_string(d) : "");
			else if (key[3]=='s') out=EV(valid && d==day()%100);
			else if (key[3]=='p') out=EV(valid && records.count(day()/100*100+d)>0);
			else return false;
		}
		else if (key=="recent") out = EV(mode==Recent);
		else if (key=="share") out = EV(total && size() ? double(games[cursor].seconds)/total : 0.);
		else if (key=="more") out = EV(mode!=Home);
		else if (key=="list") out = EV(listing());
		else if (key=="total") out = EV(duration(total));
		else if (key=="size") out = EV(size());
		else if (key=="index") out = EV(cursor%rows);
		else if (key=="page") out = EV(page()+1);
		else if (key=="pages") out = EV(std::max(1,(size()+rows-1)/rows));
		else if (key=="heading") out = EV(mode==Tracker ? "Game Tracker" : mode==Calendar ? "Play Calendar" :
			mode==Pins ? "Quick Access" : mode==Picker ? "Choose a game" : mode==Count ? "Play Count" : mode==Ranking ? "Most Played" : mode==Recent ? "Recently Played" : "Play Time");
		else if (key=="title" || key=="time" || key=="plays" || key=="last") {
			if (games.empty()) { out=EV(""); return true; }
			const auto& g = games[cursor];
			if (key=="title") out=EV(g.title);
			else if (key=="time") out=EV(duration(g.seconds));
			else if (key=="plays") out=EV(std::to_string(g.plays));
			else out=EV(date(g.last));
		} else if (key.size()>2 && key[0]>='0' && key[0]<'0'+rows && key[1]=='.') {
			int i = page()*rows + key[0]-'0';
			if (key.substr(2)=="show") out=EV(i<size());
			else if (i>=size()) out=EV("");
			else if (key.substr(2)=="name") out=EV(games[i].title);
			else if (key.substr(2)=="rank") out=EV(std::to_string(i+1));
			else if (key.substr(2)=="value") out=EV(mode==Tracker ? std::string(mark(choices.status(games[i].id))) :
				mode==Pins ? (games[i].id.empty() ? "" : "Pinned") : mode==Calendar ? "" :
				mode==Count ? std::to_string(games[i].plays) : mode==Recent ? date(games[i].last) : duration(games[i].seconds));
			else return false;
		} else return false;
		return true;
	}
};
}
}
