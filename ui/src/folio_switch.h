#pragma once
#include "folio_shelf.h"
#include <algorithm>
#include <sys/stat.h>
#include <vector>

namespace banana::folio {
// The actual states remain under emulator ownership. Keep only an ordered
// reference to each successful save, never a second copy that can go stale.
struct Resume {
	std::string id, core, stamp, file;
	static std::string stem(const std::string& path) {
		auto base = path.substr(path.rfind('/')+1);
		return base.substr(0,base.rfind('.'));
	}
	static std::string fingerprint(const std::string& path) {
		struct stat st{};
		if (lstat(path.c_str(), &st) || !S_ISREG(st.st_mode) || !st.st_size) return {};
		return std::to_string(st.st_size)+"-"+std::to_string(st.st_mtim.tv_sec)+"-"+std::to_string(st.st_mtim.tv_nsec);
	}
	bool resolve(const std::string& dir, const std::string& rom, bool fresh=false) {
		const auto name = stem(rom);
		if (dir.empty() || name.empty() || !validKey(id) || !validKey(name) ||
			(core!="superdrastic" && core!="bananads")) return false;
		file = dir+"/../"+(core=="bananads" ? "states/nds/"+name+".resume.mst" :
			"drastic/savestates/"+name+".resume.dss");
		const auto game = fingerprint(rom), state = fingerprint(file);
		if (game.empty() || state.empty()) return false;
		if (fresh) stamp=game+"_"+state;
		return stamp==game+"_"+state;
	}
	std::string image(bool lower) const {
		return std::string("folio-shot:")+(lower?"1":"0")+stamp+":"+file;
	}
	static bool read(const std::string& dir,std::vector<Resume>& out) {
		std::string body, line;
		if (dir.empty() || !readCardText(dir+"/folio-switch.tsv",body) ||
			(!body.empty() && body.back()!='\n')) return false;
		std::istringstream in(body);
		while (std::getline(in,line)) {
			Resume r;
			std::istringstream row(line);
			if (!std::getline(row,r.core,'\t') || !std::getline(row,r.stamp,'\t') ||
				!std::getline(row,r.id) || !validKey(r.id) || out.size()>=12) return false;
			out.push_back(r);
		}
		return true;
	}
	static bool dismiss(const std::string& dir,const Resume& selected) {
		std::vector<Resume> list;
		if (!read(dir,list)) return false;
		std::string body;
		bool found=false;
		for (const auto& r : list) {
			if (r.id==selected.id && r.core==selected.core && r.stamp==selected.stamp) {
				found=true; continue;
			}
			body+=r.core+"\t"+r.stamp+"\t"+r.id+"\n";
		}
		return found && replaceFile(dir+"/folio-switch.tsv",body);
	}
	static bool record(const std::string& dir,const std::string& id,const std::string& rom,const std::string& core) {
		Resume current{id,core,{},{}};
		std::vector<Resume> list;
		if (!current.resolve(dir,rom,true) || !read(dir,list)) return false;
		std::string body;
		list.insert(list.begin(), current);
		int count=0;
		for (auto& r : list) {
			if (count && (r.id==id || stem(r.id)==stem(id))) continue;
			body+=r.core+"\t"+r.stamp+"\t"+r.id+"\n";
			if (++count==12) break;
		}
		return replaceFile(dir+"/folio-switch.tsv",body);
	}
};
}
