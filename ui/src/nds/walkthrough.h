#pragma once
#include <algorithm>
#include "walk_index.h"
#include "offline_guide.h"
#include <array>
#include <map>
#include <sstream>
#include <string>
#include <vector>

namespace banana::nds::walk {
struct Book {
    std::vector<std::array<std::string,4>> pages;
    std::map<std::string,int> index;
    int current=-1, selected=0;
    bool tracking=false, paused=false;

    // No expression evaluation. Keys only select a page after a separate,
    // version-specific reader has validated the entire sample.
    void observe(const std::string& key) {
        auto it=index.find(key);
        current=tracking && it!=index.end() ? it->second : -1;
        if (tracking && !paused) selected=current<0 ? 0 : current;
    }
    void move(int delta) {
        if (pages.empty()) return;
        paused=tracking;
        selected=std::clamp(selected+delta,0,int(pages.size())-1);
    }
    void resume() {
        paused=false;
        selected=current<0 ? 0 : current;
    }
    bool following() const { return !paused && current>=0; }
};

// A firmware mission table already contains fully authored pages. Reuse
// the prose on other releases without applying its addresses or predicates.
inline Book missions(const offline::Rules& rules,bool tracking) {
    Book out;
    for (const auto& rule:rules) {
        if (!out.index.emplace(rule.text[0],int(out.pages.size())).second) return {};
        out.pages.push_back(rule.text);
    }
    out.tracking=tracking && !out.pages.empty();
    return out;
}

inline Book parse(const std::string& bytes,bool tracking) {
    Book out;
    if (bytes.size()>262144) return {};
    std::istringstream input(bytes);
    std::string line;
    while (std::getline(input,line)) {
        if (line.empty() || line.front()=='#') continue;
        if (out.pages.size()>=1024 || std::count(line.begin(),line.end(),'|')!=4 ||
            std::any_of(line.begin(),line.end(),[](unsigned char c){return c<32 || c>126;})) return {};
        std::istringstream row(line);
        std::string key;
        if (!std::getline(row,key,'|') || key.empty() || key.size()>80) return {};
        if (key!="-" && !out.index.emplace(key,int(out.pages.size())).second) return {};
        auto& page=out.pages.emplace_back();
        for (auto& field:page)
            if (!std::getline(row,field,'|') || field.find_first_not_of(' ')==std::string::npos ||
                field.size()>80) return {};
    }
    out.tracking=tracking && !out.index.empty();
    return out;
}
}
