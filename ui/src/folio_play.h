#pragma once
#include "library.h"
#include "expr.h"
#include <algorithm>
#include <ctime>

namespace banana {
namespace folio {

// A read-only view of the mounted DS shelf. Copies in Recent, Search and
// Favorites never contribute a second time. No card access while paging.
struct PlayLog
{
	enum Mode { Home, More, Time, Ranking, Count, Recent };
	Mode mode = Home;
	static constexpr int rows = 5;
	struct Entry { std::string title; long seconds; int plays; time_t last; int order; };
	std::vector<Entry> games;
	int cursor = 0;
	long long total = 0;

	bool listing() const { return mode >= Time; }
	int size() const { return (int)games.size(); }
	int page() const { return cursor / rows; }
	void reset() { mode = Home; games.clear(); cursor = 0; total = 0; }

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
		games.clear();
		total = 0;
		if (lib) for (int i = 0; i < lib->shelfCount(); ++i) {
			const auto& shelf = lib->shelf(i);
			if (shelf.def.id != "nds" || shelf.favorites || shelf.apps) continue;
			for (const auto& g : shelf.games) {
				games.push_back({g.title, std::max(0L,g.seconds), std::max(0,g.plays), g.last, size()});
				total += games.back().seconds;
			}
		}
		sort();
		cursor = std::clamp(cursor, 0, std::max(0, size()-1));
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
		if (games.empty()) return false;
		if (arg=="open") {
			mode = mode==Time ? Ranking : mode==Ranking ? Count : mode==Count ? Recent : Time;
			cursor = 0;
			sort();
			return true;
		}
		int old = cursor;
		if (arg == "up") cursor--;
		else if (arg == "down") cursor++;
		else if (arg == "left" || arg == "prev") { if (!page()) return false; cursor -= rows; }
		else if (arg == "right" || arg == "next") { if ((page()+1)*rows >= size()) return false; cursor += rows; }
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
		if (key=="recent") out = EV(mode==Recent);
		else if (key=="share") out = EV(total && size() ? double(games[cursor].seconds)/total : 0.);
		else if (key=="more") out = EV(mode!=Home);
		else if (key=="list") out = EV(listing());
		else if (key=="total") out = EV(duration(total));
		else if (key=="size") out = EV(size());
		else if (key=="index") out = EV(cursor%rows);
		else if (key=="page") out = EV(page()+1);
		else if (key=="pages") out = EV(std::max(1,(size()+rows-1)/rows));
		else if (key=="heading") out = EV(mode==Count ? "Play Count" : mode==Ranking ? "Most Played" : mode==Recent ? "Recently Played" : "Play Time");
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
			else if (key.substr(2)=="value") out=EV(mode==Count ? std::to_string(games[i].plays) : mode==Recent ? date(games[i].last) : duration(games[i].seconds));
			else return false;
		} else return false;
		return true;
	}
};
}
}
