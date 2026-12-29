// Local, data-only progress rules. Input is a single checked game snapshot.
// Each row has ANDed field predicates, a heading and three directions.
// Predicates are field-index:mask:min:max. The first matching row wins.
#pragma once
#include "title_status.h"
#include <array>
#include <algorithm>
#include <charconv>
#include <string_view>

namespace banana::nds::offline
{
struct Rule {
    struct Condition { unsigned index, mask, low, high; };
    std::vector<Condition> conditions;
    std::array<std::string,4> text;
};
using Rules=std::vector<Rule>;

inline bool number(std::string_view s,unsigned& n)
{
    auto parsed=std::from_chars(s.data(),s.data()+s.size(),n);
    return parsed.ec==std::errc() && parsed.ptr==s.data()+s.size();
}

inline Rules parse(const std::string& bytes,size_t fields)
{
    if (!fields || fields>3 || bytes.size()>65536) return {};
    std::istringstream input(bytes);
    Rules rules;
    std::string row;
    while (std::getline(input,row)) {
        if (!row.empty() && row.back()=='\r') row.pop_back();
        if (row.empty() || row[0]=='#') continue;
        if (rules.size()>=256 || row.size()>512 || std::count(row.begin(),row.end(),'\t')!=4) return {};
        std::istringstream line(row);
        std::string checks;
        std::getline(line,checks,'\t');
        Rule rule;
        if (checks.empty() || checks.back()==',') return {};
        std::istringstream list(checks);
        std::string expr;
        while (std::getline(list,expr,',')) {
            if (rule.conditions.size()>=8 || std::count(expr.begin(),expr.end(),':')!=3) return {};
            Rule::Condition cond{};
            std::istringstream parts(expr);
            std::string value;
            for (auto* n : {&cond.index,&cond.mask,&cond.low,&cond.high})
                if (!std::getline(parts,value,':') || !number(value,*n)) return {};
            if (cond.index>=fields || !cond.mask || cond.low>cond.high || cond.high>cond.mask) return {};
            rule.conditions.push_back(cond);
        }
        for (auto& s : rule.text)
            if (!std::getline(line,s,'\t') || s.empty() || s.size()>80 ||
                std::any_of(s.begin(),s.end(),[](unsigned char c) {return c<32 || c==127;})) return {};
        rules.push_back(std::move(rule));
    }
    return rules;
}

inline int match(const Rules& rules,const std::vector<unsigned>& values)
{
    for (size_t i=0;i<rules.size();++i) {
        bool ok=true;
        for (auto c : rules[i].conditions) {
            if (c.index>=values.size()) return -1;
            auto v=values[c.index]&c.mask;
            if (v<c.low || v>c.high) {ok=false;break;}
        }
        if (ok) return int(i);
    }
    return -1;
}

// The two built-in readers already validate their location and player
// structures. Only present what those structures can establish.
inline std::vector<std::string> directions(const std::string& code,const status::Rows& rows)
{
    if (rows.empty()) return {};
    auto& location=rows.front();
    if (code=="A2DE") {
        if (location.first=="Location" && location.second=="Title screen")
            return {"Title screen","Select Mario Game.","Choose your save file.","Pick a course on the world map."};
        if (location.first=="Location")
            return {"World map","Move to an open course.","Press A to enter.","Find its exit to open the next path."};
        if (location.first!="World") return {};
        auto place=location.second;
        if (place=="1-1") return {"Course 1-1","Move right and hit the question blocks.",
            "Use the Mega Mushroom to break obstacles.","Follow the path to the goal pole."};
        if (place=="1-2") return {"Course 1-2","Find the last tilting platform.",
            "Raise the right end and run above the ceiling.","Use the hidden pipe for the red exit."};
        std::string tip="Check above pipes for Star Coins.";
        std::string goal="Reach the flagpole to finish.";
        if (place=="2-Castle" || place=="5-Castle") {
            tip="For the extra route, keep a Mini Mushroom.";
            goal=place=="2-Castle"?"Win as Mini Mario to reach World 4.":"Win as Mini Mario to reach World 7.";
        } else if (place.find("Castle")!=std::string::npos || place.find("Tower")!=std::string::npos) {
            tip="Keep a reserve power-up for the boss.";
            goal="Enter the large doors to fight.";
        } else if (place.find("Ghost House")!=std::string::npos) {
            tip="Check doors for loops and hidden exits.";
        }
        return {"Course "+place,rows.size()>1 && rows[1].second=="1"?"Last life. Pick up a power-up first.":"Look for the midway flag.",tip,goal};
    }
    if ((code=="C2SE" || code=="C2SP") && location.second.rfind("Floor ",0)==0) {
        auto place=location.first;
        // A boss arena is not a staircase floor. Describe the encounter,
        // never assume a win, a particular inventory or a story flag.
        auto here=place+" / "+location.second;
        if (place=="Beach Cave Pit")
            return {here,"Face Koffing and Zubat with your partner.","Focus both attacks on one foe.","Recover the Relic Fragment after the fight."};
        if (place=="Mt. Bristle Peak")
            return {here,"Move into range of Drowzee.","Keep your partner close and use your strongest moves.","Defeat Drowzee to rescue Azurill."};
        if (place=="Steam Cave Peak")
            return {here,"Keep both explorers within reach of Groudon.","Use Water or Grass moves if available.","Watch both HP bars until the battle ends."};
        if (place=="Amp Clearing")
            return {here,"Use a room-wide move or a crowd-control item.","Avoid Electric attacks against this group.","Concentrate on one foe at a time."};
        if (place=="Underground Lake")
            return {here,"Prepare for the fight with Mesprit.","Use Dark, Bug or Ghost attacks if available.","Heal when needed and finish the battle."};
        if (place=="Crystal Lake")
            return {here,"Close in on Grovyle together.","Try Fire, Ice or Flying moves.","The story can continue even if you lose here."};
        if (place=="Sealed Ruin Pit")
            return {here,"Strike Spiritomb from a distance if possible.","Avoid Normal and Fighting attacks.","Use a Sleep Seed if you need time to heal."};
        if (place=="Brine Cave Pit")
            return {here,"Face Kabutops and the two Omastar.","Try Grass attacks against their Rock and Water types.","Finish one opponent before switching targets."};
        if (place=="Old Ruins")
            return {here,"Prepare for Dusknoir and the Sableye.","Disable the group with a stun or sleep item.","Use attacks that can hit Ghost types."};
        if (place=="Temporal Pinnacle")
            return {here,"Prepare for Dialga's Roar of Time.","Use a Sleep Seed if you have one.","Try Fighting or Ground moves while Dialga rests."};
        if (place=="Northern Desert")
            return {here,"Keep food for the long trek.","Watch HP during sandstorms.","Find the stairs toward the quicksand pools."};
        if (place=="Quicksand Cave" || place=="Quicksand Pit")
            return {here,"Watch for Ground types and sandstorms.","Keep healing items for Mesprit.","Take the stairs toward Underground Lake."};
        if (place=="Brine Cave" || place=="Lower Brine Cave")
            return {here,"Use ranged moves across water.","Keep Grass moves ready for the pit.","Follow the stairs toward the coast."};
        if (place=="Hidden Land" || place=="Hidden Highland")
            return {here,"Stay near Grovyle and your partner.","Keep a crowd-control item for the ruins.","Use the stairs to advance toward the Old Ruins."};
        std::string tip="Watch your Belly as you explore.";
        std::string goal="Find the stairs to the next floor.";
        if (place=="Apple Woods") tip="Look for Perfect Apples for the guild.";
        if (place=="Drenched Bluff") tip="Search for Spoink's lost pearl.";
        if (place=="Mt. Bristle") tip="Climb toward Azurill at the peak.";
        if (place=="Beach Cave") tip="Track the thieves to Beach Cave Pit.";
        if (place=="Waterfall Cave") tip="Search the last chamber for a large gem.";
        if (place=="Steam Cave" || place=="Upper Steam Cave") tip="Save healing items for the peak.";
        if (place=="Crystal Crossing") tip="Prepare to face Grovyle at Crystal Lake.";
        if (place=="Temporal Tower" || place=="Temporal Spire") tip="Keep Reviver Seeds for the summit.";
        return {place+" / "+location.second,"Check the team before moving.",tip,goal};
    }
    return {};
}
}
