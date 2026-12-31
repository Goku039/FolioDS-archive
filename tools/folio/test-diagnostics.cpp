// Simulated sysfs and TF1. Never open the host's battery or save directories.
#include "folio_diagnostics.h"
#include <cassert>
#include <filesystem>
#include <iostream>
namespace fs=std::filesystem;
using namespace banana::diagnostics;
int main(int argc,char** argv) {
    assert(argc==2);
    string base=string(argv[1])+"/rgds-test",data=base+"/data/banana";
    assert(fs::create_directories(data));
    auto put=[&](string path,string text) {
        path=base+path;
        fs::create_directories(fs::path(path).parent_path());
        std::ofstream(path)<<text<<"\n";
    };
    assert(recorder.toggle(data,base).find("unavailable")!=string::npos);
    assert(!exists(data+"/logs"));
    string dir="/sys/class/power_supply/batt/";
    put(dir+"type","Battery"); put(dir+"capacity","65"); put(dir+"status","Discharging");
    put(dir+"current_avg","-720000"); put(dir+"voltage_avg","3910000");
    put(dir+"charge_now","2600000"); put(dir+"charge_full","4000000");
    put("/sys/class/power_supply/usb/online","1");
    put("/sys/class/backlight/top/brightness","60"); put("/sys/class/backlight/top/max_brightness","80");
    put("/proc/stat","cpu 10 0 10 80 0 0 0 0"); put("/proc/meminfo","MemAvailable: 542132 kB");
    put("/run/banana/game.pid","9281"); put("/sys/class/net/wlan0/carrier","1");
    put("/sys/class/net/wlan0/address","PRIVATE_MAC");
    put("/proc/mounts","/dev/mock /run/sd2 vfat ro,PRIVATE 0 0");
    put("/data/banana/accounts.conf","PRIVATE_USER");
    Sample a(base);
    assert(a.csv(nullptr).find(",65,3910000,-720000,2600000,4000000,1,discharging,75,,,1,1")!=string::npos);
    put("/proc/stat","cpu 25 0 15 140 0 0 0 0");
    put("/sys/class/power_supply/usb/online","0");
    Sample b(base);
    assert(b.csv(&a).find(",0,discharging,75,,25,1,0")!=string::npos);
    counts.draw(7); counts.draw(45);
    auto result=diagnose(data,base);
    assert(result.find("Check readings")!=string::npos);
    auto logs=data+"/logs/",file=logs+"folio-battery.csv";
    std::ifstream report(logs+"folio-report.txt");
    string text((std::istreambuf_iterator<char>(report)),{});
    for(auto key:{"wifi_link=up","TF2_mounted=1","available_KiB=542132","draws_over_33ms=1","battery_log=Off"})
        assert(text.find(key)!=string::npos);
    assert(text.find("PRIVATE")==string::npos && !exists(file));
    for(int i=0;i<8;++i) {
        assert(recorder.toggle(data,base).find("Logging once")==0);
        assert(recorder.toggle(data,base).find("Logging off")==0);
    }
    assert(line(file)+"\n"==Sample::header);
    std::ifstream csv(file);
    assert(std::count(std::istreambuf_iterator<char>(csv),{},'\n')==9);
    fs::resize_file(file,1024*1024);
    assert(!Logs(data).append(b.csv(&a)) && fs::file_size(file)==1024*1024);
    std::ofstream(file)<<Sample::header<<"incomplete";
    assert(!Logs(data).append(b.csv(&a)));
    fs::remove(file);
    fs::create_symlink(data+"/accounts.conf",file);
    assert(!Logs(data).append(a.csv(nullptr)) && line(data+"/accounts.conf")=="PRIVATE_USER");
    put(dir+"capacity","101");
    assert(Sample(base).power.percent==-1);
    std::cout<<"PASS diagnostics, privacy, missing sensors, cable, CPU, log toggles, cap, interruption and symlink\n";
}
