// Exercise the same rule parser and matcher as the offline Companion.
#include "nds/offline_guide.h"
#include "nds/starter_guide.h"
#include "nds/walkthrough.h"
#include "nds/route_reader.h"
#include "nds/puzzle_index.h"
#include "nds/spirit_tracks.h"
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
    for (auto bad:{"key|goal|a|b", "a|goal|a|b|", "a|goal|x|y|z\na|dupe|x|y|z"})
        require(walk::parse(bad,true).pages.empty(),"invalid walkthrough");
    set<string> checkedTracks;
    for (auto entry:walk::catalog) {
        string code=entry.code;
        auto bytes=readFile(dir/entry.file,262144);
        bool tracking=walk::supports(entry,0);
        auto book=fs::path(entry.file).extension()==".steps" ?
            walk::missions(offline::parse(bytes,3),tracking) : walk::parse(bytes,tracking);
        require(!book.pages.empty(),code);
        if (book.index.empty() && !tracking) {
            for (int i=0;i<int(book.pages.size());++i) {
                book.observe("unmatched");
                require(!book.following() && book.selected==i && !book.visible(0).empty(),code+" browse");
                book.move(1);
            }
            require(book.selected==int(book.pages.size())-1,code+" last page");
            for (size_t i=0;i<book.pages.size();++i) book.move(-1);
            require(book.selected==0,code+" back to start");
        }
        const map<string,int> mainRoutes={{"AKUE",18},{"YCSP",10},{"AZKP",7},{"YQUJ",994},{"YQUE",994},{"YQUP",994},{"YVIE",926},{"YVIP",926},{"B6FE",21},{"B46E",38},{"B46P",38},{"BCME",30},{"BCMP",30}};
        if (mainRoutes.count(code)) {
            require(book.index.empty() && int(book.pages.size())==mainRoutes.at(code),code+" incomplete route");
            for (int rev=0;rev<256;++rev)
                require(!walk::supports(entry,rev),code+" unverified tracking");
        }
        if (code=="YLKE" || code=="YLKP") {
            require(!book.tracking && book.pages.size()==18,code+" manual only");
            for (int i=0;i<18;i++) {
                book.observe("fake");
                require(book.selected==i && !book.following(),code+" page drift");
                book.move(1);
            }
            require(book.selected==17 && book.pages[17][0]=="13 The End / Heart",code+" last");
            for (int i=0;i<18;i++) book.move(-1);
            require(book.selected==0 && book.pages[0][0]=="01 Prologue / First duel",code+" first");
        }
        for (auto& [key,i]:book.index) {
            book.observe(key);
            require(book.following()==book.tracking,code+key);
            if (book.tracking) require(book.selected==i,key);
            book.move(1); auto pinned=book.selected;
            book.observe("");
            require(!book.following() && pinned==book.selected,"manual hold");
            book.resume(); require(!book.following() && book.selected==0,"clear");
        }
        for (int rev=0;rev<=255;rev++) {
            if (!walk::supports(entry,rev)) continue;
            auto name=code+"-"+to_string(rev);
            auto path=dir/(name+".track");
            bool custom=puzzles::find(code,rev) || code=="BKIP" || code=="BKIE" || !status::plan(code,rev).empty()
                || fs::exists(dir/(name+".steps"));
            if (custom) {
                require(!fs::exists(path),name+" competing track");
                continue;
            }
            require(!fs::exists(dir/(name+".tsv")) && checkedTracks.insert(name).second
                    && route::parse(readFile(path,65536),code,rev,book),name+" missing or invalid reader");
        }
        if (code=="AMHP") {
            auto reader=route::parse(readFile(dir/"AMHP-1.track",65536),code,1,book);
            require(reader && book.index.size()==66 && !walk::supports(entry,0),code);
            for (unsigned i=0;i<256;++i) {
                require(reader.match({2,i})==(i>=27 && i<=92?"R"+to_string(i):""),"room map");
                require(reader.match({3,i}).empty(),"multiplayer");
            }
        }
        if (code=="ANOP" || code=="AP2P" || code=="AL8E" || code=="AL8P") {
            auto reader=route::parse(readFile(dir/(code+"-0.track"),65536),code,0,book);
            require(reader && book.suggestion && !walk::supports(entry,1),code);
            if (code=="ANOP") {
                require(book.prose && reader.match({19,19})=="Chapter3" && reader.match({39,39})=="Epilogue"
                        && reader.match({41,41})=="Ending",code);
                for (unsigned i=0;i<256;i++)
                    require(reader.match({i,i+1}).empty() && reader.match({i+1,i}).empty(),"split mirror");
            } else if (code=="AL8P") {
                require(reader.match({14})=="Peru" && reader.match({50})=="Redux"
                        && reader.match({1}).empty(),code);
            } else if (code=="AL8E") require(reader.match({1})=="Bolivia" && reader.match({14}).empty(),code);
            else require(reader.match({7})=="Magmoor" && reader.match({6}).empty(),code);
            require(reader.match(vector<unsigned>(reader.fields.size(),0)).empty(),"blank memory");
            continue;
        }
        if (!walk::supports(entry,0)) continue;
        if (code=="ANWP" || code=="ASNP" || code=="TADE" || code=="TADP") {
            auto layout=puzzles::find(code,0);
            require(layout && !puzzles::find(code,1),code);
            auto check=[&](const puzzles::Snapshot& snap, string key) {
                require(snap.key==key && book.index.count(key),code+" "+key);
                book.observe(snap.key,snap.solved);
                require(book.following() && book.selected==book.index.at(key),key);
            };
            if (code=="ANWP") {
                status::Block data(105);
                require(puzzles::career(data).key.empty(),"no results");
                for (unsigned c=0;c<15;++c) for (unsigned j=0;j<(c<5?3u:c<12?6u:4u);++j) data[7*c+j]=1;
                check(puzzles::career(data),"Index");
                for (unsigned i=0;i<105;i++) if (data[i]) {
                    data[i]=0;
                    auto snap=puzzles::career(data);
                    check(snap,"C"+to_string(1+i/7));
                    require(snap.cleared==68 && snap.suggestion=="First unchecked event: "+to_string(1+i%7),"event");
                    data[i]=2; require(puzzles::career(data).key.empty(),"bad event"); data[i]=1;
                }
            } else if (code=="ASNP") {
                status::Block data(100,1);
                check(puzzles::polarium(data,100),"Index");
                for (unsigned i=1;i<=100;i++) {
                    data[i-1]=0;
                    auto snap=puzzles::polarium(data,100);
                    check(snap,i<=32 || (i>=51 && i<=60)?"P"+to_string(i):"Method");
                    require(snap.cleared==99 && snap.suggestion=="First open puzzle: "+to_string(i),"open");
                    data[i-1]=1;
                }
                require(puzzles::polarium(data,10).key.empty(),"locked");
                data.assign(100,0);
                require(puzzles::polarium(data,0).key.empty() && puzzles::polarium(data,11).key.empty(),"count");
                check(puzzles::polarium(data,10),"P1");
            } else {
                status::Block data(172);
                require(puzzles::medals(data).key.empty(),"blank");
                for (int i=0;i<43;++i)
                    data[i*4]=book.pages.at(book.index.at("M"+to_string(i+1)))[1].find("of 5.")!=string::npos?31:7;
                check(puzzles::medals(data),"Index");
                for (int i=0;i<43;++i) {
                    auto v=data[i*4];
                    for (int bit=1;bit<=v;bit*=2) {
                        data[i*4]=v^bit;
                        auto snap=puzzles::medals(data);
                        auto key="M"+to_string(i+1);
                        check(snap,key);
                        progress::Road road;
                        book.road(road);
                        require(snap.cleared==184 && !road.stops.at(book.index.at(key)).done,"missing medal");
                    }
                    data[i*4]=v;
                }
                data[4]=8; require(puzzles::medals(data).key.empty(),"extra medal");
            }
            continue;
        }
        if (code=="ASCE" || code=="ASCP" || code=="ASCJ") {
            auto l=puzzles::find(code,0);
            require(l && l->table==(code=="ASCJ"?0x022c46b0u:0x022c4690u) && !puzzles::find(code,1),code);
            status::Block v(172);
            require(puzzles::zones(v).key.empty(),"no scores");
            v[88]=1;
            require(puzzles::zones(v).key=="Blaze","only Blaze");
            for (unsigned i=0;i<21;i++) v[4*i]=1;
            require(puzzles::zones(v).key=="Index","all Sonic scores");
            for (unsigned i=0;i<21;i++) {
                v[4*i]=0;
                auto snap=puzzles::zones(v);
                require(snap.key=="Z"+to_string(i) && book.index.count(snap.key) &&
                        snap.cleared==20 && snap.found==1,"Sonic gap");
                v[4*i]=1;
            }
            v[171]=1;
            require(puzzles::zones(v).key.empty(),"impossible Blaze score");
            continue;
        }
        if (code=="AYWE" || code=="AYWP") {
            require(!puzzles::find(code,2) && book.stages.size()==50,code);
            for (int rev:{0,1}) {
                auto l=puzzles::find(code,rev);
                unsigned base=code=="AYWE" ? (rev?0x020ecd14:0x020eca84) : (rev?0x020ece14:0x020ecb64);
                require(l && l->table==base && walk::supports(entry,rev),code);
            }
            status::Block v(50,101);
            require(puzzles::scores(v).key=="Index","all scores");
            for (unsigned i=1;i<50;i++) {
                v[i]=0;
                auto snap=puzzles::scores(v);
                auto k="S"+to_string(i);
                require(snap.key==k && snap.cleared==49 && book.index.count(k),code+k);
                book.observe(k,snap.solved);
                progress::Road road;
                book.road(road);
                require(!road.stops.at(book.selected).done && road.stops.at(book.index.at("S0")).done,k);
                v[i]=102;
                require(puzzles::scores(v).key.empty(),"bad score");
                v[i]=101;
            }
            v[8]=v[10]=0;
            require(puzzles::scores(v).key=="S10","main before secret");
            v.assign(50,1); v[9]=0;
            require(puzzles::scores(v).key=="Index","extra locked");
            v.assign(50,0);
            require(puzzles::scores(v).key.empty(),"blank");
            v[0]=1;
            require(puzzles::scores(v).key=="S1","zero score clear");
            continue;
        }
        if (code=="AY9E" || code=="AY9P") {
            auto l=puzzles::find(code,0);
            require(l && l->table==0x020a800c && !puzzles::find(code,1),code);
            status::Block v(16);
            require(puzzles::stars(v).key.empty(),"no stars");
            for (auto key:{"Base","Final","End"}) require(book.index.count(key),code);
            for (unsigned i=0;i<16;i++) {
                v[i]=16;
                auto a=puzzles::stars(v);
                require(a.key=="Base" && a.cleared==1+6*i,"nonsequential missions");
                v[i]=31;
                require(puzzles::stars(v).key=="Final","eligible final");
                v[i]=32;
                require(puzzles::stars(v).key.empty(),"impossible final");
                v[i]=64;
                require(puzzles::stars(v).key.empty(),"unknown bit");
                v[i]=63;
            }
            require(puzzles::stars(v).key=="End" && puzzles::stars(v).cleared==96,"all missions");
            continue;
        }
        if (auto layout=puzzles::find(code,0)) {
            const unsigned total=code=="YLTE"?153:code.substr(0,3)=="C3J"?168:170;
            require(!puzzles::find(code,1) && layout->count==total && book.index.size()==total+1,code);
            status::Block header(19), table(total*layout->stride), guard(total==168?2:4);
            copy(code.begin(),code.end(),header.begin());
            auto sample=[&]() {
                ostringstream o;
                auto ranges=puzzles::plan(*layout);
                auto emit=[&](int r,const status::Block& data) {
                    o<<"READ_CORE_MEMORY "<<hex<<ranges[r].address;
                    for (unsigned n:data) o<<" "<<n;
                    o<<"\n";
                };
                emit(0,header); emit(1,table); emit(2,guard);
                return puzzles::read(*layout,o.str());
            };
            require(sample().key.empty(),"unloaded puzzle index");
            guard[0]=1;
            for(unsigned i=0;i<total;++i) {
                string key="P"+to_string(1001+i).substr(1);
                auto& cell=table.at(i*layout->stride);
                cell=1;
                auto found=sample();
                require(found.key==key && found.found==1 && found.cleared==0,code+key);
                book.observe(found.key,found.solved);
                require(book.pages.at(book.selected)[0].find(key.substr(1)+" / ")==0,code+key);
                cell=2;
                if (total==168) guard[1]=1;
                auto solved=sample();
                require(solved.key=="Index" && solved.cleared==1,code);
                book.observe(solved.key,solved.solved);
                progress::Road road;
                book.road(road);
                require(road.stops.at(book.index.at(key)).done && count_if(road.stops.begin(),
                    road.stops.end(),[](auto& s){return s.done;})==1,code+" false clear");
                cell=0; guard[1]=0;
            }
            table[0]=table[2*layout->stride]=1;
            if(total==168) guard[0]=2;
            require(sample().key=="P001","oldest numbered puzzle");
            table[0]=2;
            if(total==168) guard[1]=1;
            require(sample().key=="P003","unseen puzzle must remain unknown");
            guard[0]=guard[1]=255;
            require(sample().key.empty(),"invalid guard");
            guard[0]=2; guard[1]=total==168;
            header[18]=1;
            require(sample().key.empty(),"wrong revision");
            header[18]=0; header[0]='?';
            require(sample().key.empty(),"wrong cartridge");
            header[0]=code[0]; table[0]=3;
            require(sample().key.empty() && puzzles::read(*layout,"").key.empty(),"invalid index");
            continue;
        }
        if (code=="BKIP" || code=="BKIE") {
            for (int v=0;v<3;v++) {
                spirit::Reader reader;
                reader.select(code,v);
                require(bool(reader.layout)==walk::supports(entry,v),"spirit revision");
            }
            status::Block flags(128);
            require(spirit::checkpoint(flags).empty(),"blank flags");
            for (auto i=std::rbegin(spirit::milestones);i!=std::rend(spirit::milestones);++i) {
                flags[i->bit/8] |= 1u<<(i->bit%8);
                require(spirit::checkpoint(flags)==i->name && book.index.count(i->name),i->name);
            }
            require(spirit::checkpoint(status::Block(128,255)).empty(),"bad flags");
            auto set=[](unsigned bit) {
                status::Block data(128);
                data.at(bit/8) |= 1u<<(bit%8);
                return data;
            };
            require(book.stages.size()==26,"stage rules");
            for (const auto& [key,stage]:book.stages) {
                require(book.index.count(key),key);
                auto evidence=[&](const status::Block& data) { return progress::observe(book.stages,key,data); };
                require(!evidence({}).skip && !evidence({}).done,"no save");
                if (stage.first>=0) require(evidence(set(stage.first)).skip==1,key);
                if (stage.second>=0) require(evidence(set(stage.second)).skip==2,key);
                if (stage.complete>=0) require(evidence(set(stage.complete)).done,key);
            }
            require(spirit::checkpoint(set(0x091)).empty() && spirit::checkpoint(set(0x057)).empty(),"orphan event");
            for (auto bad:{"abc|1|2|3","Forest map|-1|2|3","Forest map|1|2|1024",
                           "Forest map|3|2|1|","Forest map|1|2","Forest map|x|2|3"})
                require(walk::parse(bytes+"\n# progress "+bad+"\n",true).pages.empty(),"bad progress row");
            auto tower=set(0x091);
            tower[0]|=8;
            require(spirit::checkpoint(tower)=="First possession","tower checkpoint");
            auto ocean=set(0x057);
            ocean[1]|=128; ocean[2]|=3;
            require(spirit::checkpoint(ocean)=="Carben sign","sanctuary checkpoint");
            auto lost=set(0x02e);
            require(progress::observe(book.stages,"Forest map",lost).skip==1 &&
                    !progress::observe(book.stages,"Snow map",lost).skip,"stage isolation");
            auto remaining=[&]() {
                progress::Road road;
                return book.road(road);
            };
            book.observe("Forest map",lost);
            require(remaining()==1,"step hidden");
            book.move(0); require(remaining()==0,"manual shows all");
            book.resume(); require(remaining()==1,"follow stage");
            book.observe("",lost); require(book.flags.empty() && remaining()==0,"stale flags");
            auto manual=walk::parse(bytes,false);
            manual.observe("Forest map",lost);
            require(manual.flags.empty() && manual.current==-1,"unverified revision");
            continue;
        }
        if (code=="AZEE" || code=="AZEP") {
            auto reader=route::parse(readFile(dir/(code+"-0.track"),65536),code,0,book);
            require(reader.milestones() && !walk::supports(entry,1) && book.pages.size()==46,code);
            unsigned base=code=="AZEE" ? 0x020e9db8u : 0x020e9e18u;
            vector<unsigned> bits={0,33,2,32,34,41,3,4,44,5,35,7,6,36,8,37};
            vector<string> keys={"SW","Boom","Glass","NW","Cannon","Shovel","Bombs","Arm",
                                 "Bow","SE","Chu","Hook","NE","Hammer","Forge","finish"};
            require(reader.fields.size()==bits.size() && reader.events.size()==15,code);
            for (unsigned i=0;i<bits.size();++i) {
                auto f=reader.fields.at(i);
                require(f.address==base+bits[i]/8 && f.width==1 && f.offset==-1 &&
                        f.mask==(1u<<(bits[i]%8)),code+" saved item");
                if (i) {
                    auto e=reader.events.at(i-1);
                    require(e.field==i && e.bit==bits[i] && e.value==f.mask &&
                            book.stages.at(keys[i-1]).complete==int(bits[i]),code+" marker");
                }
            }
            for (unsigned pattern=0;pattern<32768;++pattern) {
                vector<unsigned> values={1};
                unsigned first=15;
                for (unsigned i=1;i<bits.size();++i) {
                    bool got=pattern & (1u<<(i-1));
                    if (!got && first==15) first=i-1;
                    values.push_back(got ? 1u<<(bits[i]%8) : 0);
                }
                require(reader.match(values)==keys[first],code+" out-of-order inventory");
                values[0]=0;
                require(reader.match(values).empty(),code+" no initial sword");
            }
            continue;
        }
        if (code=="ACVE" || code=="ACBE" || code=="YR9E") {
            auto reader=route::parse(readFile(dir/(code+"-0.track"),65536),code,0,book);
            require(reader.milestones() && !walk::supports(entry,1),"milestone reader");
            // Independent order from the reference boss tables. Skip The
            // Creature because a common enemy can set the same flag in PoR.
            vector<unsigned> order;
            if (code=="ACVE") order={1,2,3,4,5,6,8,7,9,10,12,11,13,15};
            if (code=="ACBE") order={1,2,4,7,5,6,13,16,14,8,10,11,15};
            if (code=="YR9E") order={1,2,3,4,5,6,7,8,9,10,11,13,12};
            require(reader.fields.size()==order.size()+2,"guard and boss fields");
            for (unsigned pattern=0;pattern<(1u<<order.size());++pattern) {
                vector<unsigned> values={2,0};
                string expected="finish";
                for (size_t i=0;i<order.size();++i) {
                    auto bit=order[i];
                    bool done=pattern & (1u<<i);
                    if (!done && expected=="finish") expected="B"+to_string(bit);
                    values.push_back(done ? 1u<<bit : 0);
                    require(reader.fields[i+2].mask==(1u<<bit),"wrong mask");
                }
                require(reader.match(values)==expected,"out-of-order victory");
                values[0]=1;
                require(reader.match(values)==(code=="YR9E"?expected:""),"loading or field scene");
                values[0]=2; values[1]=1;
                require(reader.match(values).empty(),"alternate mode");
            }
            for (unsigned bit:order) {
                auto key="B"+to_string(bit);
                status::Block flags(128);
                flags[bit/8]=1u<<(bit%8);
                book.observe(key,flags);
                progress::Road road;
                book.road(road);
                for (const auto& stop:book.index)
                    require(road.stops[stop.second].done==(stop.first==key),"independent boss marker");
            }
            continue;
        }
        if (code=="AMCE" || code=="AMCP") {
            auto data=readFile(dir/(code+"-0.track"),65536);
            auto reader=route::parse(data,code,0,book);
            require(reader && book.pages.size()==100 && book.index.size()==95,code);
            require(!route::parse(data,code,1,book) && !route::parse(data,"AMCJ",0,book),"region / revision");
            require(!route::parse(data+"page C20 1 * * * * 5 extra\n",code,0,book),"trailing data");
            for (unsigned course:{20,22,31,18,27,28,33,24,30,17,25,19,34,26,32,29,
                                 10,11,13,14,35,16,12,9,15,36,37,38,39,23,40,1})
                for (unsigned mode:{0,1,3})
                    require(reader.match({2,mode,course,0,0,0})=="C"+to_string(course),"race");
            for (unsigned r=1;r<=7;r++) for (unsigned c=1;c<=9;c++)
                require(reader.match({2,4,20,r,c,0})=="M"+to_string(r)+"-"+to_string(c),"mission");
            for (unsigned kind=1;kind<=6;++kind)
                require(reader.match({2,0,20,1,1,kind}).empty(),"non-playing scene");
            require(reader.match({1,0,20,0,0,0}).empty() && reader.match({2,4,20,1,0,0}).empty() &&
                    reader.match({2,2,20,1,1,0}).empty() && reader.match({2,0,255,1,1,0}).empty(),"stale setup");
            auto conflict=route::parse(data+"page C22 2 0 20 * * 0\n",code,0,book);
            require(conflict && conflict.match({2,0,20,1,1,0}).empty(),"conflict");
            continue;
        }
        require(checkedTracks.count(code+"-0") || !status::plan(code,0).empty() ||
            fs::exists(dir/(code+"-"+to_string(0)+".steps")),code+" missing reader");
        if (code=="A2DE") {
            set<string> reached;
            for (int world=0;world<8;world++) for (int node=1;node<=22;node++) {
                status::Sample v={{},{3,0},{uint8_t(node),0,0,0,uint8_t(world)},{1},status::Block(36)};
                auto label=offline::directions(code,status::stage(v)).at(0);
                if (book.index.count(label)) reached.insert(label);
            }
            require(reached.size()==80 && book.index.size()==82,"all 80 courses plus map and title");
        }
        if (code=="C2SE" || code=="C2SP") {
            bool eu=code=="C2SP";
            status::Sample v={{},status::Block(1248),status::Block(44),status::Block(4),{0,1},status::Block(4)};
            v[1][0]=v[1][2]=v[2][4]=1;
            for (int j=0;j<4;j++) {
                v[2][j]=((eu?0x022ac720u:0x022abde0u)+0x936c)>>(8*j);
                v[3][j]=(eu?0x021ba674u:0x021b9d34u)>>(8*j);
            }
            for (int i=1;i<=69;i++) {
                v[4][0]=i;
                auto name=status::explorers(v,eu).at(0).first;
                require(book.index.count(name),code+" "+name);
            }
        }
    }
    map<string,Pack> packs;
    size_t checks=0, rules=0, cases=0;
    for (auto& entry:fs::directory_iterator(dir)) {
        auto path=entry.path();
        if (path.extension()==".track")
            require(checkedTracks.count(path.stem().string()),"orphaned track");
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
    const auto& stars=packs.at("ASMP-0").rules;
    for (unsigned course:{6,7,8,10,12,13,14,16,18,19,21,22,24,27,28}) {
        set<int> mapped;
        for (unsigned star=1;star<=7;star++) {
            int n=offline::match(stars,{course,star,4});
            require(n>=0 && mapped.insert(n).second && stars[n].text[0].find(" / Star "+to_string(star))!=string::npos,"mission alignment");
        }
        require(offline::match(stars,{course,0,4})<0,"unselected mission");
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
