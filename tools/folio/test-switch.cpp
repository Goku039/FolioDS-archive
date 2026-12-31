// Disposable files only. The emulator controls slot zero, never the history.
#include "folio_review.h"
#include "folio_switch.h"
#include "folio-switch.h"
#include <cassert>
#include <filesystem>
#include <fstream>
#include <iostream>

int main(int argc,char** argv) {
	using namespace banana::folio;
	assert(argc==2);
	std::string root=std::string(argv[1])+"/review";
	auto data=root+"/banana";
	for (auto folder:{"/banana","/states/nds","/drastic/savestates"})
		std::filesystem::create_directories(root+folder);
	FolioButton button{};
	fs_press(&button,1);
	assert(fs_release(&button,80,79,0)==FS_NONE);
	assert(fs_tick(&button,304)==FS_NONE && fs_tick(&button,305)==FS_MENU);
	assert(fs_tick(&button,999)==FS_NONE);
	fs_press(&button,1000); fs_release(&button,1040,40,0);
	fs_press(&button,1120);
	assert(fs_release(&button,1170,50,0)==FS_PREVIOUS && fs_tick(&button,1700)==FS_NONE);
	fs_press(&button,2000);
	assert(fs_release(&button,2500,500,0)==FS_BROWSE);
	assert(fs_tick(&button,2800)==FS_NONE);
	fs_press(&button,2801);
	assert(fs_release(&button,3300,499,0)==FS_NONE);
	assert(fs_tick(&button,3524)==FS_NONE && fs_tick(&button,3525)==FS_MENU);
	fs_press(&button,3600);
	assert(fs_release(&button,4600,1000,1)==FS_NONE && fs_tick(&button,5100)==FS_NONE);
	// A second press that becomes a hold must not fire the menu or previous game.
	fs_press(&button,5200);
	assert(fs_release(&button,5260,60,0)==FS_NONE);
	fs_press(&button,5300);
	assert(fs_tick(&button,5550)==FS_NONE);
	assert(fs_release(&button,6200,900,0)==FS_BROWSE && fs_tick(&button,6500)==FS_NONE);

	auto result=root+"/result";
	setenv("FOLIO_SWITCH_RESULT",result.c_str(),1);
	fs_saved("bananads",FS_PREVIOUS);
	std::string line;
	assert(banana::readCardText(result,line) && line=="bananads 3\n");
	auto state=root+"/states/nds/A.resume.mst";
	auto rom=root+"/A.nds";
	std::ofstream(rom)<<"fixture";
	assert(!Resume::record(data,"A.nds",rom,"bananads"));
	std::ofstream(state)<<"state";
	assert(Resume::record(data,"A.nds",rom,"bananads"));
	std::vector<Resume> history;
	assert(Resume::read(data,history) && history.size()==1 && history[0].resolve(data,rom));
	std::ofstream(state)<<"new state";
	assert(!history[0].resolve(data,rom));
	assert(Resume::record(data,"A.nds",rom,"bananads"));
	assert(!Resume::dismiss(data,history[0]));
	history.clear();
	assert(Resume::read(data,history) && history.size()==1);
	assert(Resume::dismiss(data,history[0]) && std::filesystem::file_size(state)==9);
	assert(!Resume::record(data,"A.nds",rom,"unknown"));
	// Replace generations across both cores. Re-read from disk on every
	// transition and reject stale references even for the same game.
	history.clear();
	for(int i=0;i<512;++i) {
		const bool sd=i%2;
		const auto path=sd ? root+"/drastic/savestates/A.resume.dss" : state;
		std::ofstream(path)<<std::string(i+1,'x');
		if(i>=2) assert(!history[sd].resolve(data,rom));
		assert(Resume::record(data,"A.nds",rom,sd?"superdrastic":"bananads"));
		std::vector<Resume> disk;
		assert(Resume::read(data,disk) && disk.size()==1 && disk.front().resolve(data,rom));
		if(i<2) history.push_back(disk.front());
		else history[sd]=disk.front();
	}
	std::cout<<"PASS 512 alternating emulator generations and stale resume rejection\n";
	for (int i=0;i<14;i++) {
		auto name="Test"+std::to_string(i);
		std::ofstream(root+"/"+name+".nds")<<"fixture";
		std::ofstream(root+"/drastic/savestates/"+name+".resume.dss")<<"state";
		assert(Resume::record(data,name+".nds",root+"/"+name+".nds","superdrastic"));
	}
	history.clear();
	assert(Resume::read(data,history) && history.size()==12 && history[0].id=="Test13.nds");
	std::ofstream(data+"/folio-switch.tsv")<<"incomplete";
	assert(!Resume::record(data,"A.nds",rom,"bananads"));
	assert(banana::readCardText(data+"/folio-switch.tsv",line) && line=="incomplete");

	Journal j;
	assert(!j.record(data,"A",20250229,90,false));
	assert(j.record(data,"A",20240229,35,false));
	assert(j.record(data,"A",20240229,25,true));
	assert(j.record(data,"A",20240228,5,true));
	assert(j.record(data,"B",20240131,45,false));
	assert(j.record(data,"B",20231230,12,false));
	assert(j.record(data,"Hidden",20240229,9900,true));
	assert(j.record(data,"A",20240301,500,true));
	struct Entry { std::string id; int order; };
	std::vector<Entry> entries={{"A",0},{"B",1}};
	Review v;
	v.start(data,20240229); v.update(entries);
	assert(v.total==110 && v.previous==12 && v.cleared==1 && v.busiest==20240229);
	assert(v.ranking.size()==2 && v.ranking[0]==0 && v.leader(v.monthly[0])==1);
	assert(v.move("x") && v.month==2 && !v.move("next"));
	v.update(entries);
	assert(v.total==65 && v.previous==45);
	assert(v.move("prev")); v.update(entries);
	assert(v.total==45 && v.previous==12 && !v.cleared);
	assert(v.move("prev") && v.month==12 && v.year==2023);
	std::ofstream(data+"/folio-review.tsv")<<"bad\n";
	assert(!j.record(data,"A",20240101,55,false));
	v.start(data,20240229); v.update(entries);
	assert(v.error && !v.total && v.ranking.empty());
	std::cout<<"PASS switch gestures, history, state replacement, dismissal, calendar boundaries and restricted totals\n";
}
