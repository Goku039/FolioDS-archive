// Exercise theme changes through Sound and ALSA's file/null plugins, without an audio device.
#include "../src/sound.h"
#include "../src/board_audio.h"
#include <filesystem>
#include <cassert>
#include "../rnds/RndsUI.h"
#include <alsa/asoundlib.h>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <dlfcn.h>
#include <fcntl.h>
#include <fstream>
#include <thread>
#include <sys/stat.h>
#include <unistd.h>

namespace rnds { ThemeFiles themeFiles; }

// Sound's snd_pcm_close, taking closeMs longer: the RG DS Plus's amplifiers take ~0.7 s to stop
// (the file plugin closes its slave through the same call: only the handle Sound opened counts)
static std::atomic<int> closeMs{0};
static std::atomic<snd_pcm_t*> device{nullptr};
extern "C" int snd_pcm_open(snd_pcm_t** pcm, const char* name, snd_pcm_stream_t stream, int mode)
{
	static auto real = (decltype(&snd_pcm_open))dlsym(RTLD_NEXT, "snd_pcm_open");
	int r = real(pcm, name, stream, mode);
	if (r >= 0) device = *pcm;
	return r;
}
extern "C" int snd_pcm_close(snd_pcm_t* pcm)
{
	static auto real = (decltype(&snd_pcm_close))dlsym(RTLD_NEXT, "snd_pcm_close");
	if (pcm != device) return real(pcm);
	std::this_thread::sleep_for(std::chrono::milliseconds(closeMs));
	int r = real(pcm);
	device = nullptr;
	return r;
}

static void wav(const std::string& path, int16_t value)
{
	std::ofstream f(path, std::ios::binary);
	auto word = [&](unsigned n, int bytes) { while (bytes--) { f.put((char)n); n >>= 8; } };
	f.write("RIFF", 4); word(36 + 9600, 4); f.write("WAVEfmt ", 8); word(16, 4);
	word(1, 2); word(1, 2); word(48000, 4); word(96000, 4); word(2, 2); word(16, 2);
	f.write("data", 4); word(9600, 4);
	for (int i = 0; i < 4800; ++i) word((uint16_t)value, 2);
}

