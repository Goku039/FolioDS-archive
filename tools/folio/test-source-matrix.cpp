// Feed reference metadata as emulator replies. Never consult the generated
// track for expected addresses, masks, widths, keys or field order.
#include "nds/route_reader.h"
#include <fstream>
#include <iostream>
using namespace banana::nds;

static std::string load(const char *path) {
    std::ifstream file(path);
    return {std::istreambuf_iterator<char>(file),{}};
}

int main(int argc,char **argv) {
    std::string code;
    unsigned rev,count,width;
    if (argc!=3 || !(std::cin>>code>>rev>>count>>width) || count>16 ||
        (width!=1 && width!=2 && width!=4)) return 1;
    auto book=walk::parse(load(argv[1]),true);
    auto reader=route::parse(load(argv[2]),code,rev,book);
    if (!reader || !book.suggestion || reader.fields.size()!=count) return 2;
    std::vector<unsigned> addr(count);
    for (unsigned i=0;i<count;++i) {
        if (!(std::cin>>addr[i]) || reader.plan().at(i+1).address!=addr[i] ||
            reader.plan().at(i+1).length!=width) return 3;
    }
    std::string key,game;
    unsigned line=0,version;
    std::set<std::string> reached;
    while (std::cin>>key>>game>>version) {
        std::ostringstream reply;
        reply<<"READ_CORE_MEMORY 23ffe0c"<<std::hex;
        for (unsigned char c:game) reply<<" "<<unsigned(c);
        for (unsigned j=0;j<14;++j) reply<<" 0";
        reply<<" "<<version<<"\n";
        for (auto address:addr) {
            unsigned value;
            if (!(std::cin>>value)) return 4;
            reply<<"READ_CORE_MEMORY "<<address;
            for (unsigned j=0;j<width;++j) reply<<" "<<((value>>(8*j))&255);
            reply<<"\n";
        }
        ++line;
        reader.sample(reply.str(),book);
        if (key=="-") {
            if (book.following() || book.current!=-1 || book.selected!=0) return 5;
        } else {
            if (!book.following() || book.index.at(key)!=book.selected) return 6;
            reached.insert(key);
            auto text=reply.str();
            reader.sample(text.substr(0,text.rfind(' ')),book);
            if (book.following() || book.current!=-1) return 7;
            reader.sample(text,book);
            if (!book.following() || book.index.at(key)!=book.selected) return 8;
        }
    }
    if (!std::cin.eof() || !line || reached.size()!=book.index.size()) return 9;
    std::cout<<line<<"\n";
}
