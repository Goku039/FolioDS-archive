// QA only. Feed the same ranges and replies as the running Companion.
#include "nds/route_reader.h"
#include <fstream>
#include <iostream>
using namespace banana::nds;

static std::string load(const char *path) {
    std::ifstream f(path);
    return {std::istreambuf_iterator<char>(f),{}};
}

int main(int argc,char** argv) {
    unsigned revision;
    if (argc!=5 || !offline::number(argv[2],revision)) return 1;
    auto book=walk::parse(load(argv[3]),true);
    auto reader=route::parse(load(argv[4]),argv[1],revision,book);
    if (!reader) return 2;
    std::vector<unsigned char> ram(4u<<20);
    std::string expected;
    int total=0;
    while (std::getline(std::cin,expected)) {
        if (!std::cin.read(reinterpret_cast<char*>(ram.data()),ram.size())) return 3;
        for (int poll=0;poll<2;++poll) {
            std::ostringstream reply;
            for (auto range:reader.plan()) {
                if (!route::Reader::ram(range.address,range.length)) return 4;
                reply<<"READ_CORE_MEMORY "<<std::hex<<range.address;
                for (unsigned i=0;i<range.length;i++)
                    reply<<" "<<unsigned(ram[range.address-0x02000000+i]);
                reply<<"\n";
            }
            reader.sample(reply.str(),book);
            std::string shown="-";
            if (book.following()) {
                progress::Road road;
                auto skip=book.road(road);
                const auto& page=book.pages.at(book.selected);
                shown=page[0]+"\t"+page.at(1+skip)+"\t"+(road.stops.at(book.selected).done?"1":"0");
            }
            if ((poll || shown!="-") && shown!=expected) return 5;
        }
        ++total;
    }
    return total && std::cin.eof() ? 0 : 6;
}
