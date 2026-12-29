#pragma once
#include "guide_progress.h"
#include <algorithm>
#include <sstream>
#include <string>
#include <vector>

namespace banana::nds::walk {
// Local text only. A private book cannot request memory or supply a progress key.
struct PersonalBook {
    static constexpr size_t limit=8*1024*1024;
    std::vector<std::string> titles, body;
    std::vector<int> jumps;
    int page=0;
    explicit operator bool() const { return !body.empty(); }
    static PersonalBook parse(const std::string& data, const std::string& code) {
        PersonalBook out;
        if (data.empty() || data.size()>limit || data.back()!='\n' || code.size()!=4) return {};
        std::istringstream input(data);
        std::string header,line;
        if (!std::getline(input,header)) return {};
        while (std::getline(input,line)) {
            auto pos=line.find('|');
            if (out.body.size()>=32768 || pos==0 || pos>58 || line.size()<=pos+1 ||
                line.size()>pos+181 || line.find_first_not_of(' ',pos+1)==std::string::npos ||
                std::any_of(line.begin(),line.end(),[](unsigned char c){return c<32 || c>126;})) return {};
            out.titles.push_back(line.substr(0,pos));
            out.body.push_back(line.substr(pos+1));
        }
        if (!out || header!="FOLIO1 "+code+" "+std::to_string(out.body.size())) return {};
        // Keep chapter jumps bounded even for guides with many short headings.
        int gap=std::max(1,int(out.body.size()/512));
        for (int i=0;i<int(out.body.size());++i)
            if (!i || i-out.jumps.back()>=64 || (i-out.jumps.back()>=gap && out.titles[i]!=out.titles[i-1]))
                out.jumps.push_back(i);
        return out;
    }
    void road(progress::Road& r) const {
        for (int i:jumps) {
            if (i<=page) r.viewing=int(r.stops.size());
            r.stops.push_back({std::to_string(i+1)+"  "+titles[i]});
        }
    }
    void move(int delta) { if (*this) page=std::clamp(page+delta,0,int(body.size())-1); }
};
}
