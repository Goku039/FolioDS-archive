#pragma once
#include "playtime.h"
#include <array>
#include <ctime>
#include <map>
#include <set>
#include <sstream>
#include <unistd.h>

namespace banana {
namespace folio {

// Separate files for player choices and observed play days. Keys are the
// library's relative DS paths (including the second-card prefix), never titles.
inline bool validKey(const std::string& id)
{
	return !id.empty() && id.find_first_of("\t\r\n") == std::string::npos && id.find('\0') == std::string::npos;
}

inline bool replaceFile(const std::string& path, const std::string& body)
{
	std::string temp = path + ".XXXXXX";
	int fd = mkstemp(&temp[0]);
	if (fd < 0) return false;
	size_t pos = 0;
	while (pos < body.size()) {
		ssize_t n = write(fd, body.data()+pos, body.size()-pos);
		if (n < 0 && errno == EINTR) continue;
		if (n <= 0) break;
		pos += n;
	}
	bool ok = pos == body.size() && fsync(fd) == 0;
	if (close(fd) == 0 && ok && rename(temp.c_str(), path.c_str()) == 0) return true;
	unlink(temp.c_str());
	return false;
}

struct Choices
{
	std::map<std::string,int> marks;
	std::array<std::string,4> pins{};
	int status(const std::string& id) const
	{
		auto it = marks.find(id);
		return it == marks.end() ? 0 : it->second;
	}
	bool read(const std::string& dir)
	{
		std::string body, line;
		if (dir.empty() || !readCardText(dir+"/folio-choices.tsv",body) || (!body.empty() && body.back()!='\n')) return false;
		std::istringstream in(body);
		while (std::getline(in,line)) {
			if (line.size()<4 || line[2]!='\t' || !validKey(line.substr(3))) return false;
			int n = line[1]-'0';
			if (line[0]=='M' && n>=1 && n<=3) marks[line.substr(3)] = n;
			else if (line[0]=='P' && n>=0 && n<4) pins[n] = line.substr(3);
			else return false;
		}
		return true;
	}
	bool save(const std::string& dir) const
	{
		std::string body;
		for (const auto& m : marks) body += "M"+std::to_string(m.second)+"\t"+m.first+"\n";
		for (int i=0;i<4;i++) if (!pins[i].empty()) body += "P"+std::to_string(i)+"\t"+pins[i]+"\n";
		return replaceFile(dir+"/folio-choices.tsv",body);
	}
};

inline int localDay(time_t t)
{
	std::tm tm{};
	if (t<=0 || !localtime_r(&t,&tm) || tm.tm_year<70 || tm.tm_year>8099) return 0;
	return (tm.tm_year+1900)*10000 + (tm.tm_mon+1)*100 + tm.tm_mday;
}

struct PlayDays
{
	std::map<int,std::set<std::string>> days;
	bool read(const std::string& dir)
	{
		std::string body, line;
		if (dir.empty() || !readCardText(dir+"/folio-days.tsv",body) || (!body.empty() && body.back()!='\n')) return false;
		std::istringstream in(body);
		while (std::getline(in,line)) {
			if (line.size()<10 || line.find_first_not_of("0123456789")!=8 || line[8]!='\t' || !validKey(line.substr(9))) return false;
			int day = std::stoi(line.substr(0,8));
			std::tm tm{};
			tm.tm_year=day/10000-1900; tm.tm_mon=day/100%100-1; tm.tm_mday=day%100;
			tm.tm_hour=12; tm.tm_isdst=-1;
			if (day<19700101 || localDay(std::mktime(&tm))!=day) return false;
			days[day].insert(line.substr(9));
		}
		return true;
	}
	// Record the end date only, once per day and game. Retain the previous
	// known play on upgrade, without guessing dates for earlier sessions.
	void record(const std::string& dir, const std::string& id, time_t last, time_t now)
	{
		if (!validKey(id) || !localDay(now) || !read(dir)) return;
		bool changed = days[localDay(now)].insert(id).second;
		if (localDay(last)) changed |= days[localDay(last)].insert(id).second;
		if (!changed) return;
		std::string body;
		for (const auto& d : days)
			for (const auto& key : d.second) body += std::to_string(d.first)+"\t"+key+"\n";
		if (!replaceFile(dir+"/folio-days.tsv",body)) fprintf(stderr,"Folio: could not save play days\n");
	}
};
}
}
