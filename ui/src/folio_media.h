#pragma once
#include "expr.h"
#include "folio_audio.h"
#include "folio_collections.h"
#include "sound.h"

namespace banana::folio {
// Player, independent Sound Studio and library collections.
struct Media {
	enum Page { Player,Start,Stop,Background,Groups,Members,Edit,Name,Remove };
	Page page=Player;
	MediaOutput* sound=nullptr;
	std::string dir,notice,assigned,draft;
	std::vector<std::string> songsList;
	std::shared_ptr<Mp3> track;
	Collections catalog;
	struct Row { std::string name,id; };
	std::vector<Row> rows;
	bool writable=false,lower=false,repeat=false;
	int pos=0,group=0,key=0,playing=-1;
	bool music() const { return page<=Background; }
	bool separate=true;
	int perPage() const { return separate && page==Player?4:5; }
	int pageStart() const { return pos/perPage()*perPage(); }
	int count() const { return (int)rows.size(); }
	void silence() {
		if (sound) sound->stream(nullptr);
		track.reset(); playing=-1;
	}
	void tab(int i) {
		silence();
		page=Page(i); rows.clear(); pos=0; notice.clear();
		if (page!=Player) {
			AudioChoice c;
			c.load(dir,page-1);
			assigned=c.name;
			rows.push_back({page==Background?"Default (Off)":"Default",""});
		}
		for (auto& name:songsList) rows.push_back({name.substr(0,name.size()-4),name});
	}
	void enterMusic(const std::string& data,bool studio=false,bool split=true) {
		separate=split;
		dir=data; songsList=songs(); tab(studio?Start:Player);
	}
	void listen(int index,bool paused=false) {
		silence();
		if (index<0 || index>=count()) return;
		track=Mp3::openSong(rows[index].id);
		if (!track) { notice="Could not play this file."; return; }
		playing=index; track->paused=paused;
		if (sound) sound->stream(track);
	}
	void tick() {
		if (!track) return;
		if (track->failed) { silence(); notice="Audio device unavailable."; }
		else if (track->done) {
			if (page==Player && repeat) listen(playing);
			else if (page==Player && playing+1<count()) {
				int next=playing+1;
				if (pos==playing) pos=next;
				listen(next);
			} else silence();
		}
	}
	void player(const std::string& a,const char*& cue) {
		if (a=="prev" || a=="next") {
			const int step=a=="prev"?-1:1;
			if (!separate) tab((page+step+4)%4); // Classic packs with a single audio tile
			else if (page!=Player) tab(Start+(page-Start+step+3)%3);
			else if (count()) {
				const bool paused=track && track->paused;
				pos=((track?playing:pos)+step+count())%count();
				listen(pos,paused);
			}
			return;
		}
		if (page!=Player && (a=="startup" || a=="shutdown" || a=="background")) {
			tab(a=="startup"?Start:a=="shutdown"?Stop:Background);
			return;
		}
		if (a=="x") { silence(); return; }
		if (a=="y" && page==Player) {
			repeat=!repeat;
			if (!track) notice=repeat?"Repeat one song":"Play in order";
			return;
		}
		if (!count()) return;
		if (a=="y" && page!=Player) {
			silence();
			AudioChoice c;
			if (page==Background) { if (pos) listen(pos); }
			else if (!c.choose(dir,page-1,rows[pos].id,true)) notice="Cannot preview this file.";
			else if (sound) { sound->previewPower(page-1,c.clip); cue=""; }
		} else if (a=="open" && page!=Player) {
			AudioChoice c;
			if (!c.choose(dir,page-1,rows[pos].id)) notice="Could not apply this sound.";
			else {
				assigned=c.name; notice="Saved"; silence();
				if (sound && page!=Background) sound->powerSounds(dir);
			}
		} else if (page==Player && (a=="open" || a=="transport")) {
			// The big touchscreen control always operates on Now Playing,
			// even while the user browses a different page of the list.
			if (track && (playing==pos || a=="transport")) {
				track->paused=!track->paused;
				if (sound) sound->stream(track);
			}
			else listen(pos);
		}
	}
	template<class Entries> void show(Page next,const Entries& all,int index=0) {
		page=next; rows.clear(); notice.clear();
		if (page==Groups) {
			if (!writable) { notice="Cannot read collections."; pos=0; return; }
			for (const auto& g:catalog.groups) rows.push_back({g.name,{}});
			rows.push_back({"New collection",{}});
		} else if (page==Members || page==Edit) {
			for (const auto& g:all)
				if (page==Edit || catalog.groups[group].members.count(g.id)) rows.push_back({g.title,g.id});
		} else if (page==Name) {
			draft.clear(); key=0; lower=false;
		} else if (page==Remove) rows={{"Cancel",{}},{"Delete collection",{}}};
		pos=std::clamp(index,0,std::max(0,count()-1));
	}
	template<class Entries> void enterGroups(const std::string& data,const Entries& all) {
		dir=data;
		writable=catalog.read(dir);
		show(Groups,all);
	}
	bool save(Collections next) {
		if (!writable || !next.save(dir)) { notice="Could not save changes."; return false; }
		catalog=std::move(next);
		return true;
	}
	template<class Entries> bool back(const Entries& all) {
		if (music()) {
			silence();
			if (sound) sound->background(dir);
			return false;
		}
		if (page==Groups) return false;
		if (page==Edit || page==Remove) show(Members,all);
		else show(Groups,all,group);
		return true;
	}
	// The space bar spans cells 27 and 28.
	static constexpr const char* letters="QWERTYUIOPASDFGHJKL-ZXCVBNM  .0123456789";
	template<class Entries> void type(const std::string& a,const Entries& all) {
		if (a=="x") { if (!draft.empty()) draft.erase(draft.size()-(draft.back()==char(0xa9)?2:1)); return; }
		if (a=="y") { lower=!lower; return; }
		if (a=="next") {
			while (!draft.empty() && draft.back()==' ') draft.pop_back();
			if (draft.empty()) { notice="Enter a name."; return; }
			if (catalog.exists(draft)) { notice="Name already used."; return; }
			auto next=catalog;
			next.groups.push_back({draft,{}});
			if (save(std::move(next))) { group=(int)catalog.groups.size()-1; show(Edit,all); }
			return;
		}
		if (a=="left") key=(key+39)%40;
		else if (a=="right") key=(key+1)%40;
		else if (a=="up") key=key<10?key+30:key-10;
		else if (a=="down") key=key>=30?key-30:key+10;
		else {
			if (a.size()==3 && a[0]=='k' && isdigit(a[1]) && isdigit(a[2])) {
				int n=(a[1]-'0')*10+a[2]-'0';
				if (n>=40) return;
				key=n;
			} else if (a!="open") return;
			char c=letters[key];
			if (key==29) { if (draft.size()<=22) draft+="é"; }
			else if (draft.size()<24 && (c!=' ' || !draft.empty())) draft+=lower?char(tolower(c)):c;
			lower=true;
		}
		if (key==28) key=a=="right"?29:27;
	}
	template<class Entries> std::string move(std::string a,const Entries& all,const char*& cue) {
		notice.clear();
		if (page==Name) { type(a,all); return {}; }
		if (a.size()==1 && a[0]>='0' && a[0]<='4') {
			if (a[0]-'0'>=perPage()) return {};
			int i=pageStart()+a[0]-'0';
			if (i>=count()) return {};
			pos=i; a=(music() && page!=Player)?"y":"open";
		}
		if (a=="up" || a=="down" || a=="left" || a=="right") {
			int step=a=="up"?-1:a=="down"?1:a=="left"?-perPage():perPage();
			pos=std::clamp(pos+step,0,std::max(0,count()-1));
		} else if (music()) player(a,cue);
		else if (page==Groups && writable && a=="open") {
			group=pos;
			show(pos==(int)catalog.groups.size()?Name:Members,all);
		} else if (page==Members) {
			if (a=="x") show(Edit,all);
			else if (a=="y") show(Remove,all);
			else if (a=="open" && count()) return rows[pos].id;
		} else if (page==Remove && a=="open") {
			if (!pos) show(Members,all);
			else {
				auto next=catalog;
				next.groups.erase(next.groups.begin()+group);
				if (save(std::move(next))) show(Groups,all,group);
			}
		} else if (page==Edit && a=="open" && count()) {
			auto next=catalog;
			auto& members=next.groups[group].members;
			if (!members.erase(rows[pos].id)) members.insert(rows[pos].id);
			save(std::move(next));
		}
		return {};
	}
	std::string heading() const {
		static const char* titles[]={"Music","Startup","Shutdown","Background","Collections","Games","Choose games","New collection","Delete collection"};
		return titles[page];
	}
	std::string title() const {
		if (page==Name) return draft+"_";
		if (page==Members || page==Edit || page==Remove) return catalog.groups[group].name;
		if (playing>=0) return rows[playing].name;
		return count()?rows[pos].name:"No tracks";
	}
	static std::string clockText(long frames) {
		long t=frames/48000;
		return std::to_string(t/60)+":"+(t%60<10?"0":"")+std::to_string(t%60);
	}
	std::string status() const {
		if (!notice.empty()) return notice;
		if (track) {
			return std::string(track->paused?"Paused    ":"Playing    ")+clockText(track->elapsed);
		}
		if (page==Name) return "Type a collection name.";
		if (page==Groups) return "Choose a list or create one.";
		if (page==Remove) return "Your games and saves will stay.";
		if (page==Edit) return "A adds or removes a game.";
		if (page==Members) return "A shows the cartridge.";
		if (page==Player && !count()) return "No MP3 files found";
		if (page==Player) return repeat?"Repeat one song":"Play in order";
		return "Current    "+(assigned.empty()?std::string(page==Background?"Default (Off)":"Default"):assigned);
	}
	bool read(const std::string& k,EV& out) const {
		if (k=="heading") out=EV(heading());
		else if (k=="title") out=EV(title());
		else if (k=="status") out=EV(status());
		else if (k=="page") out=EV(int(page));
		else if (k=="key") out=EV(key);
		else if (k=="lower") out=EV(lower);
		else if (k=="music") out=EV(music());
		else if (k=="index") out=EV(pos%perPage());
		else if (k=="player") out=EV(page==Player);
		else if (k=="playing") out=EV(track && !track->paused);
		else if (k=="state") out=EV(!notice.empty()?notice:track?(track->paused?"Paused":"Now playing"):count()?"Ready":"No MP3 files");
		else if (k=="elapsed") out=EV(clockText(track?track->elapsed.load():0));
		else if (k=="duration") out=EV(track && track->length?clockText(track->length):"--:--");
		else if (k=="progress") out=EV(track && track->length?std::min(1.,double(track->elapsed)/track->length):0.);
		else if (k=="position") out=EV(std::to_string(count()?(track?playing:pos)+1:0)+" / "+std::to_string(count()));
		else if (k=="repeat") out=EV(repeat);
		else if (k=="paged") out=EV(count()>perPage());
		else if (k=="empty") out=EV(!count());
		else if (k=="number") out=EV(std::to_string(pos/perPage()+1)+" / "+std::to_string(std::max(1,(count()+perPage()-1)/perPage())));
		else if (k=="action") out=EV(page==Player?(playing==pos && track?(track->paused?"Resume":"Pause"):"Play"):music()?"Apply":page==Edit?"Toggle":page==Members?"Show":"Select");
		else if (k.size()==2 && k[0]>='0' && k[0]<='4') {
			int i=pageStart()+k[0]-'0';
			if (i>=count()) out=EV("");
			else if (k[1]=='n') out=EV(rows[i].name);
			else if (page==Edit) out=EV(catalog.groups[group].members.count(rows[i].id)?"Yes":"");
			else if (music()) out=EV(playing==i?(track && track->paused?"Paused":"Playing"):page!=Player && assigned==rows[i].id?"Set":"");
			else out=EV("");
		} else return false;
		return true;
	}
};
}
