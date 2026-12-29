// Spirit Tracks. Read a copy of the selected checkpoint in emulated RAM.
// No host pointer conversion, writes, file access or address search.
// Layout references and limitations in docs/FOLIO-COMPANION.md.
#pragma once
#include "title_status.h"

namespace banana::nds::spirit {
using namespace status;
struct Layout { const char* code; int rev; unsigned game, manager; };
inline constexpr Layout layouts[]={
    {"BKIE",0,0x02049a0c,0x020b6288},
    {"BKIP",0,0x02049a2c,0x020b62a8},
    {"BKIP",1,0x02049a2c,0x020b62f0},
};
struct Milestone { unsigned bit; const char *name; };
// Test the furthest documented milestone first. A flag is a checkpoint,
// never evidence that Link is currently in a specific room.
inline constexpr Milestone milestones[]={
    {0x2bd,"Demon Train down"},{0x12d,"Compass of Light"},
    {0x12f,"Lokomo Sword"},{0x0b0,"Bow of Light"},{0x0cb,"Sand Wand"},
    {0x00c,"Sand duet"},{0x102,"Tower summit"},{0x104,"Fire Temple clear"},
    {0x1a3,"Bow"},{0x0fa,"Three keys"},{0x00b,"Fire duet"},{0x012,"Fire map"},
    {0x0b8,"Ocean Temple clear"},{0x27b,"Whip"},{0x050,"Ocean Temple"},
    {0x009,"Ocean duet"},{0x057,"Carben sign"},{0x011,"Ocean map"},{0x0b7,"Snow Temple clear"},
    {0x061,"Snow Temple"},{0x00a,"Snow duet"},{0x010,"Snow map"},
    {0x092,"Forest Temple clear"},{0x01e,"Forest Temple"},
    {0x008,"Forest duet"},{0x00f,"Forest map"},{0x091,"First possession"},{0x003,"Recruit sword"},
    {0x034,"Spirit Flute"},{0x018,"Engineer certificate"},{0x035,"First train"}
};

inline std::string checkpoint(const Block& flags) {
    if (flags.size()!=128) return {};
    auto has=[&](unsigned bit){ return (flags[bit/8]>>(bit%8))&1; };
    if (has(0) || (has(0x010) && !has(0x00f)) || (has(0x011) && !has(0x010)) ||
        (has(0x012) && !has(0x011)) || (has(0x0b0) && !has(0x012)) ||
        (has(0x12d) && !has(0x0b0)) || (has(0x2bd) && !has(0x12d))) return {};
    for (auto mark:milestones)
        if (has(mark.bit)) {
            if ((mark.bit==0x091 && !has(0x003)) || (mark.bit==0x057 && !has(0x011))) return {};
            return mark.name;
        }
    return {};
}

struct Reader {
    const Layout* layout=nullptr;
    unsigned slotAddress=0;
    int slot=-1;
    Block flags;
    void select(const std::string& code,int rev) {
        *this={};
        for (auto& l:layouts) if (code==l.code && rev==l.rev) layout=&l;
    }
    void reset() { slotAddress=0; slot=-1; flags.clear(); }
    Plan plan() const {
        if (!layout) return {};
        Plan p={{0x023ffe0c,19},{layout->game+0x10,4},{layout->manager+0x206,2},
                {layout->manager+0x214,4}};
        // Only an aligned, complete 0x1300-byte GameSaveSlot in DS main
        // RAM can produce a subsequent request. Read only its 128 flag bytes.
        if (slotAddress) p.push_back({slotAddress+0x40,128});
        return p;
    }
    std::string sample(const std::string& reply) {
        flags.clear();
        if (!layout) return {};
        auto v=readSample(plan(),layout->code,layout->rev,reply);
        if (v.empty()) { reset(); return {}; }
        auto base=word(v[1]);
        int index=v[2][0]+256*v[2][1];
        if (index>1 || word(v[3])!=0 || base<0x02000000 || base>0x02400000-0x1300 || base%4) {
            reset(); return {};
        }
        // Discard old flags on slot switch, allocation change or first poll.
        if (slotAddress!=base || index!=slot) {
            slotAddress=base; slot=index; return {};
        }
        auto key=checkpoint(v.at(4));
        if (!key.empty()) flags=std::move(v.at(4));
        return key;
    }
};
}
