// Exercise the same rule parser and matcher as the offline Companion.
#include "nds/offline_guide.h"
#include "nds/starter_guide.h"
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <stdexcept>

using namespace banana::nds;
namespace fs=std::filesystem;
using namespace std;

static void require(bool ok, const string& context)
{
    if (!ok) throw runtime_error(context);
}

static string readFile(const fs::path& path, size_t limit)
{
    ifstream in(path);
    require(in.good() && fs::file_size(path)<=limit,path.string());
    return {istreambuf_iterator<char>(in),{}};
}

struct Pack {
    vector<unsigned> limits;
    offline::Rules rules;
    bool matched=false, unknown=false;
};

static Pack profile(const fs::path& path)
{
    Pack pack;
    string line;
    istringstream data(readFile(path,4096));
    while (getline(data,line)) {
        if (line.empty() || line.front()=='#') continue;
        istringstream in(line);
        unsigned addr,width,limit;
        string label;
        require((in >> hex >> addr >> dec >> width >> limit) && getline(in >> ws,label) &&
            label.size()<=24 && (width==1 || width==2 || width==4) &&
            addr>=0x02000000 && addr<=0x02400000-width &&
            (width==4 || limit<(1u<<(width*8))),path.string()+" "+line);
        pack.limits.push_back(limit);
    }
    require(!pack.limits.empty() && pack.limits.size()<=3,path.string());
    return pack;
}

// Use the production order of precedence. A rule hidden by a preceding
// rule never gets a hit. Skip unused dimensions, e.g. the lives counter.
static size_t checkReachable(const Pack& pack, const string& name)
{
    vector<unsigned> values(pack.limits.size()), hits(pack.rules.size());
    size_t count=1;
    vector<unsigned> bounds(values.size());
    for (auto& r:pack.rules)
        for (auto c:r.conditions) bounds[c.index]=pack.limits[c.index];
    for (auto b:bounds) {
        require(b<1000000 && count<=1000000/(b+1),name+" needs a dedicated large-domain test");
        count*=b+1;
    }
    for (size_t i=0;i<count;++i) {
        auto n=i;
        for (size_t k=0;k<bounds.size();++k) {
            values[k]=n%(bounds[k]+1);
            n/=bounds[k]+1;
        }
        int index=offline::match(pack.rules,values);
        if (index>=0) ++hits.at(index);
    }
    for (size_t i=0;i<hits.size();++i)
        require(hits[i]>0,name+" unreachable: "+pack.rules[i].text[0]);
    return count;
}

int main(int argc, char** argv) try {
    for (auto code : {"C2SE","C2SP"}) {
        for (auto area : {"Waterfall Cave","Steam Cave","Upper Steam Cave","Crystal Crossing","Temporal Tower","Temporal Spire"}) {
            auto goal=offline::directions(code,{{area,"Floor 2"}});
            require(goal.size()==4 && goal[0]==string(area)+" / Floor 2" &&
                    goal[2]!="Watch your Belly as you explore.",area);
        }
        for (auto arena : {"Beach Cave Pit","Mt. Bristle Peak","Steam Cave Peak","Amp Clearing",
                           "Underground Lake","Crystal Lake","Sealed Ruin Pit","Brine Cave Pit",
                           "Old Ruins","Temporal Pinnacle"}) {
            auto step=offline::directions(code,{{arena,"Floor 1"}});
            require(step.size()==4 && step[0]==string(arena)+" / Floor 1" &&
                    step[3].find("stairs")==string::npos,arena);
        }
        for (auto area : {"Northern Desert","Quicksand Cave","Quicksand Pit","Brine Cave",
                         "Lower Brine Cave","Hidden Land","Hidden Highland"}) {
            auto step=offline::directions(code,{{area,"Floor 3"}});
            require(step.size()==4 && step[1]!="Check the team before moving.",area);
        }
        require(offline::directions(code,{{"Play time","0 h 13 min"}}).empty(),"missing location");
    }
    auto one=offline::directions("A2DE",{{"World","1-1"}});
    auto two=offline::directions("A2DE",{{"World","1-2"}});
    require(one.size()==4 && two.size()==4 && one[2].find("Mega Mushroom")!=string::npos &&
            two[3].find("hidden pipe")!=string::npos,"world 1 directions");
    require(offline::directions("A2DP",{{"World","1-2"}}).empty(),"wrong region");
    require(offline::directions("A2DE",{}).empty(),"missing snapshot");
    fs::path dir=argc>1?argv[1]:"system/rootfs/usr/share/banana/companions/nds";
    map<string,Pack> packs;
    size_t checks=0, rules=0, cases=0;
    for (auto& entry:fs::directory_iterator(dir)) {
        auto path=entry.path();
        if (path.extension()!=".tsv") continue;
        string name=path.stem().string();
        unsigned rev;
        require(name.size()>=6 && name[4]=='-' && offline::number(name.substr(5),rev)
            && rev<=255 && to_string(rev)==name.substr(5) &&
            name.substr(0,4).find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")==string::npos,name);
        packs.emplace(name,profile(path));
    }
    for (auto& entry:fs::directory_iterator(dir)) {
        auto path=entry.path();
        if (path.extension()!=".steps") continue;
        string name=path.stem().string();
        require(packs.count(name),name+" missing matching profile");
        auto& pack=packs.at(name);
        pack.rules=offline::parse(readFile(path,65536),pack.limits.size());
        require(!pack.rules.empty(),name+" malformed steps");
        checks+=checkReachable(pack,name);
        rules+=pack.rules.size();
    }
    string row;
    istringstream tests(readFile(argc>2?argv[2]:"tools/folio/guide-cases.tsv",1024*1024));
    while (getline(tests,row)) {
        if (row.empty() || row.front()=='#') continue;
        string name,fields,expected;
        istringstream in(row);
        require(getline(in,name,'\t') && getline(in,fields,'\t') && getline(in,expected) &&
            packs.count(name) && !fields.empty() && fields.back()!=',',row);
        auto& pack=packs.at(name);
        vector<unsigned> values;
        string token;
        istringstream nums(fields);
        while (getline(nums,token,',')) {
            unsigned n;
            require(offline::number(token,n) && values.size()<pack.limits.size() &&
                    n<=pack.limits[values.size()],row);
            values.push_back(n);
        }
        require(values.size()==pack.limits.size(),row);
        int index=offline::match(pack.rules,values);
        require((index<0?"-":pack.rules.at(index).text[0])==expected,row);
        if (index<0) pack.unknown=true;
        else pack.matched=true;
        ++cases;
    }
    for (auto& [name,pack]:packs)
        require(pack.rules.empty() || (pack.matched && pack.unknown),name+" missing match or unknown case");
    set<string> codes;
    for (auto& route:starter::routes) {
        for (string code:{route.us,route.eu})
            require(code.size()==4 && codes.insert(code).second && starter::lookup(code)==&route,code);
        for (auto& page:route.pages)
            for (string s:{page.title,page.first,page.second,page.third})
                require(s.find_first_not_of(" \t")!=string::npos,route.us);
    }
    require(rules>0 && cases>0 && !starter::lookup("???"),"missing coverage");
    cout<<"PASS "<<codes.size()<<" starter IDs, "<<packs.size()<<" profiles, "<<rules
        <<" reachable rules, "<<checks<<" field combinations, "<<cases<<" expected outcomes\n";
} catch (const exception& e) {
    cerr<<"Guide fixture failed: "<<e.what()<<'\n';
    return 1;
}
