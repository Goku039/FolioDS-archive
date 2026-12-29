// Read-only firmware routes. Only DS main RAM, with at most one checked
// indirection. Never use a value read from a game as a host pointer.
#pragma once
#include "walkthrough.h"
#include <set>

namespace banana::nds::route {
using status::Plan;
using status::Block;
struct Field {
    unsigned address, width, mask;
    int offset; // -1 for direct reads
};
struct Event { unsigned bit, field, value; };
struct Case {
    std::string key;
    std::vector<std::pair<unsigned,unsigned>> tests;
};
struct Reader {
    std::string code;
    unsigned rev=0;
    std::vector<Field> fields;
    std::vector<Event> events;
    std::vector<Case> cases;
    std::vector<unsigned> targets;
    static bool ram(unsigned addr,unsigned len) {
        return addr>=0x02000000 && addr<=0x02400000-len;
    }
    explicit operator bool() const { return !cases.empty(); }

    Plan plan() const {
        if (!*this) return {};
        Plan out={{0x023ffe0c,19}};
        for (auto f:fields) out.push_back({f.address,f.offset<0 ? f.width : 4u});
        for (size_t i=0;i<targets.size();++i)
            if (targets[i]) out.push_back({targets[i],fields[i].width});
        return out;
    }
    bool milestones() const { return !events.empty() && !cases.empty() && cases.back().key=="finish"; }
    void reset() { targets.clear(); }

    std::string match(const std::vector<unsigned>& values) const {
        std::string key;
        for (auto& row:cases) {
            bool ok=true;
            for (auto [i,v]:row.tests) if (values[i]!=v) { ok=false; break; }
            if (!ok) continue;
            if (!key.empty() && key!=row.key) return {};
            key=row.key;
        }
        return key;
    }

    // A changed pointer invalidates the previous request, even when the old
    // bytes look like a real stage. Reacquire on the next frame.
    void sample(const std::string& reply,walk::Book& book) {
        auto data=status::readSample(plan(),code,rev,reply);
        if (data.empty()) { reset(); book.observe(""); return; }
        std::vector<unsigned> next(fields.size());
        for (size_t i=0;i<fields.size();++i) {
            auto f=fields[i];
            if (f.offset<0) continue;
            unsigned addr=status::word(data[i+1]);
            if (addr%4 || !ram(addr,unsigned(f.offset)+f.width)) {
                reset(); book.observe(""); return;
            }
            next[i]=addr+f.offset;
        }
        if (next!=targets && std::any_of(next.begin(),next.end(),[](unsigned n){return n!=0;})) {
            targets=std::move(next); book.observe(""); return;
        }
        size_t tail=fields.size()+1;
        std::vector<unsigned> values;
        for (size_t i=0;i<fields.size();++i) {
            auto f=fields[i];
            const auto& b=data[f.offset<0 ? i+1 : tail++];
            unsigned v=0;
            for (unsigned j=0;j<f.width;j++) v|=unsigned(b[j])<<(8*j);
            values.push_back(v&f.mask);
        }
        Block flags(events.empty()?0:128);
        for (auto e:events)
            if (values[e.field]==e.value) flags[e.bit/8]|=1u<<(e.bit%8);
        book.observe(match(values),flags);
    }
};

inline Reader parse(const std::string& bytes,const std::string& code,unsigned rev,const walk::Book& book) {
    if (bytes.empty() || bytes.size()>65536 || code.size()!=4 || rev>255) return {};
    std::istringstream input(bytes);
    Reader out;
    std::string line;
    std::set<std::string> keys;
    while (std::getline(input,line)) {
        if (line.empty() || line[0]=='#') continue;
        std::istringstream row(line);
        std::string op,extra;
        if (!(row>>op)) return {};
        if (out.code.empty()) {
            if (op!="game" || !(row>>out.code>>out.rev) || out.code!=code || out.rev!=rev) return {};
        } else if (op=="field") {
            Field f{};
            if (!out.cases.empty() || !out.events.empty() || out.fields.size()>=16 ||
                !(row>>std::hex>>f.address>>std::dec>>f.offset>>f.width>>f.mask) ||
                (f.width!=1 && f.width!=2 && f.width!=4) || !f.mask ||
                (f.width<4 && f.mask>=(1u<<(8*f.width))) || f.offset< -1 || f.offset>255 ||
                !Reader::ram(f.address,f.offset<0 ? f.width : 4u) ||
                (f.offset>=0 && f.address%4)) return {};
            out.fields.push_back(f);
        } else if (op=="event") {
            Event e{};
            if (out.events.size()>=1024 || !(row>>e.bit>>e.field>>e.value) || e.bit>=1024 ||
                e.field>=out.fields.size() || (e.value&~out.fields[e.field].mask)) return {};
            out.events.push_back(e);
        } else if (op=="page") {
            Case c;
            if (out.cases.size()>=2048 || !(row>>c.key) || !book.index.count(c.key)) return {};
            for (unsigned i=0;i<out.fields.size();++i) {
                std::string token;
                if (!(row>>token)) return {};
                if (token=="*") continue;
                unsigned v;
                if (!offline::number(token,v) || (v&~out.fields[i].mask)) return {};
                c.tests.emplace_back(i,v);
            }
            if (c.tests.empty()) return {};
            keys.insert(c.key);
            out.cases.push_back(std::move(c));
        } else return {};
        if (row>>extra) return {};
    }
    if (keys.size()!=book.index.size() || keys.empty()) return {};
    return out;
}
}
