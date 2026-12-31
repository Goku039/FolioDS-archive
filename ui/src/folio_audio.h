#pragma once
#include "folio_mp3.h"
#include "folio_shelf.h"
#include <cstring>

namespace banana::folio {
// Power-on is earlier than the second card mount on some boots. Commit the
// selected name and its short PCM excerpt together on TF1. Never change originals.
struct AudioChoice {
	std::string name;
	std::vector<int16_t> clip;
	static constexpr int frames=480*65;
	static std::string file(const std::string& dir,int event)
	{
		return dir+(event==0?"/folio-start.sound":event==1?"/folio-stop.sound":"/folio-menu.sound");
	}
	bool load(const std::string& dir,int event)
	{
		*this={};
		auto path=file(dir,event);
		struct stat s{};
		if (dir.empty() || lstat(path.c_str(),&s) || !S_ISREG(s.st_mode) || s.st_size>frames*4+256) return false;
		std::string data;
		if (!readCardText(path,data)) return false;
		size_t n=data.find('\n');
		if (n==data.npos) return false;
		std::string key=data.substr(0,n);
		if (key.empty()) return data.size()==1;
		if (!audioName(key)) return false;
		size_t bytes=data.size()-n-1;
		if (bytes>frames*4 || bytes%4 || (event==2)!=(bytes==0)) return false;
		name=key;
		clip.resize(bytes/2);
		if (bytes) memcpy(clip.data(),data.data()+n+1,bytes);
		return true;
	}
	bool choose(const std::string& dir,int event,const std::string& key,bool preview=false)
	{
		AudioChoice next;
		next.name=key;
		if (!key.empty()) {
			auto stream=Mp3::openSong(key);
			if (!stream) return false;
			if (event<2) {
				next.clip.resize(frames*2);
				size_t count=stream->pull(next.clip.data(),frames,false);
				if (!count) return false;
				next.clip.resize(count*2);
				size_t fade=std::min<size_t>(count,1200);
				for (size_t i=0;i<fade*2;i++) {
					auto& v=next.clip[count*2-1-i];
					v=int(v)*int(i/2)/int(fade);
				}
			}
		}
		if (!preview) {
			std::string data=key+"\n";
			if (!next.clip.empty()) data.append((const char*)next.clip.data(),next.clip.size()*2);
			if (dir.empty() || !replaceFile(file(dir,event),data)) return false;
		}
		*this=std::move(next);
		return true;
	}
};
}
