#pragma once
#include "folio_shelf.h"
#include <algorithm>
#include <vector>
#include <strings.h>

namespace banana::folio {
struct Collections {
	struct Group { std::string name; std::set<std::string> members; };
	std::vector<Group> groups;
	bool exists(const std::string& name) const {
		for (const auto& g:groups) if (!strcasecmp(g.name.c_str(),name.c_str())) return true;
		return false;
	}
	bool read(const std::string& dir) {
		groups.clear();
		std::string data,line;
		if (dir.empty() || !readCardText(dir+"/folio-collections.tsv",data) ||
		    (!data.empty() && data.back()!='\n')) return false;
		std::istringstream in(data);
		while (std::getline(in,line)) {
			if (line.size()<3 || line[1]!='\t' || !validKey(line.substr(2))) return false;
			auto key=line.substr(2);
			if (line[0]=='C' && key.size()<=24 && !exists(key)) groups.push_back({key,{}});
			else if (line[0]=='G' && !groups.empty()) groups.back().members.insert(key);
			else return false;
		}
		return true;
	}
	bool save(const std::string& dir) const {
		std::string data;
		for (const auto& g:groups) {
			if (!validKey(g.name) || g.name.size()>24) return false;
			data+="C\t"+g.name+"\n";
			for (const auto& id:g.members) {
				if (!validKey(id)) return false;
				data+="G\t"+id+"\n";
			}
		}
		return !dir.empty() && replaceFile(dir+"/folio-collections.tsv",data);
	}
};
}
