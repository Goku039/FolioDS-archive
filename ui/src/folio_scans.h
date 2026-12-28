#pragma once
#include <fstream>
#include <map>
#include <string>
#include <sys/stat.h>

namespace banana::scans
{
	// GameTDB's DS keys are four uppercase letters/digits. Never form a URL
	// or cache path directly from an unchecked header or a card-supplied path.
	inline bool valid(const std::string& id)
	{
		return id.size() == 4 && id.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") == std::string::npos;
	}

	// Secondary cards may be read-only. Keep one front per product code on
	// TF1, plus a mapping by library key (including @sd2/), size and mtime.
	// Looking up a cached scan doesn't reopen the ROM or decompress a ZIP.
	inline std::string key(const std::string& file, const std::string& rel)
	{
		struct stat st{};
		if (rel.find_first_of("\t\r\n") != std::string::npos || stat(file.c_str(), &st) || !S_ISREG(st.st_mode)) return {};
		return std::to_string(st.st_size) + ":" + std::to_string(st.st_mtime) + ":" + rel;
	}
	struct Styles
	{
		std::map<std::string,int> modes;
		explicit Styles(const std::string& data)
		{
			std::ifstream in(data + "/nds-card-styles.tsv");
			for (std::string line; std::getline(in,line);)
				if (line.size()>2 && line[1]=='\t' && (line[0]=='1'||line[0]=='2'))
					modes[line.substr(2)] = line[0]-'0';
		}
		int get(const std::string& name) const {
			auto it=modes.find(name);
			return it==modes.end()?0:it->second;
		}
	};
	struct Index
	{
		std::string dir;
		std::map<std::string, std::string> codes;
		explicit Index(const std::string& data) : dir(data + "/cache/nds-cards/")
		{
			std::ifstream in(dir + "index.tsv");
			for (std::string line; std::getline(in, line);)
				if (line.size() > 5 && line[4] == '\t' && valid(line.substr(0, 4))) codes[line.substr(5)] = line.substr(0, 4);
		}
		std::string find(const std::string& file, const std::string& rel) const
		{
			if (codes.empty()) return {};
			auto it = codes.find(key(file, rel));
			if (it == codes.end()) return {};
			std::string path = dir + it->second + ".png";
			struct stat st{};
			return !stat(path.c_str(), &st) && S_ISREG(st.st_mode) && st.st_size > 0 ? path : std::string();
		}
	};
}