int main()
{
	using banana::board_audio::cue;
	assert(!cue(0,.2f,1,1,false,false,true));
	assert(std::string(cue(.2f,.5f,1,1,false,false,true))=="boardLift");
	assert(std::string(cue(1,1,1,0,true,false,true))=="boardLift");
	assert(!cue(1,1,.2f,.8f,true,false,true)); // reversal
	assert(std::string(cue(1,1,.9f,1,false,false,true))=="boardSeat");
	assert(!cue(1,1,1,1,false,false,true));
	assert(std::string(cue(1,0,1,1,false,true,true))=="boardSeat");
	assert(std::string(cue(1,1,1,1,true,false,false))=="boardSeat");
	assert(!cue(1,1,1,1,false,false,false));
	char name[] = "/tmp/banana-sound-XXXXXX";
	char* dir = mkdtemp(name);
	if (!dir) return 1;
	std::string root = dir, fifo = root + "/output", config = root + "/alsa.conf";
	wav(root + "/select.wav", 3000);
	wav(root + "/first.wav", 6000);
	wav(root + "/second.wav", 9000);
	if (mkfifo(fifo.c_str(), 0600) != 0) return 1;
	int fd = open(fifo.c_str(), O_RDONLY | O_NONBLOCK);
	if (fd < 0) return 1;
	{ std::ofstream f(config); f << "pcm.!default { type file slave.pcm { type null } file \"" << fifo << "\" format \"raw\" }\n"; }
	setenv("ALSA_CONFIG_PATH", config.c_str(), 1);
	std::atomic<bool> done{false}, first{false}, second{false}, fallback{false}, tick{false}, transient{false};
	std::atomic<bool> lift{false}, seat{false};
	std::thread reader([&] {
		unsigned char b[4096];
		while (!done) {
			ssize_t n = read(fd, b, sizeof b);
			for (ssize_t i = 0; i + 1 < n; i += 2) {
				int v = b[i] | (b[i + 1] << 8);
				if (v == 6452 || v == 65536-6452) lift=true;
				if (v == 65536-11397) seat=true;
				if (v == 6000) first = true;
				if (v == 9000) second = true;
				if (v == 3000) fallback = true;
				if (v == 2000) tick = true;
				if (v > 1000 && v < 1900) transient = true;
			}
			if (n <= 0) std::this_thread::sleep_for(std::chrono::milliseconds(1));
		}
	});
	auto heard = [](std::atomic<bool>& flag) {
		for (int i = 0; i < 2000 && !flag; ++i) std::this_thread::sleep_for(std::chrono::milliseconds(1));
		return flag.load();
	};
	int result = 0;
	{
		// Read actual PCM from ALSA. A timer event alone cannot catch a missing clip.
		rnds::themeFiles.folioDS=true;
		rnds::themeFiles.sounds["tick"]=root + "/first.wav";
		banana::Sound clock(root);
		clock.enabled=false;
		clock.play("clockTick");
		std::this_thread::sleep_for(std::chrono::milliseconds(100));
		if (device || tick) { fprintf(stderr,"FAIL muted clock produced audio\n"); result=1; }
		clock.enabled=true;
		clock.play("clockTick");
		if (!heard(tick)) { fprintf(stderr,"FAIL missing clock PCM\n"); result=1; }
		clock.release(true);
		rnds::themeFiles.sounds.clear();
		clock.reload(root);
		for(auto event: {"boot","pen","shutdown","clockTick"}) {
			transient=false;
			clock.play(event);
			if (!heard(transient)) { fprintf(stderr,"FAIL missing %s PCM\n",event); result=1; }
			clock.release(true);
		}
		namespace fs=std::filesystem;
		auto base=fs::exists("ui/src")?fs::path("."):fs::path("..");
		const auto clips=fs::absolute(base/"system/rootfs/usr/share/banana/slot-sfx");
		fs::create_directories(root+"/rnds/sounds");
		fs::create_directory_symlink(clips,root+"/slot-sfx");
		clock.reload(root+"/rnds/sounds");
		lift=seat=false;
		clock.play("boardLift");
		if (!heard(lift) || seat) { fprintf(stderr,"FAIL board lift PCM\n"); result=1; }
		clock.release(true);
		clock.play("boardSeat");
		if (!heard(seat)) { fprintf(stderr,"FAIL board seat PCM\n"); result=1; }
		clock.release(true);
		rnds::themeFiles.sounds["boardSeat"]="off";
		clock.reload(root+"/rnds/sounds");
		seat=false;
		clock.play("boardSeat");
		std::this_thread::sleep_for(std::chrono::milliseconds(100));
		assert(!seat && !device);
		fs::remove(root+"/slot-sfx");
		fs::remove(root+"/rnds/sounds");
		fs::remove(root+"/rnds");
		rnds::themeFiles.folioDS=false;
		rnds::themeFiles.sounds.clear();
	}
	{
		rnds::themeFiles.sounds["select"] = root + "/first.wav";
		banana::Sound sound(root);
		sound.play("select");
		if (!heard(first)) { fprintf(stderr, "FAIL first theme sound\n"); result = 1; }
		rnds::themeFiles.sounds["select"] = root + "/second.wav";
		sound.reload(root);
		sound.play("select");
		if (!heard(second)) { fprintf(stderr, "FAIL reloaded theme sound\n"); result = 1; }
		rnds::themeFiles.sounds["select"] = root + "/missing.wav";
		sound.reload(root);
		sound.play("select");
		if (!heard(fallback)) { fprintf(stderr, "FAIL fallback theme sound\n"); result = 1; }
		// a game starts while its launch cue plays: the device is closed when release() returns, however slow the close
		closeMs = 700;
		sound.play("select", true);
		std::this_thread::sleep_for(std::chrono::milliseconds(20));
		if (!device) { fprintf(stderr, "FAIL the launch cue doesn't play\n"); result = 1; }
		sound.release();
		if (device) { fprintf(stderr, "FAIL release() returned with the device still open\n"); result = 1; }
	}
	done = true;
	reader.join();
	close(fd);
	unlink(fifo.c_str()); unlink(config.c_str());
	unlink((root + "/select.wav").c_str()); unlink((root + "/first.wav").c_str()); unlink((root + "/second.wav").c_str());
	rmdir(root.c_str());
	if (!result) fprintf(stderr, "sound-reload-test: all passed\n");
	return result;
}
