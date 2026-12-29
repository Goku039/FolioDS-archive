#pragma once
#include <charconv>
#include <map>
#include <sstream>
#include <cstdint>
#include <string>
#include <vector>

namespace banana::nds::progress {
// A named stage can have two intermediate objectives and an explicit
// completion event. A dash means no evidence. Only a validated reader may
// supply the flags. Never infer completion from the order in a guide.
struct Stage { int first=-1, second=-1, complete=-1; };
using Stages=std::map<std::string,Stage>;
inline bool add(Stages& stages, const std::string& row) {
    std::istringstream in(row);
    std::string key, field;
    Stage stage;
    if (stages.size()>=1024 || !std::getline(in,key,'|') || key.empty() || key.size()>80) return false;
    for (auto dest : {&stage.first,&stage.second,&stage.complete}) {
        if (!std::getline(in,field,'|') || field.empty()) return false;
        if (field=="-") continue;
        auto n=std::from_chars(field.data(),field.data()+field.size(),*dest);
        if (n.ec!=std::errc() || n.ptr!=field.data()+field.size() || *dest<0 || *dest>=1024) return false;
    }
    return in.eof() && stages.emplace(key,stage).second;
}
struct Evidence {
    unsigned skip = 0;
    bool done = false;
};
inline Evidence observe(const Stages& stages, const std::string& key,
                        const std::vector<uint8_t>& flags) {
    auto set = [&](int bit) {
        return bit>=0 && size_t(bit/8)<flags.size() && (flags[bit/8] & (1u << (bit%8)));
    };
    auto it=stages.find(key);
    if (it==stages.end()) return {};
    const Stage& s=it->second;
    return {set(s.second) ? 2u : set(s.first) ? 1u : 0u, set(s.complete)};
}

struct Stop {
    std::string title;
    bool done = false;
};
struct Road {
    std::vector<Stop> stops;
    int viewing = -1;
    int current = -1;
    bool following() const { return current >= 0 && current == viewing; }
};
}
