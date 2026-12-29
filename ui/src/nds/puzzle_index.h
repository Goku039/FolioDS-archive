// Read the in-memory puzzle index, never the player's .sav. The lowest
// outstanding entry is a suggestion, not a claim about the current scene.
#pragma once
#include "title_status.h"
#include "walkthrough.h"

namespace banana::nds::puzzles {
struct Layout {
    const char *code;
    unsigned table, count, stride, guard;
};
// English revision 0 only. See FOLIO-ENGLISH-BATCHES.md for evidence.
inline constexpr Layout layouts[] = {
    {"YLTE",0x021e67fc,153,1,0x021e6914},
    {"C3JE",0x020fe764,168,2,0x020fe726},
    {"C3JP",0x020fe764,168,2,0x020fe726},
    {"BLFE",0x020faab0,170,2,0x020faa74},
    {"BLFP",0x020e4970,170,2,0x020e4934}
};
inline const Layout* find(const std::string& code, int revision) {
    if (!revision) for (auto& l:layouts) if (code==l.code) return &l;
    return nullptr;
}
inline status::Plan plan(const Layout& l) {
    return {{0x023ffe0c,19},{l.table,l.count*l.stride},{l.guard,l.count==168?2u:4u}};
}
struct Snapshot {
    std::string key;
    status::Block solved;
    unsigned found=0, cleared=0;
};
inline Snapshot read(const Layout& l, const std::string& reply) {
    auto data=status::readSample(plan(l),l.code,0,reply);
    if (data.empty()) return {};
    Snapshot s;
    s.solved.resize((l.count+7)/8);
    const auto& guard=data[2];
    for (unsigned i=0;i<l.count;i++) {
        const auto bits=data[1][i*l.stride]&3;
        if (bits==3) return {};
        if (!bits) continue;
        ++s.found;
        if (bits==2) {
            s.solved[i/8]|=1u<<(i%8);
            ++s.cleared;
        } else if (s.key.empty()) {
            char id[12];
            std::snprintf(id,sizeof id,"P%03u",i+1);
            s.key=id;
        }
    }
    if (!s.found) return {};
    if (l.count==168) {
        if (guard[0]!=s.found || guard[1]!=s.cleared) return {};
    } else {
        // A second, independently bounded marker. Reject unloaded or
        // implausible hint coin data. Either balance can legitimately be 0.
        unsigned a=guard[0]+256u*guard[1], b=guard[2]+256u*guard[3];
        if ((!a && !b) || a>999 || b>999) return {};
    }
    if (s.key.empty()) s.key="Index";
    return s;
}
}
