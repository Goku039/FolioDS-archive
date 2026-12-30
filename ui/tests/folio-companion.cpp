// Host integration check. A simulated BananaDS producer drives the real UI over bcomp and bovl.
#define STB_IMAGE_IMPLEMENTATION
#include "../third_party/stb_image.h"
#define STB_IMAGE_WRITE_IMPLEMENTATION
#include "../third_party/stb_image_write.h"
#include "nds/game_page.h"
#include "nds/personal_book.h"
#include "theme.h"
#include "nds/model.h"
#include "nds/title_status.h"
#include "nds/kirby.h"
#include "nds/offline_guide.h"
#include "nds/starter_guide.h"
#include "nds/walk_index.h"
#include <cassert>
#include <fstream>
#include <map>
#include <filesystem>
#include <cstring>
using namespace banana;
using namespace banana::nds;
int main(int argc,char** argv)
{
	assert(argc == 2);
	std::string d = argv[1];
	std::filesystem::create_directories(d+"/companions/nds");
	std::ofstream(d+"/companions/nds/TST1-0.tsv") << "02000000 1 100 Laps\n02000002 2 5000 Points\n";
	std::ofstream(d+"/Trial.txt") << "First turn\nPass the windmill\nTurn right\nJump the gap\nFollow the river\nFind the flag\nLap two\n";
	setAssets("assets/rnds");
	applyTheme("light","blue");
	rnds::themeFiles.folioDS=true;
	uint8_t hdr[512] = {};
	for (auto id : {"IRBE","IPGE","ADAE","APAE","CPUE","IPKE","IRAE","IREO","IRDO"})
	{
		memcpy(hdr+12,id,4);
		assert(detectGame(hdr,512).id != GameId::NONE);
	}
	memcpy(hdr+12,"TST1",4);
	assert(detectGame(hdr,512).id == GameId::NONE);
	for (int w : {640,1024})
	{
		const int h=w*3/4;
		hdr[30]=0;
		memcpy(hdr+12,"TST1",4);
		std::string path=d+"/mem";
		CompLink link;
		assert(link.create(path));
		bcomp_producer producer{};
		assert(!bcomp_attach(&producer,path.c_str()));
		uint8_t ram[4]={2,0,0x34,0x02};
		assert(!bcomp_add_region(&producer,"main",0x02000000,4,BCOMP_R_RAM,0,ram));
		bcomp_publish(&producer);
		bcomp_service(&producer,3600);
		Overlay ov;
		assert(ov.create(w,h,d+"/picture"));
		auto p=makeGamePage(ov,link,d+"/Trial.nds","Circuit Trial",d,"assets/rnds",hdr);
		assert(!p->tick(0) && !link.waiting());
		bovl_set_open(ov.raw(),1);
		p->opened();
		assert(p->tick(1) && link.waiting());
		bcomp_service(&producer,3660);
		assert(p->tick(1001));
		auto draw=[&](std::string name){
			ov.begin(); p->draw(ov.backend(),w,h,ov.iconRect()); ov.compose();
			auto pixels=ov.pixels();
			std::vector<uint8_t> rgb(w*h*3);
			for (int i=0;i<w*h;i++) for (int j=0;j<3;j++) rgb[i*3+j]=(pixels[i]>>(16-j*8))&255;
			if(!name.empty() && (w==1024 || name.rfind("BKI",0)==0 || name.rfind("Kart-",0)==0 || name.rfind("Quest-",0)==0 || name.rfind("Milestone-",0)==0 || name.rfind("Puzzles-",0)==0 || name.rfind("Inventory-",0)==0)) assert(stbi_write_png((d+"/"+name+".png").c_str(),w,h,3,rgb.data(),w*3));
			return rgb;
		};
		auto tap=[&](int x,int y){
			for (auto action : {Touch::DOWN,Touch::UP}) p->touch({action,x*w/640,y*h/480,0});
		};
		auto status=draw("Status");
		ram[0]=3;
		bcomp_service(&producer,3661);
		assert(p->tick(1003));
		assert(status!=draw(""));
		tap(320,435); auto guide=draw("Guide");
		auto swipeGuide=[&] {
			p->touch({Touch::DOWN,w/2,290*w/640,0});
			p->touch({Touch::MOVE,w/2,90*w/640,0});
			p->touch({Touch::UP,w/2,90*w/640,0});
		};
		swipeGuide(); assert(guide!=draw(""));
		tap(520,350); assert(guide!=draw(""));
		tap(90,350); assert(guide==draw(""));
		tap(520,435); auto blank=draw("");
		p->touch({Touch::DOWN,w/3,h/3}); p->touch({Touch::MOVE,w/2,h/2}); p->touch({Touch::UP,w*2/3,h/3});
		assert(blank!=draw("Sketch")); tap(70,350); assert(blank==draw(""));
		tap(534,30); assert(p->wantsClose());
		bovl_set_open(ov.raw(),0); assert(!p->tick(5000) && !link.waiting());
		std::vector<uint8_t> matching;
		for (int rev : {1,2})
		{
			if (rev==2) std::ofstream(d+"/companions/nds/TST1-2.tsv") << "03000000 4 10 Invalid\n";
			hdr[30]=rev;
			p=makeGamePage(ov,link,d+"/Trial.nds","Circuit Trial",d,"assets/rnds",hdr);
			bovl_set_open(ov.raw(),1); p->opened(); assert(p->tick(9000) && !link.waiting());
			auto fallback=draw("Standard");
			bcomp_ra_begin(&producer);
			producer.shm->ra.state=BCOMP_RA_ACTIVE;
			producer.shm->ra.unlocked=7;
			producer.shm->ra.total=25;
			strcpy(producer.shm->ra.rp,"Windmill circuit | Lap 2 of 3");
			bcomp_ra_end(&producer);
			assert(p->tick(10001) && !link.waiting());
			assert(fallback!=draw("Progress"));
			bcomp_ra_begin(&producer);
			producer.shm->ra.state=BCOMP_RA_NONE;
			bcomp_ra_end(&producer);
			// Guides installed by code work for renamed ROMs. Never guess revisions.
			std::ofstream(d+"/companions/nds/TST1-1.txt") << "A packed guide\n";
			p=makeGamePage(ov,link,d+"/Renamed.nds","Circuit Trial",d,"assets/rnds",hdr);
			p->opened(); tap(320,435); auto packed=draw("");
			if (rev==1) matching=packed;
			else assert(packed!=matching);
		}
		// Use the shipping prose, including actual line wrapping at both scales.
		std::filesystem::copy_file("../system/rootfs/usr/share/banana/companions/nds/YKW.txt",
			d+"/companions/nds/YKW.txt",std::filesystem::copy_options::overwrite_existing);
		std::ofstream(d+"/Other.txt") << " \t\n\n";
		std::ofstream(d+"/Other.md").write("\0\0\0",3);
		auto openGuide=[&](const char* id,int rev,std::string name=""){
			memcpy(hdr+12,id,4);
			hdr[30]=rev;
			p=makeGamePage(ov,link,d+"/Other.nds","Kirby Super Star Ultra",d,"assets/rnds",hdr);
			p->opened(); tap(476,435); return draw(name);
		};
		auto first=openGuide("YKWE",0,"Kirby-Guide");
		auto last=first;
		for (int n=2;n<=12;n++)
		{
			tap(520,350); auto next=draw("Kirby-"+std::to_string(n));
			assert(next!=last); last=next;
		}
		tap(520,350); assert(last==draw(""));
		for (auto id : {"YKWP","YKWJ","YKWK"}) assert(openGuide(id,1)==first);
		assert(openGuide("YKWZ",0)!=first);
		std::ofstream(d+"/companions/nds/YKWE-9.txt") << "Revision-specific notes";
		auto exact=openGuide("YKWE",9);
		assert(exact!=first && openGuide("YKWE",1)==first);
		std::ofstream(d+"/Other.md") << "My notes";
		auto local=openGuide("YKWE",9);
		assert(local!=exact && local!=first);
		std::ofstream(d+"/Other.txt") << "My notes\n\n\n\n\n\n\n";
		std::ofstream(d+"/Other.md") << "Second choice";
		assert(openGuide("YKWE",9)==local);
		memcpy(hdr+12,"TST1",4);
		hdr[30]=0;
		// Synthetic RAM. ROM filenames deliberately do not identify the game.
		// A direct cartridge supplies the name even after the file was renamed.
		std::vector<uint8_t> cart(0x640);
		hdr[105]=2; cart[0x200]=1;
		memcpy(cart.data(),hdr,512);
		cart[0x540]='D'; cart[0x542]='S';
		std::ofstream(d+"/Label.nds",std::ios::binary).write((char*)cart.data(),cart.size());
		p=makeGamePage(ov,link,d+"/Label.nds","Label",d,"assets/rnds",hdr);
		auto named=draw("");
		hdr[105]=0;
		p=makeGamePage(ov,link,d+"/Label.nds","DS",d,"assets/rnds",hdr);
		assert(named==draw(""));
		std::vector<uint8_t> memory(4*1024*1024);
		auto write32=[&](unsigned offset,unsigned value){
			for (int i=0;i<4;i++) memory.at(offset+i)=value>>(i*8);
		};
		bcomp_clear_regions(&producer);
		assert(!bcomp_add_region(&producer,"main",0x02000000,memory.size(),BCOMP_R_RAM,0,memory.data()));
		bcomp_publish(&producer);
		unsigned now=15000;
		for (const auto& a : status::adventures)
		{
			memcpy(hdr+12,a.code,4);
			memcpy(memory.data()+0x3ffe0c,a.code,4);
			write32(a.marker-0x02000000,a.marker+28);
			write32(a.score-0x02000000,12500);
			write32(a.score-0x02000000-0x17c,0x00010100);
			memory[a.ability-0x02000000]=3;
			memory[a.ability-0x02000000+1]=1;
			memory[a.score-0x02000000+4]=4;
			memory[a.player-0x02000000]=65;
			memory[a.player-0x02000000+2]=76;
			p=makeGamePage(ov,link,d+"/Other.nds","Test",d,"assets/rnds",hdr);
			p->opened(); assert(p->tick(now) && link.waiting());
			bcomp_service(&producer,6100);
			const auto reply=link.receive();
			kirby::Live current;
			auto rows=status::decode(a.code,0,reply,&current);
			assert(current.goal==5 && current.ability=="Mirror");
			assert(status::decode(a.code,0,reply+"extra").empty());
			assert(rows.size()==2 && rows[0].second=="4" && rows[1].second=="12500");
			assert(status::decode(a.code,1,reply).empty());
			assert(status::decode(a.code,0,reply.substr(0,reply.size()/2)).empty());
			write32(a.marker-0x02000000,0);
			now+=300; p->tick(now); bcomp_service(&producer,6200);
			assert(status::decode(a.code,0,link.receive()).empty());
			now+=1000;
		}
		auto a=status::adventures[2];
		memcpy(hdr+12,a.code,4);
		memcpy(memory.data()+0x3ffe0c,a.code,4);
		write32(a.marker-0x02000000,a.marker+28);
		p=makeGamePage(ov,link,d+"/Other.nds","Test",d,"assets/rnds",hdr);
		p->opened();
		bcomp_ra_begin(&producer);
		producer.shm->ra.state=BCOMP_RA_NONE;
		bcomp_ra_end(&producer);
		auto sample=[&](uint32_t loc){
			write32(a.score-0x02000000-0x17c,loc);
			now+=300; p->tick(now); bcomp_service(&producer,6300); p->tick(now+1);
		};
		auto opening=draw("");
		sample(0x00010100);
		auto castle=draw("Kirby-Next"); assert(castle!=opening);
		tap(528,350); auto browsing=draw(""); assert(browsing!=castle);
		sample(0x00000500); assert(draw("")==browsing);
		tap(317,350); auto planet=draw("Kirby-Planet"); assert(planet!=castle && planet!=browsing);
		bcomp_ra_begin(&producer);
		producer.shm->ra.state=BCOMP_RA_ACTIVE;
		strcpy(producer.shm->ra.rp,"Milky Way Wishes / Floria");
		bcomp_ra_end(&producer);
		now+=1200; sample(0x0001010b); assert(draw("")==castle);
		memory[0x6bdea]=1; sample(0x00010100); assert(draw("")!=castle);
		sample(0x00010104); assert(draw("")!=castle);
		tap(260,435); auto powerPage=draw("Kirby-Powers");
		tap(524,350); assert(draw("")!=powerPage);
		write32(0x6e100,5); memory[0x6e112]=2; sample(0x06010300);
		tap(372,435); auto treasurePage=draw("Kirby-Chests");
		tap(95,151); assert(draw("")==treasurePage);
		write32(0x6e100,0); memory[0x6e112]=0; sample(0x06010300);
		assert(draw("")!=treasurePage);
		memory[0x6e112]=3; sample(0x06010300);
		auto manual=draw(""); tap(95,151); assert(draw("")!=manual);
		tap(574,435); auto sheet=draw("");
		tap(90,151); assert(draw("")!=sheet);
		tap(50,435); assert(draw("")!=sheet);
		bcomp_service(&producer,6500); if(link.waiting()) link.receive();
		// No card profiles or adjacent files. Test both emulator naming conventions.
		auto fixture=d+"/clean"+std::to_string(w);
		while (std::filesystem::exists(fixture)) fixture+="x";
		auto card=fixture+"/banana";
		std::filesystem::create_directories(card);
		memcpy(hdr+12,"ZZZZ",4);
		hdr[30]=7;
		for (bool sd:{true,false}) {
			auto emu=sd?"SuperDrastic":"BananaDS";
			bcomp_set_info(&producer,"nds","test",emu);
			p=makeGamePage(ov,link,fixture+"/Sample.zip","Sample",card,"assets/rnds",hdr,{4,3900,1700000000});
			p->opened(); tap(240,435); p->tick(now);
			auto empty=draw("");
			auto save=fixture+(sd?"/drastic/backup/Sample.dsv":"/saves/nds/Sample.sav");
			auto resume=fixture+(sd?"/drastic/savestates/Sample.resume.dss":"/states/nds/Sample.resume.mst");
			for (auto& path:{save,resume}) {
				std::filesystem::create_directories(std::filesystem::path(path).parent_path());
				std::ofstream(path)<<"test";
				now+=2100; p->tick(now);
				auto next=draw("");
				assert(next!=empty); empty=next;
			}
			draw(sd?"Record-SuperDrastic":"Record-BananaDS");
			tap(395,435); assert(draw("Built-in-tips")!=empty);
			assert(!std::filesystem::exists(card+"/companions"));
		}
		// No title match must still offer a guide and never guess the story.
		for (auto engine : {"SuperDrastic","BananaDS"}) {
			bcomp_set_info(&producer,"nds","test",engine);
			memcpy(hdr+12,"ZZZZ",4);
			p=makeGamePage(ov,link,fixture+"/Unknown.nds","Unknown",card,"assets/rnds",hdr);
			p->opened(); auto before=draw(""); tap(395,435);
			auto general=draw("General-Guide"); assert(general!=before);
			tap(90,435); assert(draw("")==before);
			tap(395,435); assert(draw("")==general);
			tap(530,30); assert(p->wantsClose());
		}
		// Local, read-only long guides never drive the live progress reader.
		{
			auto localCard=fixture+"/books-only";
			auto dir=localCard+"/companions/nds/books";
			std::filesystem::create_directories(dir);
			const std::string book="FOLIO1 ABCD 2\nOpening|Find the gate.\nFinale|Ring the bell.\n";
			std::ofstream(dir+"/ABCD.book")<<book;
			assert(!walk::PersonalBook::parse(book,"ABCE"));
			assert(!walk::PersonalBook::parse(book.substr(0,book.size()-2),"ABCD"));
			assert(!walk::PersonalBook::parse(book+"Extra|No.\n","ABCD"));
			assert(!walk::PersonalBook::parse("FOLIO1 ABCD 1\n# live\n","ABCD"));
			assert(!walk::PersonalBook::parse("FOLIO1 ABCD 1\nA|"+std::string(181,'x')+"\n","ABCD"));
			memcpy(hdr+12,"ABCD",4);
			for (auto engine : {"SuperDrastic","BananaDS"}) {
				bcomp_set_info(&producer,"nds","test",engine);
				p=makeGamePage(ov,link,fixture+"/Book.nds","Book",localCard,"assets/rnds",hdr);
				p->opened(); tap(395,435); auto first=draw("");
				tap(520,350); auto last=draw(""); assert(first!=last);
				tap(520,350); assert(last==draw(""));
				tap(90,350); assert(first==draw(""));
				// Sketch and personal guides share hit boxes but never actions.
				tap(535,435); auto paper=draw("");
				tap(300,180); auto ink=draw(""); assert(ink!=paper);
				tap(395,435); assert(first==draw(""));
				tap(535,435); assert(ink==draw(""));
				tap(520,350); assert(paper==draw(""));
				tap(90,350); assert(ink==draw(""));
				tap(90,350); assert(paper==draw(""));
				tap(395,435); assert(first==draw(""));
				tap(530,30); assert(p->wantsClose());
			}
		}
		// Even large paragraph gaps must never create a page without a step.
		for (auto engine : {"SuperDrastic","BananaDS"}) {
			bcomp_set_info(&producer,"nds","test",engine);
			auto notes=[&](int gap) {
				std::ofstream(fixture+"/Gap.txt") << "First row\n" << std::string(gap,'\n') << "Last row\n";
				p=makeGamePage(ov,link,fixture+"/Gap.nds","Gap",card,"assets/rnds",hdr);
				p->opened(); tap(395,435); return draw("");
			};
			auto compact=notes(1);
			assert(notes(24)==compact);
			tap(520,350); assert(draw("")==compact);
			tap(530,30); assert(p->wantsClose());
		}
		// No notes, RAM sample or network. Both emulators must show the
		// same browsable route for a matching code even on a renamed file.
		assert(!starter::lookup("ASCF") && !starter::lookup("ZZZZ"));
		for (const auto& route : starter::routes)
		{
			std::vector<uint8_t> firstPage;
			for (auto id : {route.us,route.eu}) {
				memcpy(hdr+12,id,4);
				hdr[30]=0;
				assert(starter::lookup(id)==&route);
				for (auto engine : {"SuperDrastic","BananaDS"}) {
					bcomp_set_info(&producer,"nds","test",engine);
					p=makeGamePage(ov,link,fixture+"/Any.zip","Game",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
					p->opened();
					bool live=!status::plan(id,0).empty();
					for (const auto& entry:walk::catalog)
						if (std::string(id)==entry.code && walk::supports(entry,0)) live=true;
					tap(live?240:395,435);
					auto start=draw(std::string(id)=="ASCE"?"Sonic-Guide":std::string(id)=="ARGE"?"Ranger-Guide":"");
					// The header and tab names depend on the region's live reader.
					auto firstLine=start.begin()+3*w*(80*w/640);
					std::vector<uint8_t> body(firstLine,start.begin()+3*w*(310*w/640));
					if (firstPage.empty()) firstPage=body;
					if (firstPage!=body) fprintf(stderr,"Different opening on %s %s\n",id,engine);
					assert(firstPage==body);
					tap(520,350); assert(draw("")!=start);
					tap(90,350);
					if (live) {
						// Manual browsing pauses tracking even when no sample is ready.
						assert(draw("")!=start); tap(302,365);
					}
					assert(draw("")==start);
				}
			}
		}
		// Run the firmware profile directly with a clean settings card.
		for (auto bad : {"","0:1:0:2","1:2:0:2","-1:1:0:1","0:4294967296:0:1","0:1:0:1,"})
			assert(offline::parse(std::string(bad)+"\tRoute\tA\tB\tC",1).empty());
		auto masked=offline::parse("0:2:2:2,1:255:0:1\tPath\tOne\tTwo\tThree",2);
		assert(offline::match(masked,{3,1})==0 && offline::match(masked,{1,1})==-1);
		memcpy(hdr+12,"FORC",4); memcpy(memory.data()+0x3ffe0c,"FORC",4);
		memory[0x3ffe1e]=hdr[30]=1;
		p=makeGamePage(ov,link,fixture+"/Game.nds","Star Orchard",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
		p->opened(); tap(240,435);
		auto stars=[&](unsigned caught){
			write32(0x20000,caught); write32(0x20004,12-caught); write32(0x20008,120);
			now+=300; p->tick(now); bcomp_service(&producer,6501); p->tick(now+1);
			return draw("");
		};
		auto waiting=draw(""); auto start=stars(0); auto finish=stars(12);
		assert(!std::filesystem::exists(card+"/companions"));
		assert(waiting!=start && start!=finish && finish!=waiting);
		assert(stars(0)==start && stars(13)==waiting);
		memory[0x3ffe1e]=hdr[30]=0;
		assert(stars(12)==waiting);
		now+=300;
		// ASMP is a selected mission, never a completion flag. Read the
		// firmware pack without a user profile and exercise the real overlay.
		memcpy(hdr+12,"ASMP",4); memcpy(memory.data()+0x3ffe0c,"ASMP",4);
		p=makeGamePage(ov,link,fixture+"/Renamed.nds","Renamed",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
		p->opened(); tap(240,435);
		auto mission=[&](int course,int star,std::string name=""){
			memory[0x9f2f8]=course; memory[0x9f220]=star; memory[0x9f2f4]=4;
			now+=300; p->tick(now); assert(link.waiting());
			bcomp_service(&producer,6600); p->tick(now+1);
			return draw(name);
		};
		auto noMission=draw("");
		auto summit=mission(6,1,"ASMP-Summit");
		if (w==640) assert(stbi_write_png((d+"/ASMP-640.png").c_str(),w,h,3,summit.data(),w*3));
		auto race=mission(6,2,"ASMP-Race");
		assert(summit!=race && summit!=noMission && race!=noMission);
		tap(520,350); auto manualStar=draw("");
		assert(manualStar!=race && mission(28,7)==manualStar);
		tap(310,365); auto lastStar=draw("ASMP-Roof");
		assert(lastStar!=manualStar && lastStar!=race && lastStar!=noMission);
		assert(mission(6,1)==summit && mission(6,0)==noMission && mission(6,8)==noMission);
		assert(mission(42,1)==noMission && mission(255,1)==noMission);
		for (int course:{6,7,8,10,12,13,14,16,18,19,21,22,24,27,28})
			assert(mission(course,1)!=noMission);
		for (int course:{35,37,39,44,46,48}) {
			auto approach=mission(course,0);
			auto arena=mission(course+1,0,course==44?"ASMP-Boss":"");
			assert(approach!=noMission && arena!=noMission && approach!=arena);
		}
		memory[0x3ffe1e]=1;
		assert(mission(6,1)==noMission);
		memory[0x3ffe1e]=0;
		memory[0x3ffe0f]='E';
		assert(mission(6,1)==noMission);
		memory[0x3ffe0f]='P';
		assert(mission(6,1)==summit && !std::filesystem::exists(card+"/companions"));
		tap(395,435);
		auto notes=draw("ASMP-Notes");
		tap(530,348); assert(draw("")!=notes);
		tap(90,348); assert(draw("")==notes);
		now+=300;
		for (const std::string id : {"AMCE","AMCP","AMCJ","AMCK","AMCX"}) {
			memcpy(hdr+12,id.data(),4);
			p=makeGamePage(ov,link,fixture+"/Racer.nds","Mario Kart DS",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
			bool follows=id=="AMCE" || id=="AMCP";
			p->opened(); tap(follows?240:395,435);
			auto intro=draw(id=="AMCE"?"Kart-Guide":"");
			tap(530,348);
			assert((draw("")!=intro)==(id!="AMCX"));
			tap(90,348); if (follows) tap(300,360); assert(draw("")==intro);
		}
		for (const std::string id : {"A2DE","C2SE","C2SP"})
		{
			const bool eu=id=="C2SP";
			memcpy(hdr+12,id.data(),4);
			memcpy(memory.data()+0x3ffe0c,id.data(),4);
			if (id=="A2DE") {
				memory[0x3bd34]=3; memory[0x85a14]=4; memory[0x85a18]=1;
				memory[0x8b324]=2; write32(0x8b364,7); write32(0x8b37c,25); write32(0x8b384,47300);
			} else {
				unsigned table=eu?0x2ac720:0x2abde0, roster=table+0x936c;
				write32(table+0x984c,0x02000000+roster);
				memory[table+0x9850]=2;
				for (int i=0;i<2;i++) {
					unsigned off=roster+i*104;
					memory[off]=1; memory[off+2]=12+i;
					memcpy(memory.data()+off+0x5e,i?"Pip":"Sky",3);
				}
				unsigned dungeon=eu?0x1ba674:0x1b9d34;
				write32(eu?0x354138:0x353538,0x02000000+dungeon);
				memory[dungeon+0x748]=7; memory[dungeon+0x749]=4;
				write32(eu?0x2abfd4:0x2ab694,7350);
			}
			p=makeGamePage(ov,link,d+"/Renamed.nds","Sample "+id,d,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
			p->opened(); assert(p->tick(now) && link.waiting());
			bcomp_service(&producer,4000);
			auto reply=link.receive();
			auto rows=status::decode(id,0,reply);
			assert(!rows.empty() && status::decode(id,1,reply).empty());
			assert(status::decode(id,0,reply.substr(0,reply.size()/2)).empty());
			if (id=="A2DE") assert(rows.size()==5 && rows[0].second=="2-4" && rows[3].second=="47300");
			else assert(rows.size()==4 && rows[0].first=="Apple Woods" && rows[3].first=="Pip" && rows[3].second=="Lv. 13");
			now+=300; p->tick(now); bcomp_service(&producer,4001);
			assert(p->tick(now+1)); auto valid=draw(id);
			tap(240,435); auto route=draw(id+"-Guide"); assert(valid!=route);
			if (id=="A2DE") {
				auto course=[&](int world, int node) {
					memory[0x85a14]=node; memory[0x85a18]=world-1;
					now+=300; p->tick(now); bcomp_service(&producer,4002); p->tick(now+1);
				};
				tap(520,350); auto manual=draw("A2DE-Browse");
				assert(manual!=route);
				course(8,22); assert(draw("")==manual);
				tap(300,365); auto last=draw("A2DE-Castle");
				assert(last!=manual && last!=route);
				course(2,4); assert(draw("")==route);
				course(9,22); assert(draw("")!=last && draw("")!=route);
				course(2,4); assert(draw("")==route);
			} else {
				// Exercise live area changes, including a rewind on both regional maps.
				auto& dungeon=memory[(eu?0x1ba674:0x1b9d34)+0x748];
				dungeon=16;
				now+=300; p->tick(now); bcomp_service(&producer,4002);
				assert(p->tick(now+1) && draw(id+"-Peak")!=route);
				dungeon=69;
				now+=300; p->tick(now); bcomp_service(&producer,4003);
				assert(p->tick(now+1) && draw(id+"-Darkrai")!=route);
				dungeon=7;
				now+=300; p->tick(now); bcomp_service(&producer,4003);
				assert(p->tick(now+1) && draw("")==route);
			}
			memory[0x3ffe1e]=1;
			p->tick(now+300); bcomp_service(&producer,4004);
			assert(p->tick(now+301) && draw("")!=route);
			memory[0x3ffe1e]=0;
			now+=2000;
		}
		// Each pair is taken from the release symbol table, independently
		// of the implementation. Use a disposable 4 MiB RAM image only.
		struct TestSlot { const char* code; int rev; unsigned game,manager; };
		for (auto sample : {TestSlot{"BKIE",0,0x49a0c,0xb6288},TestSlot{"BKIP",0,0x49a2c,0xb62a8},
		                   TestSlot{"BKIP",1,0x49a2c,0xb62f0}})
		{
			memcpy(hdr+12,sample.code,4); memcpy(memory.data()+0x3ffe0c,sample.code,4);
			hdr[30]=memory[0x3ffe1e]=sample.rev;
			auto addr=sample.game+0x10;
			write32(addr,0x02200000);
			write32(sample.manager+0x206,0); write32(sample.manager+0x214,0);
			auto flags=memory.data()+0x200040;
			std::fill(flags,flags+128,0);
			p=makeGamePage(ov,link,fixture+"/Any.nds","Spirit Tracks",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
			p->opened(); tap(240,435);
			auto poll=[&](){
				now+=300; p->tick(now); assert(link.waiting());
				bcomp_service(&producer,now); p->tick(now+1);
			};
			auto idle=draw("");
			flags[1]=128; // Forest Rail Map
			poll(); assert(draw("")==idle);
			poll(); auto forest=draw(std::string(sample.code)+"-"+std::to_string(sample.rev)+"-Forest-"+std::to_string(w)); assert(forest!=idle);
			// Entering the Lost Woods retires the first instruction on
			// this same page. Rewinding must bring the instruction back.
			flags[5]=64;
			poll(); auto woods=draw("BKI-Woods-"+std::to_string(w)); assert(woods!=forest);
			tap(520,365); draw(""); tap(90,365);
			auto manual=draw(""); assert(manual!=woods);
			flags[5]=0; poll(); assert(draw("")==manual);
			flags[5]=64; poll(); assert(draw("")==manual);
			tap(302,365); assert(draw("")==woods);
			flags[5]=0; poll(); assert(draw("")==forest);
			swipeGuide(); auto road=draw("BKI-Road-"+std::to_string(w)); assert(road!=forest);
			// Tap the castle ceremony entry. Previous/Next must reach
			// exactly the same page. Follow game returns to Forest map.
			tap(185,208); auto jump=draw(""); assert(jump!=road && jump!=forest);
			tap(90,365); assert(draw("")!=jump);
			tap(520,365); assert(draw("")==jump);
			tap(302,365); assert(draw("")==forest);
			swipeGuide(); draw(""); swipeGuide();
			draw("BKI-Current-"+std::to_string(w));
			flags[2]=1; flags[3]=128; // Snow map and train cannon
			poll(); auto cannon=draw(""); assert(cannon!=forest);
			flags[12]=4; // Snow Realm Rocktite defeated
			poll(); auto tunnel=draw("BKI-Tunnel-"+std::to_string(w)); assert(tunnel!=cannon);
			flags[12]=0; flags[3]=0;
			flags[2]=1; // Snow Rail Map
			poll(); auto snow=draw(std::string(sample.code)+"-"+std::to_string(sample.rev)+"-Snow-"+std::to_string(w)); assert(snow!=forest && snow!=idle);
			flags[2]=0; poll(); assert(draw("")==forest);
			memory[sample.manager+0x206]=1;
			poll(); assert(draw("")==idle); poll(); assert(draw("")==forest);
			write32(sample.manager+0x214,1); poll(); assert(draw("")==idle);
			write32(sample.manager+0x214,0);
			for (auto bad:{0u,0x02100001u,0x023ffffcu,0xffffffe0u}) {
				write32(addr,bad); poll(); poll(); assert(draw("")==idle);
			}
			write32(addr,0x02200000); poll(); poll(); assert(draw("")==forest);
			memory[0x3ffe1e]=2; poll(); assert(draw("")==idle);
		}
		for (const std::string id : {"AMCE","AMCP"}) {
			memcpy(hdr+12,id.data(),4);
			memcpy(memory.data()+0x3ffe0c,id.data(),4);
			hdr[30]=memory[0x3ffe1e]=0;
			const unsigned ptr=id=="AMCE"?0x1759a0:0x1759c0;
			write32(0x1759a0,0); write32(0x1759c0,0);
			write32(ptr,0x02200000); write32(0x200000,20);
			write32(0x200008,0); write32(0x20000c,0);
			memory[0x1653ba]=2; memory[0x1653bb]=0;
			p=makeGamePage(ov,link,fixture+"/Racer.nds","Mario Kart DS",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
			p->opened(); tap(240,435);
			auto poll=[&](){
				now+=300; p->tick(now); assert(link.waiting());
				bcomp_service(&producer,now); p->tick(now+1);
			};
			auto idle=draw("");
			poll(); assert(draw("")==idle);
			poll(); auto race=draw("Kart-Course-"+std::to_string(w)); assert(race!=idle);
			write32(0x200008,4); memory[0x200054]=4; memory[0x200055]=9;
			poll(); auto boss=draw("Kart-Boss-"+std::to_string(w)); assert(boss!=idle && boss!=race);
			tap(90,360); auto held=draw(""); assert(held!=boss);
			memory[0x200055]=7; poll(); assert(draw("")==held);
			tap(300,360); auto gates=draw("Kart-Gates-"+std::to_string(w));
			assert(gates!=held && gates!=boss && gates!=idle);
			memory[0x1653ba]=1; poll(); assert(draw("")==idle);
			memory[0x1653ba]=2; poll(); assert(draw("")==gates);
			memory[0x3ffe1e]=1; poll(); assert(draw("")==idle);
			memory[0x3ffe1e]=0; poll(); poll(); assert(draw("")==gates);
			write32(ptr,0x023ffffc); poll(); assert(draw("")==idle);
			write32(ptr,0x02200000); poll(); poll(); assert(draw("")==gates);
			write32(ptr,0x02200100); poll(); assert(draw("")==idle);
		}
		for (std::string id:{"AZEE","AZEP"}) {
			memcpy(hdr+12,id.data(),4);
			memcpy(memory.data()+0x3ffe0c,id.data(),4);
			hdr[30]=memory[0x3ffe1e]=0;
			unsigned base=id=="AZEE" ? 0xe9db8 : 0xe9e18;
			write32(base,0); write32(base+4,0);
			p=makeGamePage(ov,link,fixture+"/Game.nds","Phantom Hourglass",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
			p->opened(); tap(240,435);
			auto poll=[&](){
				now+=300; p->tick(now); assert(link.waiting());
				bcomp_service(&producer,now); p->tick(now+1);
			};
			auto stem="Inventory-"+id+"-"+std::to_string(w);
			poll(); auto idle=draw("");
			write32(base,1); poll(); auto first=draw(stem+"-pass"); assert(first!=idle);
			write32(base+4,2); poll(); auto ember=draw(stem+"-ember");
			assert(ember!=first && ember!=idle);
			write32(base,5); poll(); assert(draw("")!=ember);
			write32(base,1); poll(); assert(draw("")==ember);
			memory[0x3ffe1e]=1; poll(); assert(draw("")==idle);
			memory[0x3ffe1e]=0; poll(); assert(draw("")==ember);
			write32(base,0); poll(); assert(draw("")==idle);
		}
		// Walk every step of the two investigations in both directions.
		for (const auto& route : std::map<std::string,int>{{"B46E",38},{"B46P",38},{"BCME",30},{"BCMP",30}}) {
			memcpy(hdr+12,route.first.data(),4);
			for (auto engine:{"SuperDrastic","BananaDS"}) {
				bcomp_set_info(&producer,"nds","test",engine);
				hdr[30]=255;
				p=makeGamePage(ov,link,fixture+"/Renamed.nds","Guide",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
				p->opened(); tap(395,435);
				auto stem="Quest-"+route.first+"-"+std::to_string(w);
				auto start=draw(stem+"-start"), prior=start;
				tap(90,350); assert(draw("")==start);
				// The third instruction can wrap below the fold. After a swipe,
				// changing pages must return to the new heading, with Back
				// returning to the original unscrolled instructions.
				swipeGuide(); assert(draw(stem+"-scroll")!=start);
				tap(520,350); auto second=draw(""); assert(second!=start);
				tap(90,350); assert(draw("")==start);
				for (int i=1;i<route.second;++i) {
					tap(520,350); auto next=draw(i+1==route.second?stem+"-last":"");
					assert(next!=prior); if (i==1) assert(next==second); prior=std::move(next);
				}
				tap(520,350); assert(draw("")==prior);
				for (int i=1;i<route.second;++i) tap(90,350);
				assert(draw("")==start);
				tap(530,30); assert(p->wantsClose());
			}
		}
		for (std::string id:{"YQUJ","YVIE","YVIP","B6FE","AKUE","YCSP","AZKP","ARYE","ARYP","AWAP","BWBX","BWBY","ABUP","AXPE","AXPP"}) {
			memcpy(hdr+12,id.data(),4);
			hdr[30]=0;
			p=makeGamePage(ov,link,fixture+"/Game.nds","Guide",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
			p->opened(); tap(395,435);
			auto first=draw("");
			tap(520,350);
			assert(draw("Quest-Campaign-"+id+"-"+std::to_string(w))!=first);
			tap(90,350); assert(draw("")==first);
		}
		for (std::string id:{"AS2X","YAAE"}) {
			memcpy(hdr+12,id.data(),4);
			memcpy(memory.data()+0x3ffe0c,id.data(),4);
			hdr[30]=memory[0x3ffe1e]=0;
			bool unlock=id=="AS2X";
			unsigned base=unlock?0x166da0:0x22e408;
			std::fill_n(memory.begin()+base,260,0);
			p=makeGamePage(ov,link,fixture+"/Game.nds","Guide",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
			p->opened(); tap(240,435);
			auto poll=[&](){
				now+=300; p->tick(now); assert(link.waiting());
				bcomp_service(&producer,now); p->tick(now+1);
			};
			auto stem="Milestone-"+id+"-"+std::to_string(w);
			poll(); auto idle=draw("");
			if (unlock) memory[base+20]=1;
			else write32(base,139); // W' absent from the quest list
			poll(); assert(draw("")==idle);
			memory[base]=unlock?1:4;
			poll(); auto first=draw(stem+"-guide"); assert(first!=idle);
			if (unlock) memory[base+20]=0;
			else write32(base,9);
			poll(); auto next=draw(stem+"-next"); assert(next!=idle && next!=first);
			memory[0x3ffe1e]=1; poll(); assert(draw("")==idle);
			memory[0x3ffe1e]=0; poll(); assert(draw("")==next);
			tap(520,350); auto manual=draw(""); assert(manual!=next);
			memory[base]=0; poll(); assert(draw("")==manual);
			tap(302,365); assert(draw("")==idle);
		}
		for (std::string id:{"ANOP","AL8E","AL8P","AP2P"}) {
			memcpy(hdr+12,id.data(),4);
			memcpy(memory.data()+0x3ffe0c,id.data(),4);
			hdr[30]=memory[0x3ffe1e]=0;
			unsigned base=id=="ANOP"?0x615d0:id=="AL8E"?0x14943d:id=="AL8P"?0xd56c8:0x3d4274;
			write32(base,0); write32(base+4,0);
			p=makeGamePage(ov,link,fixture+"/Game.nds","Guide",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
			p->opened(); tap(240,435);
			auto poll=[&](){
				now+=300; p->tick(now); assert(link.waiting());
				bcomp_service(&producer,now); p->tick(now+1);
			};
			auto stem="Milestone-"+id+"-"+std::to_string(w);
			poll(); auto idle=draw("");
			memory[base]=id=="ANOP"?19:id=="AL8P"?6:1;
			if (id=="ANOP") { poll(); assert(draw("")==idle); memory[base+4]=19; }
			poll(); auto first=draw(stem+"-guide"); assert(first!=idle);
			tap(520,350); auto next=draw(stem+"-manual"); assert(next!=first);
			memory[0x3ffe1e]=1; poll(); assert(draw("")==next);
			tap(302,365); assert(draw("")==idle);
			memory[0x3ffe1e]=0; poll(); assert(draw("")==first);
		}
		for (std::string id:{"ANWP","ASNP","TADE","TADP","AMHP","AYWE","AYWP","AY9E","AY9P","ASCE","ASCP","ASCJ"}) {
			memcpy(hdr+12,id.data(),4);
			memcpy(memory.data()+0x3ffe0c,id.data(),4);
			bool zones=id.substr(0,3)=="ASC";
			bool scores=id=="AYWE" || id=="AYWP";
			bool stars=id=="AY9E" || id=="AY9P";
			hdr[30]=memory[0x3ffe1e]=(id=="AMHP" || scores);
			unsigned base=zones?(id=="ASCJ"?0x2c46b0:0x2c4690):scores?(id=="AYWE"?0xecd14:0xece14):stars?0xa800c:id=="AMHP"?0xe845c:id=="ASNP"?0xc8cd0:id=="ANWP"?0xf7645:id=="TADE"?0x2fcbc4:0x2fc224;
			std::fill_n(memory.begin()+base,172,0);
			p=makeGamePage(ov,link,fixture+"/Game.nds","Guide",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
			p->opened(); tap(240,435);
			auto poll=[&](){
				now+=300; p->tick(now); assert(link.waiting());
				bcomp_service(&producer,now); p->tick(now+1);
			};
			auto stem="Milestone-"+id+"-"+std::to_string(w);
			poll(); auto idle=draw("");
			if (id=="AMHP") { memory[base]=2; memory[base+1]=45; }
			else if (id=="ASNP") memory[base+100]=10;
			else memory[base]=1;
			poll(); auto first=draw(stem+"-first"); assert(first!=idle);
			if (id=="AMHP") memory[base+1]=46;
			else if (id=="ASNP") memory[base]=1;
			else if (zones) memory[base+4]=1;
			else if (scores) memory[base+1]=1;
			else if (id=="ANWP") memory[base+1]=memory[base+2]=1;
			else memory[base]=31;
			poll(); auto next=draw(stem+"-next"); assert(next!=first && next!=idle);
			tap(520,350); auto browse=draw(""); assert(browse!=next);
			memory[0x3ffe1e]=2; poll(); assert(draw("")==browse);
			tap(302,365); assert(draw("")==idle);
			memory[0x3ffe1e]=hdr[30]; poll(); assert(draw("")==next);
		}
		// Independent, synthetic index bytes through the real emulator link protocol.
		for (std::string id:{"C3JE","C3JP","YLTE","BLFE","BLFP"}) {
			auto future=id.substr(0,3)=="C3J";
			unsigned table=future?0xfe764:id=="YLTE"?0x1e67fc:id=="BLFE"?0xfaab0:0xe4970;
			unsigned guard=future?0xfe726:id=="YLTE"?0x1e6914:id=="BLFE"?0xfaa74:0xe4934;
			unsigned stride=id=="YLTE"?1:2;
			memcpy(hdr+12,id.data(),4);
			memcpy(memory.data()+0x3ffe0c,id.data(),4);
			hdr[30]=memory[0x3ffe1e]=0;
			std::fill_n(memory.begin()+table,170*stride,0);
			write32(guard,0);
			p=makeGamePage(ov,link,fixture+"/Game.nds","Layton",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
			p->opened(); tap(240,435);
			auto poll=[&](){
				now+=300; p->tick(now); assert(link.waiting());
				bcomp_service(&producer,now); p->tick(now+1);
			};
			auto prefix="Puzzles-"+id+"-"+std::to_string(w);
			auto idle=draw(prefix+"-story");
			memory[table]=memory[table+stride*13]=1;
			memory[guard]=2;
			poll(); auto first=draw(prefix+"-first"); assert(first!=idle);
			memory[table]=2;
			if (future) memory[guard+1]=1;
			poll(); auto next=draw(prefix+"-later"); assert(next!=first && next!=idle);
			tap(520,350); auto browse=draw(""); assert(browse!=next);
			memory[table]=1; memory[guard+1]=0;
			poll(); assert(draw("")==browse);
			tap(302,365); assert(draw("")==first);
			memory[0x3ffe1e]=1; poll(); assert(draw("")==idle);
			memory[0x3ffe1e]=0; poll(); assert(draw("")==first);
		}
		struct BossTest { const char* code; unsigned scene,mode,flags; };
		for (auto t:{BossTest{"ACVE",0xc07e8,0xf7256,0xf7038},
		             BossTest{"ACBE",0xf6284,0x111f51,0x1119dc},
		             BossTest{"YR9E",0x1516d0,0x100790,0x1003e4}}) {
			memcpy(hdr+12,t.code,4);
			memcpy(memory.data()+0x3ffe0c,t.code,4);
			hdr[30]=memory[0x3ffe1e]=0;
			memory[t.scene]=2; memory[t.mode]=0; write32(t.flags,0);
			p=makeGamePage(ov,link,fixture+"/Game.nds","Castle",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
			p->opened(); tap(240,435);
			auto poll=[&](){
				now+=300; p->tick(now); assert(link.waiting());
				bcomp_service(&producer,now); p->tick(now+1);
			};
			const auto prefix=std::string("Quest-")+t.code+"-"+std::to_string(w);
			auto idle=draw("");
			poll(); auto first=draw(prefix+"-start"); assert(first!=idle);
			write32(t.flags,2); poll(); auto second=draw(prefix+"-next");
			assert(second!=first && second!=idle);
			write32(t.flags,0); poll(); assert(draw("")==first);
			memory[t.mode]=1; poll(); assert(draw("")==idle);
			memory[t.mode]=0; memory[t.scene]=0; poll(); assert(draw("")==idle);
			memory[t.scene]=2; memory[0x3ffe1e]=1; poll(); assert(draw("")==idle);
			memory[0x3ffe1e]=0; poll(); assert(draw("")==first);
		}
		for (std::string id:{"YFTE","YFTP","YFYE","YFYP"}) {
			memcpy(hdr+12,id.data(),4);
			p=makeGamePage(ov,link,fixture+"/Game.nds","Explorers",card,"assets/rnds",hdr,{},"../system/rootfs/usr/share/banana");
			p->opened(); tap(395,435);
			auto first=draw("Quest-"+id+"-"+std::to_string(w));
			tap(520,350); assert(draw("")!=first);
			tap(90,350); assert(draw("")==first);
		}
		bcomp_detach(&producer);
	}
	puts("PASS shared-memory counters, touch, guide, sketch, close, progress, packed guides, offline routes, rewind and regional layouts, version checks, both panel sizes");
}
