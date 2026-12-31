#pragma once
// Local only. No account data, game/file names, network identifiers or wall time.
#include "folio_battery.h"
#include <atomic>
#include <cstring>
#include <vector>
#include <cstdint>
#include <system_error>
#include <chrono>
#include <condition_variable>
#include <dirent.h>
#include <fcntl.h>
#include <fstream>
#include <mutex>
#include <sstream>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <thread>
#include <unistd.h>

namespace banana::diagnostics {
using std::string;
inline string line(const string& path) {
    string value;
    std::getline(std::ifstream(path),value);
    return value;
}
inline bool exists(const string& path) { return access(path.c_str(),F_OK)==0; }
inline std::vector<string> children(const string& path) {
    std::vector<string> out;
    if (auto dir=opendir(path.c_str())) {
        while (auto entry=readdir(dir)) if (entry->d_name[0]!='.') out.push_back(path+"/"+entry->d_name);
        closedir(dir);
    }
    std::sort(out.begin(),out.end());
    return out;
}
inline long seconds(clockid_t clock) {
    timespec t{};
    clock_gettime(clock,&t);
    return t.tv_sec;
}
inline long freeMiB(const string& data) {
    struct statvfs st{};
    return statvfs(data.c_str(),&st)==0 ? long(uint64_t(st.f_bavail)*st.f_frsize/1048576) : -1;
}
struct Sample {
    folio::Power power;
    long boot=seconds(CLOCK_BOOTTIME),awake=seconds(CLOCK_MONOTONIC);
    long long busy=0,total=0;
    int light[2]={-1,-1},cable=-1;
    bool playing=false;
    explicit Sample(const string& base) {
        for (const auto& path: children(base+"/sys/class/power_supply")) {
            auto get=[&](const char* name){return line(path+"/"+name);};
            if (get("type")=="Battery") {
                if (power.percent<0) power=folio::readBattery(get);
            } else cable=std::max(cable,folio::reading(get("online"),0,1));
        }
        int i=0;
        for (auto& path:children(base+"/sys/class/backlight")) {
            int max=folio::reading(line(path+"/max_brightness"),1,1000000);
            int v=folio::reading(line(path+"/brightness"),0,max);
            if (v>=0) light[i++]=100*v/max;
            if (i==2) break;
        }
        playing=exists(base+"/run/banana/game.pid");
        std::istringstream in(line(base+"/proc/stat"));
        string cpu;
        if (in>>cpu && cpu=="cpu") {
            for (int k=0;k<8;++k) {
                long long ticks;
                if (!(in>>ticks) || ticks<0 || ticks>INT64_MAX/16) { busy=total=0; break; }
                total+=ticks;
                if (k!=3 && k!=4) busy+=ticks;
            }
        }
    }
    static constexpr auto header="boot_s,awake_s,percent,voltage_uv,current_ua,charge_uah,full_uah,cable,status,light1_pct,light2_pct,cpu_pct,game,start\n";
    string csv(const Sample* prev) const {
        long long dt=prev?total-prev->total:0, work=prev?busy-prev->busy:0;
        int load=dt>0 && work>=0 && work<=dt ? int(100.0*work/dt) : -1;
        auto opt=[](int n,int missing=-1){return n==missing ? string() : std::to_string(n);};
        auto& p=power;
        std::ostringstream s;
        s<<boot<<','<<awake<<','<<opt(p.percent)<<','<<opt(p.voltage)<<','<<opt(p.current,folio::Power::unknown)
         <<','<<opt(p.charge)<<','<<opt(p.capacity)<<','<<opt(cable)<<','
         <<(p.full?"full":p.charging?"charging":p.discharging?"discharging":"unknown")<<','
         <<opt(light[0])<<','<<opt(light[1])<<','<<opt(load)<<','<<playing<<','<<(!prev)<<'\n';
        return s.str();
    }
};

// Keep file operations inside the logs directory, even on an imported card.
struct Logs {
    int fd=-1;
    explicit Logs(const string& data) {
        int parent=open(data.c_str(),O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        if(parent<0) return;
        if(mkdirat(parent,"logs",0700)==0 || errno==EEXIST)
            fd=openat(parent,"logs",O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        close(parent);
    }
    ~Logs(){if(fd>=0) close(fd);}
    Logs(const Logs&)=delete;
    bool report(const string& text) {
        const char* tmp=".folio-report.tmp";
        int f=openat(fd,tmp,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
        if(f<0) return false;
        bool ok=write(f,text.data(),text.size())==ssize_t(text.size()) && fsync(f)==0;
        ok=close(f)==0 && ok && renameat(fd,tmp,fd,"folio-report.txt")==0;
        if(!ok) unlinkat(fd,tmp,0);
        return ok && fsync(fd)==0;
    }
    bool append(string row) {
        int f=openat(fd,"folio-battery.csv",O_RDWR|O_APPEND|O_CREAT|O_NONBLOCK|O_NOFOLLOW|O_CLOEXEC,0600);
        if(f<0) return false;
        struct stat st{};
        bool ok=fstat(f,&st)==0 && S_ISREG(st.st_mode) && st.st_nlink==1;
        char head[128]{},last=0;
        auto n=ssize_t(strlen(Sample::header));
        if(!st.st_size) row=Sample::header+row;
        else ok=ok && pread(f,head,n,0)==n && string(head)==Sample::header &&
                 pread(f,&last,1,st.st_size-1)==1 && last=='\n';
        ok=ok && st.st_size+row.size()<=1024*1024 &&
            write(f,row.data(),row.size())==ssize_t(row.size()) && fdatasync(f)==0;
        return close(f)==0 && ok;
    }
};

class Recorder {
    std::mutex lock;
    std::condition_variable cv;
    std::thread worker;
    std::atomic<bool> active{false},failed{false};
    static bool record(const string& data,const Sample& s,const Sample* prev) {
        return s.power.percent>=0 && freeMiB(data)>=32 && Logs(data).append(s.csv(prev));
    }
public:
    ~Recorder(){ stop(); }
    void stop() {
        { std::lock_guard<std::mutex> guard(lock); active=false; }
        cv.notify_all();
        if(worker.joinable()) worker.join();
    }
    const char* state() const { return active?"On":failed?"Stopped":"Off"; }
    string toggle(const string& data,const string& base="") {
        bool was=active;
        stop();
        failed=false;
        if(was) return "Logging off. Keep banana/logs/folio-battery.csv on TF1 for review.";
        Sample first(base);
        if(first.power.percent<0) return "Battery gauge unavailable. Logging off.";
        if(!record(data,first,nullptr)) return "Logging off. Check space on TF1 or move the old CSV to your PC.";
        active=true;
        try {
            worker=std::thread([this,data,base,first]() mutable {
                std::unique_lock<std::mutex> guard(lock);
                while(!cv.wait_for(guard,std::chrono::minutes(1),[this]{return !active;})) {
                    Sample next(base);
                    if(!record(data,next,&first)) { failed=true; active=false; break; }
                    first=next;
                }
            });
        } catch(const std::system_error&) {
            active=false;
            return "One sample saved. Cannot start logging.";
        }
        return "Logging once a minute to banana/logs/folio-battery.csv on TF1. Select again to stop.";
    }
};
inline Recorder recorder;
// Updated and read on the main launcher thread, including when recording is off.
struct Counters {
    uint64_t frames=0,slow=0,sessions=0,abnormal=0;
    double peak=0;
    void draw(double ms){ ++frames; if(ms>33.33) ++slow; peak=std::max(peak,ms); }
};
inline Counters counts;
inline string diagnose(const string& data,const string& base="") {
    auto space=freeMiB(data);
    if(space<32) return "Report not saved. Check TF1 and free at least 32 MiB.";
    Sample sample(base);
    int wifi=-1,outputs=0,panels=0;
    for(auto& dev:children(base+"/sys/class/net"))
        if(exists(dev+"/wireless") || dev.find("/wlan")!=string::npos)
            wifi=std::max(wifi,folio::reading(line(dev+"/carrier"),0,1));
    for(auto& dev:children(base+"/sys/class/sound"))
        if(dev.find("/pcmC")!=string::npos && dev.back()=='p') ++outputs;
    for(auto& dev:children(base+"/sys/class/drm"))
        if(line(dev+"/status")=="connected") ++panels;
    long avail=-1;
    std::ifstream mem(base+"/proc/meminfo");
    string key;
    while(mem>>key) {
        if(key=="MemAvailable:"){mem>>avail;break;}
        mem.ignore(4096,'\n');
    }
    bool sd2=false;
    std::ifstream mounts(base+"/proc/mounts");
    for(string row;std::getline(mounts,row);) if(row.find(" /run/sd2 ")!=string::npos) sd2=true;
    bool controls=exists(base+"/run/banana/bananad-ready");
    bool bd=access((base+"/usr/bin/bananads").c_str(),X_OK)==0;
    bool sd=access((base+"/usr/share/drastic/drastic").c_str(),X_OK)==0 &&
        access((base+"/usr/lib/superdrastic/libsuperdrastic.so").c_str(),R_OK)==0;
    std::ostringstream out;
    out<<"Folio DS | RG DS Plus | local diagnostics\n"
       <<"TF1_free_MiB="<<space<<" TF2_mounted="<<sd2<<" controls_ready="<<controls
       <<" wifi_link="<<(wifi<0?"unknown":wifi?"up":"down")<<" playback_devices="<<outputs
       <<" connected_displays="<<panels<<" available_KiB="<<avail<<"\n"
       <<"BananaDS_installed="<<bd<<" SuperDrastic_installed="<<sd
       <<" DS_sessions="<<counts.sessions<<" abnormal_exits="<<counts.abnormal<<"\n"
       <<"launcher_draws="<<counts.frames<<" draws_over_33ms="<<counts.slow<<" max_draw_ms="<<counts.peak<<"\n"
       <<"battery_log="<<recorder.state()<<"\n"<<Sample::header<<sample.csv(nullptr);
    if(!Logs(data).report(out.str())) return "Report not saved. Check TF1 storage.";
    bool missing=!bd || !sd || !controls || !outputs || panels<2 || avail<0 || sample.power.percent<0 || counts.abnormal;
    return string(missing?"Check readings. ":"Checks recorded. ")+"See banana/logs/folio-report.txt on TF1.";
}
}
