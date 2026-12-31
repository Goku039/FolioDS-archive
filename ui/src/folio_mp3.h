#pragma once
// Local files only. Keep the decoder optional for headless builds and rescue systems.
#include <algorithm>
#include <atomic>
#include <cstdint>
#include <dirent.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <memory>
#include <string>
#include <strings.h>
#include <sys/stat.h>
#include <unistd.h>
#include <vector>

namespace banana::folio {
inline std::string audioRoot()
{
	const char* root=getenv("FOLIO_TF2");
	return std::string(root && *root ? root : "/run/sd2")+"/Folio/Sound Studio";
}
inline bool audioName(const std::string& name)
{
	if (name.size()<5 || name.size()>255 || name[0]=='.' || name.find('/')!=name.npos) return false;
	for (unsigned char c:name) if (c<32 || c==127) return false;
	return !strcasecmp(name.c_str()+name.size()-4,".mp3");
}
inline std::vector<std::string> songs()
{
	std::vector<std::string> names;
	DIR* d=opendir(audioRoot().c_str());
	if (!d) return names;
	while (auto* e=readdir(d)) {
		struct stat s{};
		if (audioName(e->d_name) && !fstatat(dirfd(d),e->d_name,&s,AT_SYMLINK_NOFOLLOW) &&
		    S_ISREG(s.st_mode) && s.st_size>0) names.emplace_back(e->d_name);
	}
	closedir(d);
	std::sort(names.begin(),names.end());
	return names;
}

class Mp3 {
	// The stable libmpg123 C ABI. No shell, external process, or second ALSA device.
	struct Api {
		void* lib=dlopen("libmpg123.so.0",RTLD_NOW|RTLD_LOCAL);
		template<class T> T sym(const char* key) { return lib ? reinterpret_cast<T>(dlsym(lib,key)) : nullptr; }
		int (*init)()=sym<decltype(init)>("mpg123_init");
		void* (*create)(const char*,int*)=sym<decltype(create)>("mpg123_new");
		void (*destroy)(void*)=sym<decltype(destroy)>("mpg123_delete");
		int (*param)(void*,int,long,double)=sym<decltype(param)>("mpg123_param");
		int (*none)(void*)=sym<decltype(none)>("mpg123_format_none");
		int (*format)(void*,long,int,int)=sym<decltype(format)>("mpg123_format");
		int (*openFd)(void*,int)=sym<decltype(openFd)>("mpg123_open_fd");
		int (*read)(void*,unsigned char*,size_t,size_t*)=sym<decltype(read)>("mpg123_read");
		off_t (*length)(void*)=sym<decltype(length)>("mpg123_length");
		off_t (*seek)(void*,off_t,int)=sym<decltype(seek)>("mpg123_seek");
		bool ready=init && create && destroy && param && none && format && openFd && read && seek && init()==0;
	};
	static Api& api() { static Api a; return a; }
	void* handle=nullptr;
	int fd=-1;
	int16_t first[960]{};
	size_t pending=0;
	bool ended=false;
	size_t decode(int16_t* out,size_t frames)
	{
		size_t bytes=0;
		for (int n=0;n<4 && !ended;n++) {
			int status=api().read(handle,(unsigned char*)out,frames*4,&bytes);
			if (status!=-11) ended=status!=0; // MPG123_NEW_FORMAT
			if (bytes || status!=-11) break;
		}
		return bytes/4;
	}
public:
	off_t length=0;
	std::atomic<long> elapsed{0};
	std::atomic<bool> paused{false},done{false},failed{false};
	Mp3()=default;
	Mp3(const Mp3&)=delete;
	~Mp3() { if (handle) api().destroy(handle); if (fd>=0) close(fd); }
	static std::shared_ptr<Mp3> openSong(const std::string& name)
	{
		if (!audioName(name)) return {};
		auto song=std::make_shared<Mp3>();
		song->fd=open((audioRoot()+"/"+name).c_str(),O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
		struct stat st{};
		if (song->fd<0 || fstat(song->fd,&st) || !S_ISREG(st.st_mode)) return {};
		auto& a=api();
		if (!a.ready) return {};
		void* h=song->handle=a.create(nullptr,nullptr);
		constexpr int addFlags=2, quiet=32, forceRate=3, stereo=2, signed16=0xd0;
		if (!h || a.param(h,addFlags,quiet,0) || a.param(h,forceRate,48000,0) || a.none(h) ||
		    a.format(h,48000,stereo,signed16) || a.openFd(h,song->fd)) return {};
		song->pending=song->decode(song->first,480);
		// Use the decoder's header estimate. Never scan an entire file to draw the player.
		if (song->pending && a.length) song->length=std::max<off_t>(0,a.length(h));
		return song->pending ? song : nullptr;
	}
	// Only the audio thread consumes a stream once submitted.
	size_t pull(int16_t* out,size_t frames,bool loop)
	{
		size_t n=std::min(pending,frames);
		std::copy_n(first,n*2,out);
		pending-=n;
		if (pending && n) std::move(first+n*2,first+(n+pending)*2,first);
		if (n<frames) n+=decode(out+n*2,frames-n);
		if (!n && loop && api().seek(handle,0,SEEK_SET)==0) {
			elapsed=0;
			ended=false;
			n=decode(out,frames);
		}
		elapsed+=n;
		return n;
	}
};
}
