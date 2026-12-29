// Read-only title readers. See docs/FOLIO-COMPANION.md for the memory maps.
// Each sample is one CompLink request. Never dereference a guest pointer.
#pragma once
#include <cstdint>
#include <sstream>
#include <string>
#include <vector>
#include <utility>
#include <cstdio>
#include "kirby.h"

namespace banana::nds::status
{
using Rows = std::vector<std::pair<std::string,std::string>>;
struct Range { unsigned address, length; };
using Plan = std::vector<Range>;
using Block = std::vector<uint8_t>;
using Sample = std::vector<Block>;

// Revision-zero adventure counters. Require a matching in-game marker
// before displaying a sample. No assumption about story flags or unlocks.
struct Adventure {
    const char* code;
    unsigned marker, score, player, ability;
};
inline constexpr Adventure adventures[] = {
    {"YKWE",0x0205aa08,0x0205b820,0x020771d2,0x020baf7b},
    {"YKWP",0x0205c7a8,0x0205d5c0,0x02073812,0x020bbafb},
    {"YKWJ",0x0205a5a8,0x0205b3c0,0x02076a92,0x020ba31b},
    {"YKWK",0x0205aa68,0x0205b880,0x02077232,0x020bb23b}
};
inline Plan plan(const std::string& code, int revision)
{
    if (revision != 0) return {};
    // Verify the header in emulated RAM too. 0x027ffe00 mirrors 0x023ffe00 on DS.
    constexpr Range header{0x023ffe0c,19};
    for (const auto& a : adventures)
        if (code==a.code) {
            // State block is 0x17c before score in YKWJ. The other
            // regional offsets are inferred from the same two anchors.
            Plan p={header,{a.marker,4},{a.score,5},{a.player,5},{a.score-0x17c,4},{a.ability,2}};
            // Do not extrapolate the distant optional flags to other regions.
            if (code=="YKWJ") { p.push_back({0x0206bdea,1}); p.push_back({0x0206e100,19}); }
            return p;
        }
    if (code=="A2DE")
        return {header,{0x0203bd34,2},{0x02085a14,5},{0x0208b324,1},{0x0208b364,36}};
    if (code=="C2SE" || code=="C2SP")
    {
        bool eu=code=="C2SP";
        unsigned table=eu?0x022ac720:0x022abde0;
        return {header,{table+0x936c,3*4*104},{table+0x984c,44},
            {eu?0x02354138u:0x02353538u,4},{(eu?0x021ba674u:0x021b9d34u)+0x748,2},
            {eu?0x022abfd4u:0x022ab694u,4}};
    }
    return {};
}

inline unsigned word(const Block& b, unsigned i=0)
{
    return b[i] | (unsigned(b[i+1])<<8) | (unsigned(b[i+2])<<16) | (unsigned(b[i+3])<<24);
}

inline Rows stage(const Sample& v)
{
    unsigned scene=v[1][0]+256*v[1][1];
    if (scene==4) return {{"Location","Title screen"}};
    if (scene==9) return {{"Location","World map"}};
    if (scene!=3) return {};
    const auto& player=v[4];
    unsigned world=v[2][4], node=v[2][0], power=v[3][0], lives=word(player), coins=word(player,24), score=word(player,32);
    if (world>=8 || !node || node>23 || lives>99 || coins>99 || score>99999999) return {};
    const char* special[]={"A","B","C","Ghost House","Tower","Castle","Pipe","Cannon","House","House","House","Fork","Tower 2","Final Castle","House"};
    const char* forms[]={"Small","Super","Fire","Mega","Mini","Shell"};
    std::string location=std::to_string(world+1)+"-"+(node<=8?std::to_string(node):special[node-9]);
    Rows rows={{"World",location},{"Lives",std::to_string(lives)},{"Coins",std::to_string(coins)},{"Score",std::to_string(score)}};
    if (power<6) rows.emplace_back("Power-up",forms[power]);
    return rows;
}

inline Rows explorers(const Sample& v, bool eu)
{
    const auto& roster=v[1];
    const auto& info=v[2];
    unsigned team=info[0x2b];
    if (team>=3 || word(info)!=(eu?0x022ac720u:0x022abde0u)+0x936c+team*4*104) return {};
    unsigned count=info[4+2*team]+256*info[5+2*team];
    if (!count || count>4) return {};
    Rows rows;
    unsigned id=v[4][0], floor=v[4][1];
    if (word(v[3])==(eu?0x021ba674u:0x021b9d34u) && id && id<180 && floor && floor<=99)
    {
        static const char* places[]={"","Beach Cave","Beach Cave Pit","Drenched Bluff","Mt. Bristle","Mt. Bristle Peak",
            "Waterfall Cave","Apple Woods","Craggy Coast","Side Path","Mt. Horn","Rock Path","Foggy Forest","Forest Path",
            "Steam Cave","Upper Steam Cave","Steam Cave Peak","Amp Plains","Far Amp Plains","Amp Clearing","Northern Desert",
            "Quicksand Cave","Quicksand Pit","Underground Lake","Crystal Cave","Crystal Crossing","Crystal Lake","Chasm Cave",
            "Dark Hill","Sealed Ruin","Deep Sealed Ruin","Sealed Ruin Pit","Dusk Forest","Deep Dusk Forest","Treeshroud Forest",
            "Brine Cave","Lower Brine Cave","Brine Cave Pit","Hidden Land","Hidden Highland","Old Ruins","Temporal Tower",
            "Temporal Spire","Temporal Pinnacle",
            "Mystifying Forest","Mystifying Forest Clearing","Blizzard Island","Crevice Cave",
            "Lower Crevice Cave","Crevice Cave Pit","Surrounded Sea","Miracle Sea",
            "Deep Miracle Sea","Miracle Seabed","Ice Aegis Cave","Regice Chamber",
            "Rock Aegis Cave","Regirock Chamber","Steel Aegis Cave","Registeel Chamber",
            "Aegis Cave Pit","Regigigas Chamber","Mt. Travail","The Nightmare",
            "Spacial Rift","Deep Spacial Rift","Spacial Rift Bottom","Dark Crater",
            "Deep Dark Crater","Dark Crater Pit"};
        std::string place=id<sizeof(places)/sizeof(*places)?places[id]:"Dungeon "+std::to_string(id);
        rows.emplace_back(place,"Floor "+std::to_string(floor));
    }
    unsigned seconds=word(v[5]);
    if (seconds<36000000) {
        char time[24]; snprintf(time,sizeof(time),"%u h %02u min",seconds/3600,(seconds/60)%60);
        rows.emplace_back("Play time",time);
    }
    // The active roster records levels at team updates, e.g. at floor entry.
    // Avoid reporting its stored HP as a live battle value.
    for (unsigned i=0;i<count;i++)
    {
        unsigned off=(team*4+i)*104, level=roster[off+2];
        if (!(roster[off]&1) || level<1 || level>100) return {};
        std::string name;
        for (int j=0;j<10;j++)
        {
            unsigned c=roster[off + 0x5e + j];
            if (!c) break;
            if (c<32 || c>126) { name.clear(); break; }
            name+=char(c);
        }
        if (name.empty()) name="Member "+std::to_string(i+1);
        rows.emplace_back(name,"Lv. "+std::to_string(level));
    }
    return rows;
}

inline Sample readSample(const Plan& ranges, const std::string& code, int rev, const std::string& response)
{
    if (ranges.empty()) return {};
    std::istringstream input(response);
    Sample data;
    for (auto range : ranges)
    {
        std::string line,op;
        if (!std::getline(input,line)) return {};
        std::istringstream in(line);
        unsigned address;
        if (!(in>>op>>std::hex>>address) || op!="READ_CORE_MEMORY" || address!=range.address) return {};
        Block b(range.length);
        for (auto& c : b) {
            unsigned byte;
            if (!(in>>byte) || byte>255) return {};
            c=uint8_t(byte);
        }
        if (in>>op) return {};
        data.push_back(std::move(b));
    }
    if (!(input>>std::ws).eof() || data[0].size()!=19) return {};
    if (std::string(data[0].begin(),data[0].begin()+4)!=code || data[0][18]!=rev) return {};
    return data;
}

inline Rows decode(const std::string& code, int rev, const std::string& response, kirby::Live* current=nullptr)
{
    if (current) *current={};
    auto data=readSample(plan(code,rev),code,rev,response);
    if (data.empty()) return {};
    for (const auto& a : adventures)
        if (code==a.code) {
            if (word(data[1])!=a.marker+28 || word(data[2])>9999999 || data[2][4]>99 ||
                data[3][0]>76 || data[3][2]>76 || (!data[3][0] && !data[3][2])) return {};
            const auto& loc=data[4];
            // Only follow playable and paused scenes. Never advance from a
            // counter alone, from a loading screen, or irreversibly on a rewind.
            if (current && (loc[0]==0 || loc[0]==11) && loc[1]<11 && loc[2]<32 &&
                loc[3]<128 && data[5][0]>0 && data[5][0]<=28 && data[5][1]>=1 && data[5][1]<=4) {
                current->goal=kirby::goalFor(loc[1],loc[2]);
                current->stage=loc[2]; current->room=loc[3];
                kirby::abilityOf(data[5][0],*current);
                if (code=="YKWJ" && loc[1]==1 && data[6][0]<4) current->switches=data[6][0];
                if (code=="YKWJ" && loc[1]==3) {
                    uint64_t bits=word(data[7]) | (uint64_t(word(data[7],4))<<32);
                    if (!(bits>>60) && __builtin_popcountll(bits)==data[7][18]) {
                        current->chests=bits; current->hasChests=true;
                    }
                }
            }
            return {{"Lives",std::to_string(data[2][4])},{"Score",std::to_string(word(data[2]))}};
        }
    return code=="A2DE"?stage(data):explorers(data,code=="C2SP");
}
}
