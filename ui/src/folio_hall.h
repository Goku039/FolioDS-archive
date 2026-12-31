#pragma once
#include "expr.h"
#include <fstream>
#include <sstream>
#include <map>
#include <algorithm>
#include <vector>

namespace banana::folio {
// The service publishes display data only. No trigger expressions, tokens or
// account files pass through a theme. Always intersect with the visible shelf.
struct Hall {
    struct Record {
        std::string hash, state;
        int earned=0, count=0, points=0, total=0, pending=0;
    };
    struct Badge { std::string title, description, status, icon; int points=0; };
    struct Game { std::string id,title,cart; Record info; };
    std::vector<Game> games;
    std::vector<Badge> badges;
    int game=0, pos=0, filter=0;
    bool detail=false;
    std::string message;
    double nextRead=0;
    static std::string root() {
        auto run=getenv("BANANA_RUN");
        return std::string(run?run:"/run/banana")+"/hall/";
    }
    int size() const { return int(detail?badges.size():games.size()); }
    int index() const { return detail?pos:game; }
    void list() {
        badges.clear();
        if (!detail || games.empty()) return;
        auto& id=games[game].info.hash;
        if (id.size()!=32 || id.find_first_not_of("0123456789abcdef")!=std::string::npos) return;
        std::ifstream in(root()+id);
        std::string line;
        while (badges.size()<4096 && std::getline(in,line)) {
            std::istringstream row(line);
            Badge b;
            if (!(row>>b.points>>b.status) || row.get()!='\t' ||
                !std::getline(row,b.icon,'\t') || !std::getline(row,b.title,'\t') ||
                !std::getline(row,b.description)) continue;
            if (filter==1 && b.status=="Locked") continue;
            if (filter==2 && b.status!="Locked") continue;
            if ((b.icon.find("/data/superdrastic/badges/")!=0 &&
                 b.icon.find("/data/bananads/ra-badges/")!=0) || b.icon.find("..")!=std::string::npos)
                b.icon.clear();
            badges.push_back(b);
        }
        pos=std::min(pos,std::max(0,int(badges.size())-1));
    }
    template<class Shelf> void load(const Shelf& shelf,const std::string& dir) {
        std::string last=games.empty()?"":games[game].id;
        std::string user,line;
        std::ifstream account(dir+"/accounts.conf");
        while (std::getline(account,line)) if (line.find("ra_user=")==0) { user=line.substr(8); break; }
        message=user.empty()?"Sign in to RetroAchievements in Settings.":"Waiting for the offline cache.";
        std::map<std::string,Record> summaries;
        std::ifstream in(root()+"index");
        if (!user.empty() && std::getline(in,line) && line==user && std::getline(in,line)) {
            message=line;
            while (std::getline(in,line)) {
                std::istringstream row(line);
                Record r;
                std::string id;
                if (row>>r.hash>>r.state>>r.earned>>r.count>>r.points>>r.total>>r.pending &&
                    row.get()=='\t' && std::getline(row,id)) summaries[id]=r;
            }
        }
        games.clear(); game=0;
        for (auto& g:shelf) {
            if (g.id==last) game=int(games.size());
            games.push_back({g.id,g.title,g.cart,summaries[g.id]});
        }
        if (games.empty() || games[game].id!=last || !games[game].info.count) detail=false;
        list();
    }
    bool move(const std::string& key) {
        if (key=="back") {
            if (!detail) return false;
            detail=false; badges.clear(); return true;
        }
        if (key=="x" && detail) { filter=(filter+1)%3; pos=0; list(); return true; }
        if (!size()) return true;
        int& cur=detail?pos:game;
        bool tap=key.size()==1 && key[0]>='0' && key[0]<'4';
        if (tap) {
            int target=cur/4*4+key[0]-'0';
            if (target>=size()) return true;
            cur=target;
        }
        if (!detail && (tap || key=="open") && games[game].info.count) {
            detail=true; filter=pos=0; list();
        } else {
            int delta=key=="up"?-1:key=="down"?1:key=="left"||key=="prev"?-4:key=="right"||key=="next"?4:0;
            cur=std::clamp(cur+delta,0,size()-1);
        }
        return true;
    }
    static std::string score(const Record& r) {
        if (r.count) return std::to_string(r.earned)+" / "+std::to_string(r.count);
        if (r.state=="none") return "No set";
        if (r.state=="unsupported") return "Unsupported";
        return "Waiting";
    }
    bool read(const std::string& k,EV& out) const {
        auto g=games.empty()?nullptr:&games[game];
        auto b=detail && size()?&badges[pos]:nullptr;
        Record r=g?g->info:Record{};
        if (k=="detail") out=EV(detail);
        else if (k=="index") out=EV(index()%4);
        else if (k=="pages") out=EV(std::to_string(index()/4+1)+" / "+std::to_string(std::max(1,(size()+3)/4)));
        else if (k=="empty") out=EV(!size());
        else if (k=="title") out=EV(g?g->title:"No games");
        else if (k=="cart") out=EV(g?g->cart:"");
        else if (k=="progress") out=EV(r.count?double(r.earned)/r.count:0.);
        else if (k=="count") out=EV(r.count?score(r)+" unlocked":g?score(r):"");
        else if (k=="hint") out=EV(!g?"Add DS games to your library.":r.count?"Select a game to view its achievements.":
            r.state=="none"?"No achievements for this version.":r.state=="unsupported"?"Could not identify this cartridge.":
            "Achievements are not cached yet.");
        else if (k=="points") out=EV(r.count?std::to_string(r.points)+" / "+std::to_string(r.total)+" points":"");
        else if (k=="status") out=EV(r.pending?std::to_string(r.pending)+" pending sync":message);
        else if (k=="filter") out=EV(filter==1?"Earned":filter==2?"Locked":"All");
        else if (k=="badge") out=EV(b?b->title:"");
        else if (k=="description") out=EV(b?b->description:"");
        else if (k.size()==2 && k[0]>='0' && k[0]<'4') {
            int i=index()/4*4+k[0]-'0';
            if (i>=size()) out=EV("");
            else if (k[1]=='n') out=EV(detail?badges[i].title:games[i].title);
            else if (k[1]=='s') out=EV(detail?badges[i].status:score(games[i].info));
            else if (k[1]=='p') out=EV(detail?std::to_string(badges[i].points)+" pts":"");
            else if (k[1]=='i') out=EV(detail?badges[i].icon:games[i].cart);
            else return false;
        } else return false;
        return true;
    }
};
}
