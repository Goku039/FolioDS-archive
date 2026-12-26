// Offline DS save tools. Only the list and report commands inspect multiple games.
// Control characters are excluded from the line-based menu protocol.
#include <algorithm>
#include <cerrno>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>
#include <fcntl.h>
#include <linux/input.h>
#include <openssl/sha.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/ioctl.h>
#include <sys/statvfs.h>
#include <unistd.h>

namespace fs = std::filesystem;
using std::string;
using Path = fs::path;
static Path root="/data", run="/run/banana";
static Path menu, vault, pins;
static const string formats[]={"dsv","sav"};
static void check(bool ok,const string& why) { if(!ok) throw std::runtime_error(why); }
static bool nameOK(const string& s) {
    return !s.empty() && s!="." && s!=".." && s.size()<=245 && s.find('/')==string::npos &&
        s.find_first_of("\t\r\n")==string::npos;
}
static string systemName(const string& ext){ return ext=="dsv"?"SuperDrastic":"BananaDS"; }
static Path live(const string& g,const string& ext) {
    return root/(ext=="dsv"?"drastic/backup":"saves/nds")/(g+"."+ext);
}
static string hashOf(const string& bytes) {
    unsigned char digest[32];
    check(SHA256(reinterpret_cast<const unsigned char*>(bytes.data()),bytes.size(),digest)!=nullptr,"Cannot check the save.");
    const char* hex="0123456789abcdef";
    string out;
    for(auto b:digest){out+=hex[b>>4];out+=hex[b&15];}
    return out;
}
static string readSave(const Path& path) {
    check(!fs::is_symlink(path) && fs::is_regular_file(path),"Save missing. Reopen Save Manager.");
    auto n=fs::file_size(path);
    check(n<=8388730,"Unexpected size. Keep a PC copy before attempting recovery.");
    std::ifstream f(path,std::ios::binary);
    string contents(n,0);
    check(bool(f.read(contents.data(),n)) && f.peek()==EOF && !f.bad(),"Save changed or TF1 cannot be read.");
    return contents;
}
static string raw(const string& bytes,const string& ext) {
    size_t n=bytes.size();
    check(n>=512,"That copy is too short. Choose another.");
    if(ext=="dsv" && bytes.compare(n-16,16,"|-DESMUME SAVE-|")==0){
        uint32_t padded,version;
        memcpy(&padded,bytes.data()+n-36,4);
        memcpy(&version,bytes.data()+n-20,4);
        check(!version && (padded==n-122 || padded==n-40),"Damaged DSV footer. Choose another copy.");
        n=padded;
    }
    check(n>=512 && n<=8388608 && !(n&(n-1)),"Invalid save size. Choose another copy.");
    const string data=bytes.substr(0,n);
    check(data.find_first_not_of(char(0))!=string::npos && data.find_first_not_of(char(255))!=string::npos,
          "Blank save. Choose another copy.");
    return data;
}
// Flush before replacing, then check the directory and the visible file. No
// device-wide sync is needed for menu listings or at every frame.
static void atomicFile(const Path& dest,const string& data) {
    Path dir=dest.parent_path();
    fs::create_directories(dir);
    check(!fs::is_symlink(dir) && !fs::is_symlink(dest),"Invalid destination.");
    string temp=(dir/".folio.XXXXXX").string();
    int fd=mkstemp(temp.data());
    check(fd>=0,"TF1 is full or read-only.");
    bool ok=write(fd,data.data(),data.size())==ssize_t(data.size()) && fsync(fd)==0;
    ok=close(fd)==0 && ok;
    if(!ok || rename(temp.c_str(),dest.c_str())!=0){
        unlink(temp.c_str());
        throw std::runtime_error("Write failed. Check TF1 and free space.");
    }
    int parent=open(dir.c_str(),O_DIRECTORY|O_RDONLY);
    bool flushed=parent>=0 && fsync(parent)==0;
    if(parent>=0) close(parent);
    check(flushed && readSave(dest)==data,"Cannot confirm the write. Stop and check TF1.");
}
static bool backupName(const string& file,const string& ext,bool pin){
    size_t start=pin?0:10;
    if(file.size()!=start+68 || file.substr(start+64)!="."+ext) return false;
    if(!pin && (file.find_first_not_of("0123456789")!=9 || file[9]!='.'))return false;
    return file.substr(start,64).find_first_not_of("0123456789abcdef")==string::npos;
}
static string dateOf(const Path& p) {
    struct stat st{};
    char out[48]={};
    if(stat(p.c_str(),&st)==0) strftime(out,sizeof out,"%Y-%m-%d %H:%M",localtime(&st.st_mtime));
    return out;
}
static void list() {
    std::map<string,string> games;
    for(auto ext:formats){
        for(auto dir:{live("a",ext).parent_path(),vault,pins}){
            if(!fs::is_directory(dir))continue;
            for(auto& entry:fs::directory_iterator(dir)){
                auto p=entry.path();
                if(p.extension()!="."+ext || !nameOK(p.stem().string()) || entry.is_symlink())continue;
                bool active=dir!=vault && dir!=pins;
                if(active?!entry.is_regular_file():!entry.is_directory())continue;
                string& info=games[p.stem().string()];
                if(active)info+=systemName(ext)+" "+(entry.file_size()<1024?std::to_string(entry.file_size())+" B, ":std::to_string(entry.file_size()/1024)+" KiB, ")+dateOf(p)+". ";
            }
        }
    }
    for(auto& [g,detail]:games){
        auto row=[&](const string& label,const string& action,const string& arg){
            std::cout<<"ds\t"<<g<<"\t"<<label<<"\t"<<action<<"\t"<<arg<<"\n";
        };
        string tag=fs::exists(menu/"folio-pending"/g)?"Interrupted":detail.empty()?"Backups":"DS";
        row(detail.empty()?"No current save. Select a backup.":detail,"info",tag);
        row("Check save integrity","check","all");
        if(!detail.empty()) row("Create protected backup","protect","all");
        for(auto ext:formats){
            Path p=live(g,ext);
            if(!fs::is_regular_file(p))continue;
            row("Keep "+systemName(ext)+" for both","choose",ext);
            row("Export "+systemName(ext)+" to TF1","export",ext);
        }
        if(fs::exists(root/"drastic/savestates"/(g+".resume.dss")) || fs::exists(root/"states/nds"/(g+".resume.mst")))
            row("Set aside Quick Resume states","resume","all");
        for(bool pin:{true,false})for(auto ext:formats){
            Path dir=(pin?pins:vault)/(g+"."+ext);
            if(!fs::is_directory(dir) || fs::is_symlink(dir)) continue;
            std::vector<Path> files;
            for(auto& e:fs::directory_iterator(dir))
                if(!e.is_symlink() && e.is_regular_file() && backupName(e.path().filename(),ext,pin)) files.push_back(e.path());
            std::sort(files.rbegin(),files.rend());
            for(auto& f:files){
                string name=f.filename();
                string id=pin?"Protected "+name.substr(0,6):"#"+std::to_string(std::stoi(name.substr(0,9)));
                row("Restore "+ext+" "+id+"  "+dateOf(f),pin?"pinned":"restore",name);
            }
        }
    }
    std::cout<<"end\n";
}
static bool chord(){
    for(int i=0;i<64;i++){
        int fd=open(("/dev/input/event"+std::to_string(i)).c_str(),O_RDONLY|O_NONBLOCK|O_CLOEXEC);
        if(fd<0)continue;
        unsigned char keys[KEY_MAX/8+1]={};
        auto down=[&](int k){return keys[k/8]&(1<<(k%8));};
        bool both=ioctl(fd,EVIOCGKEY(sizeof keys),keys)>=0 && down(BTN_START) && down(BTN_SELECT);
        close(fd);
        if(both)return true;
    }
    return false;
}
static void protect(const string& game){
    for(auto ext:formats){
        Path p=live(game,ext);
        if(!fs::exists(p))continue;
        auto bytes=readSave(p);
        Path dest=pins/(game+"."+ext)/(hashOf(bytes)+"."+ext);
        if(!fs::exists(dest))atomicFile(dest,bytes);
        check(readSave(dest)==bytes,"Protected copy damaged. Check TF1.");
    }
}
static void perform(const string& g,const string& op,const string& arg){
    check(nameOK(g)&&nameOK(arg),"Invalid selection.");
    if(op=="check" || op=="protect"){
        string first;
        for(auto ext:formats){
            if(!fs::exists(live(g,ext)))continue;
            auto data=raw(readSave(live(g,ext)),ext);
            if(!first.empty() && data!=first && op=="check"){
                std::cout<<"Both formats look valid but differ. Check progress before choosing one.\n";return;
            }
            first=data;
        }
        check(!first.empty(),"No current save. Choose a backup.");
        if(op=="protect")protect(g);
        std::cout<<(op=="protect"?"Protected on TF1. This copy never rotates.":"Current save format looks valid. Verify progress in game.")<<"\n";
        return;
    }
    if(op=="resume"){
        for(auto state:{root/"drastic/savestates"/(g+".resume.dss"),root/"states/nds"/(g+".resume.mst")}){
            if(!fs::exists(state))continue;
            Path dest=menu/"folio-resume"/state.filename();
            fs::create_directories(dest.parent_path());
            for(unsigned i=1;fs::exists(dest);++i)dest=menu/"folio-resume"/(std::to_string(i)+"-"+state.filename().string());
            fs::rename(state,dest);
        }
        sync();
        std::cout<<"Moved Quick Resume to banana/folio-resume. Manual slots unchanged.\n";
        return;
    }
    bool current=op=="choose"||op=="export",pin=op=="pinned";
    check(current||pin||op=="restore","Invalid action.");
    string ext=current?arg:arg.substr(arg.size()-3);
    check((ext=="dsv"||ext=="sav") && (current||backupName(arg,ext,pin)),"Invalid selection.");
    Path src=current?live(g,ext):(pin?pins:vault)/(g+"."+ext)/arg;
    string bytes=readSave(src);
    if(!current)check(hashOf(bytes)==arg.substr(pin?0:10,64),"Backup checksum failed. Choose a different copy.");
    string payload=raw(bytes,ext);
    if(op=="export"){
        Path dest=menu/"folio-exports"/hashOf(bytes)/(g+"."+ext);
        atomicFile(dest,bytes);
        std::cout<<"Copy ready in banana/folio-exports on TF1.\n";return;
    }
    // The marker blocks launch and sync across power loss. A retry from a
    // protected copy completes the operation even after a partial replacement.
    protect(g);
    Path pending=menu/"folio-pending"/g;
    atomicFile(pending,hashOf(bytes)+"\n");
    fs::remove(root/"drastic/savestates"/(g+".resume.dss"));
    fs::remove(root/"states/nds"/(g+".resume.mst"));
    fs::remove(menu/"nds-saves"/(g+".played"));
    fs::remove(menu/"nds-saves"/(g+".md5"));
    sync();
    atomicFile(live(g,"dsv"),ext=="dsv"?bytes:payload);
    atomicFile(live(g,"sav"),payload);
    sync();
    fs::remove(pending);
    sync();
    std::cout<<"Both saves updated. Prior files protected. Start with Continue.\n";
}
int main(int argc,char** argv) try {
    if(argc==2 && string(argv[1])=="chord")return chord()?0:1;
#ifdef FOLIO_FIXTURE
    root=getenv("BANANA_ROOT");run=getenv("BANANA_RUN");
    check(root!="/data" && root.is_absolute(),"Use a test directory.");
#else
    check(fs::exists(run/"data-ready") && !fs::exists(run/"data-failed"),"TF1 unavailable. Stop and check the card.");
    std::ifstream disk(run/"disk"),mounts("/proc/mounts");
    string diskName,dev,dir,type,opts,rest;
    disk>>diskName;
    bool ok=false;
    while(mounts>>dev>>dir>>type>>opts && std::getline(mounts,rest))
        if(dev==diskName+"p4" && dir=="/data" && opts.find("rw,")==0)ok=true;
    check(ok,"TF1 unavailable or read-only.");
#endif
    menu=root/"banana";vault=menu/"folio-backups";pins=menu/"folio-protected";
    struct statvfs st{};
    check(statvfs(root.c_str(),&st)==0,"Cannot read TF1.");
    auto free=uint64_t(st.f_bavail)*st.f_frsize/1048576;
    if(argc==2 && (string(argv[1])=="health" || string(argv[1])=="report")){
        string detail="TF1 "+std::to_string(free)+" MiB free. ";
        detail+=fs::exists(run/"bananad-ready")?"Controls ready. ":"Control service missing. ";
        detail+=fs::exists(run/"sd2-write")?"TF2 writes allowed.":"TF2 protected.";
        if(string(argv[1])=="report"){
            string slot,version,mode="TF2 absent";
            std::ifstream(run/"slot")>>slot;
            std::ifstream("/etc/banana/version")>>version;
            std::ifstream table("/proc/mounts");
            string device,path,fsType,flags,line;
            while(table>>device>>path>>fsType>>flags && std::getline(table,line))
                if(path=="/run/sd2")mode="TF2 mounted "+fsType+" "+flags.substr(0,2);
            atomicFile(menu/"logs/folio-health.txt","Folio DS "+version+" slot "+slot+"\n"+detail+"\n"+mode+"\n");
            std::cout<<"Saved banana/logs/folio-health.txt on TF1.\n";
        }else std::cout<<detail<<"\n";
        return 0;
    }
    // Match BananaOS server sync lock order before accessing local files.
    int shared=open((run/"save.lock").c_str(),O_CREAT|O_RDWR,0600);
    check(shared>=0 && flock(shared,LOCK_EX|LOCK_NB)==0,"Sync in progress. Reopen Save Manager.");
    int fd=open((run/"folio-manager.lock").c_str(),O_CREAT|O_RDWR,0600);
    check(fd>=0 && flock(fd,LOCK_EX|LOCK_NB)==0,"Save operation busy. Try again.");
    if(argc==2 && string(argv[1])=="saves"){list();return 0;}
    check(argc==4,"Invalid request.");
    check(free>=128 || string(argv[2])=="check","Free at least 128 MiB on TF1.");
    perform(argv[1],argv[2],argv[3]);
    return 0;
} catch(const std::runtime_error& e){
    std::cout<<(dynamic_cast<const fs::filesystem_error*>(&e)?"Storage error. Check TF1 and retry the restore.":e.what())<<"\n";
    return 1;
}
