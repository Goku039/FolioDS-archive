// Generated noise and a virtual ALSA sink. No hardware, game files or music required.
#include "folio_media.h"
#include "../rnds/RndsUI.h"
#include <cassert>
#include <chrono>
#include <fstream>
#include <thread>

namespace rnds { ThemeFiles themeFiles; }

int main(int argc,char** argv) {
	using namespace banana::folio;
	assert(argc==2);
	std::string dir=argv[1];
	setenv("FOLIO_TF2",argv[1],1);
	auto names=songs();
	assert(names.size()==3 && names[1]=="B.MP3");
	assert(!Mp3::openSong("../A.mp3") && !Mp3::openSong(names[2]));
	for (int i=0;i<2;i++) {
		auto s=Mp3::openSong(names[i]);
		assert(s);
		int16_t buf[960];
		bool heard=false;
		while (s->pull(buf,480,false)) {
			assert(s->elapsed<60000);
			if (s->elapsed==480) for (auto sample:buf) heard|=sample!=0;
		}
		assert(s->length>45000 && s->length<51000);
		assert(heard && std::abs(s->elapsed-48000)<500);
		assert(s->pull(buf,480,true)>0);
	}
	// New assignments survive a restart. Bad inputs cannot replace one.
	AudioChoice c,d;
	for (int i=0;i<3;i++) {
		assert(c.choose(dir,i,names[i%2]));
		assert(!c.choose(dir,i,names[2]));
		assert(d.load(dir,i) && d.name==names[i%2]);
		assert(d.clip.size()==(i==2?0:AudioChoice::frames*2));
	}
	std::ofstream(dir+"/alsa.conf")<<"pcm.!default { type null }\n";
	setenv("ALSA_CONFIG_PATH",(dir+"/alsa.conf").c_str(),1);
	rnds::themeFiles.folioDS=true;
	banana::Sound sound(dir);
	sound.powerSounds(dir);
	sound.play("boot");
	Media m;
	// No mixer for deterministic tests of key routing and playback order.
	m.enterMusic(dir);
	const char* cue=nullptr;
	m.player("transport",cue);
	assert(m.playing==0 && m.track && !m.track->paused);
	m.player("next",cue);
	assert(m.playing==1 && m.page==Media::Player);
	m.player("transport",cue);
	m.player("prev",cue);
	assert(m.playing==0 && m.track->paused);
	m.player("transport",cue);
	assert(!m.track->paused);
	m.player("y",cue);
	m.track->done=true;
	m.tick();
	assert(m.repeat && m.playing==0 && !m.track->done);
	m.player("y",cue);
	m.enterMusic(dir,true);
	assert(m.page==Media::Start && !m.track);
	m.player("prev",cue);
	assert(m.page==Media::Background);
	m.player("next",cue);
	assert(m.page==Media::Start);
	m.enterMusic(dir,false,false);
	m.player("next",cue);
	assert(m.page==Media::Start); // old combined theme
	m.sound=&sound;
	m.enterMusic(dir);
	m.player("open",cue);
	assert(m.track);
	auto track=m.track;
	for (int i=0;i<200 && !track->done;i++) std::this_thread::sleep_for(std::chrono::milliseconds(5));
	assert(track->done && track->elapsed>45000);
	m.tick();
	assert(m.playing==1);
	m.player("x",cue);
	assert(!m.track);
	track=Mp3::openSong(names[0]);
	track->paused=true;
	sound.stream(track);
	assert(!track->elapsed);
	track->paused=false;
	sound.stream(track,true);
	sound.play("select");
	sound.release();
	sound.background(dir);
	sound.play("shutdown",true);
	sound.release();
	for (int i=0;i<3;i++) {
		assert(d.choose(dir,i,""));
		assert(c.load(dir,i) && c.name.empty() && c.clip.empty());
	}
	assert(replaceFile(dir+"/folio-collections.tsv","C\tFirst\nG\tmissing.nds"));
	Collections lists;
	assert(!lists.read(dir));
	puts("PASS 44.1/48 kHz decoding, loop, session handoff, bad files, power clips, reset and partial collections");
}
