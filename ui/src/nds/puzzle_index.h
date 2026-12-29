// Read the in-memory puzzle index, never the player's .sav. The lowest
// outstanding entry is a suggestion, not a claim about the current scene.
#pragma once
#include "title_status.h"
#include "walkthrough.h"

namespace banana::nds::puzzles {
enum class Kind { Layton, Polarium, Career, Medals, Scores, Stars, Zones };
struct Layout {
    const char *code;
    unsigned table, count, stride, guard;
    Kind kind=Kind::Layton;
    int revision=0;
};
// Unspecified revisions default to zero. See FOLIO-ENGLISH-BATCHES.md for evidence.
inline constexpr Layout layouts[] = {
#include "route_layouts.inc"
    {"TADE",0x022fcbc4,43,4,0,Kind::Medals},
    {"TADP",0x022fc224,43,4,0,Kind::Medals},
    {"ASNP",0x020c8cd0,100,1,0x020c8d34,Kind::Polarium},
    {"ANWP",0x020f7645,15,7,0,Kind::Career},
    {"YLTE",0x021e67fc,153,1,0x021e6914},
    {"C3JE",0x020fe764,168,2,0x020fe726},
    {"C3JP",0x020fe764,168,2,0x020fe726},
    {"BLFE",0x020faab0,170,2,0x020faa74},
    {"BLFP",0x020e4970,170,2,0x020e4934}
};
inline const Layout* find(const std::string& code, int revision) {
    for (auto& l:layouts) if (code==l.code && revision==l.revision) return &l;
    return nullptr;
}
inline status::Plan plan(const Layout& l) {
    if (l.kind==Kind::Polarium) return {{0x023ffe0c,19},{l.table,100},{l.guard,1}};
    status::Plan ranges={{0x023ffe0c,19},{l.table,l.count*l.stride}};
    if (l.kind==Kind::Layton) ranges.push_back({l.guard,l.count==168?2u:4u});
    return ranges;
}
struct Snapshot {
    std::string key, suggestion;
    status::Block solved;
    unsigned found=0, cleared=0;
};
// Each chapter has its own set of events. Ignore unused bytes and the
// separate rival flags. A full set of event wins does not imply an ending.
inline Snapshot career(const status::Block& v) {
    Snapshot s;
    s.solved.resize(2);
    for (unsigned ch=0;ch<15;++ch) {
        unsigned count=ch<5?3:ch<12?6:4, first=0;
        for (unsigned i=0;i<count;++i) {
            unsigned won=v[7*ch+i];
            if (won>1) return {};
            if (won) ++s.cleared;
            else if (!first) first=i+1;
        }
        if (!first) s.solved[ch/8]|=1u<<(ch%8);
        else if (s.key.empty()) {
            s.key="C"+std::to_string(ch+1);
            s.suggestion="First unchecked event: "+std::to_string(first);
        }
    }
    if (!s.cleared) return {};
    if (s.key.empty()) { s.key="Index"; s.suggestion="All 69 events marked"; }
    return s;
}

inline Snapshot polarium(const status::Block& v, unsigned available) {
    if (!available || available>100 || available%10) return {};
    Snapshot s;
    s.solved.resize(13);
    s.found=available;
    for (unsigned i=0;i<100;++i) {
        if (v[i]>1 || (v[i] && i>=available)) return {};
        if (v[i]) {
            ++s.cleared;
            s.solved[i/8]|=1u<<(i%8);
        } else if (i<available && s.key.empty()) {
            unsigned n=i+1;
            // Never select an answer from a different board.
            s.key=(n<=32 || (n>=51 && n<=60))?"P"+std::to_string(n):"Method";
            s.suggestion="First open puzzle: "+std::to_string(n);
        }
    }
    if (s.key.empty()) { s.key="Index"; s.suggestion="Open set cleared"; }
    return s;
}

// Kirby Mass Attack. Both regions have the same 43 medal capacities.
// Use the low bits as an unordered set. The high bits do not identify
// which rainbow medal the player has or whether a stage has been cleared.
inline Snapshot medals(const status::Block& v) {
    constexpr char capacities[]="5335555535535535555333353555555355335553355";
    static_assert(sizeof capacities==44);
    Snapshot s;
    s.solved.resize(6);
    for (int i=0;i<43;++i) {
        unsigned mask=(1u<<(capacities[i]-'0'))-1;
        unsigned flags=v[4*i]&31u;
        if ((flags&~mask) || v[4*i]>=160 || v[4*i+1] || v[4*i+2] || v[4*i+3]) return {};
        if (flags==mask) s.solved[i/8]|=1u<<(i%8);
        else if (s.key.empty()) {
            s.key="M"+std::to_string(i+1);
            s.suggestion="First incomplete medal set";
        }
        while (flags) { ++s.cleared; flags&=flags-1; }
    }
    if (!s.cleared) return {};
    if (s.key.empty()) { s.key="Index"; s.suggestion="All 185 medals marked"; }
    return s;
}

// Five worlds. Each group stores eight ordinary levels, Secret and Extra.
// A score byte of 1 represents a zero-point clear, 101 a perfect one.
inline Snapshot scores(const status::Block& v) {
    if (v.size()!=50 || !v[0]) return {};
    Snapshot s;
    s.solved.resize(7);
    unsigned total[5]={};
    for (unsigned i=0;i<50;i++) {
        if (v[i]>101) return {};
        if (!v[i]) continue;
        s.solved[i/8]|=1u<<(i%8);
        ++s.cleared;
        total[i/10]+=v[i]-1;
    }
    // Visit ordinary stages in world order, then secrets, then eligible extras.
    for (unsigned pass=0;pass<3 && s.key.empty();pass++) {
        for (unsigned i=0;i<50;i++) {
            unsigned group=i%10<8 ? 0 : i%10-7;
            if (v[i] || group!=pass || (group==2 && total[i/10]<800)) continue;
            s.key="S"+std::to_string(i);
            break;
        }
    }
    if (s.key.empty()) {
        s.key="Index";
        s.suggestion=s.cleared==50?"All stages marked":"Raise world scores";
    } else s.suggestion="Next unmarked stage";
    return s;
}

// Both source patterns overlap on the 16 bytes for file 1. The character
// ordering is unknown, so only report totals and eligible mission types.
inline Snapshot stars(const status::Block& v) {
    if (v.size()!=16) return {};
    Snapshot s;
    unsigned ready=0;
    for (unsigned mask:v) {
        if (mask>31 && mask!=63) return {};
        if (mask==31) ++ready;
        if (mask==63) ++s.found;
        while (mask) { ++s.cleared; mask&=mask-1; }
    }
    if (!s.cleared) return {};
    s.key=s.found==16?"End":ready?"Final":"Base";
    s.suggestion=s.found==16?"All stars marked":ready?"Rival mission available":"Build a five-star set";
    return s;
}

// The two 21-score tables have different story orders. Never map a
// Blaze score to Sonic's route or treat a score as proof of the ending.
inline Snapshot zones(const status::Block& v) {
    if (v.size()!=172) return {};
    Snapshot s;
    s.solved.resize(3);
    for (unsigned i=0;i<21;i++) {
        for (unsigned offset:{0u,88u}) {
            unsigned score=0;
            for (unsigned b=0;b<4;b++) score|=unsigned(v[offset+4*i+b])<<(8*b);
            if (score>999999) return {};
            if (offset) s.found+=score!=0;
            else if (score) {
                ++s.cleared;
                s.solved[i/8]|=1u<<(i%8);
            } else if (s.key.empty()) s.key="Z"+std::to_string(i);
        }
    }
    if (!s.cleared && !s.found) return {};
    if (!s.cleared) { s.key="Blaze"; s.suggestion="Blaze scores only"; }
    else if (s.key.empty()) { s.key="Index"; s.suggestion="Check the Final Zone"; }
    else s.suggestion="First missing Sonic score";
    return s;
}

inline Snapshot read(const Layout& l, const std::string& reply) {
    auto data=status::readSample(plan(l),l.code,l.revision,reply);
    if (data.empty()) return {};
    if (l.kind==Kind::Zones) return zones(data[1]);
    if (l.kind==Kind::Stars) return stars(data[1]);
    if (l.kind==Kind::Scores) return scores(data[1]);
    if (l.kind==Kind::Medals) return medals(data[1]);
    if (l.kind==Kind::Career) return career(data[1]);
    if (l.kind==Kind::Polarium) return polarium(data[1],data[2][0]);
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
