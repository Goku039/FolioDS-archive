// Folio DS. Uses the shared overlay and CompLink. No save access.
#include "game_page.h"
#include "label_center.h"
#include "title_status.h"
#include "kirby.h"
#include "../textfile.h"
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <map>
#include <fstream>
#include <tuple>
#include <sstream>
#include <sys/stat.h>

namespace banana::nds
{
namespace
{
	using rnds::Color;
	constexpr unsigned ink = 0x252932, white = 0xffffff;

	// Only ordinary files, with a fixed upper bound. A guide is never parsed as code.
	std::string readLocal(const std::string& path, size_t cap)
	{
		struct stat st{};
		if (lstat(path.c_str(), &st) || !S_ISREG(st.st_mode)) return {};
		std::string bytes, why;
		uint64_t n = 0;
		return textfile::read(path, cap, bytes, n, why) ? bytes : "";
	}

	// The ordinary library title can be a renamed filename. Read only the
	// English title block of a direct cartridge. Never unpack on this path.
	std::string cartridgeTitle(const std::string& path, const uint8_t* h, const std::string& fallback)
	{
		uint32_t offset = h[104] | (uint32_t(h[105])<<8) | (uint32_t(h[106])<<16) | (uint32_t(h[107])<<24);
		if (offset < 512 || offset > 0x20000000u || path.size()<4) return fallback;
		auto ext = path.substr(path.size()-4);
		if (ext!=".nds" && ext!=".NDS" && ext!=".dsi" && ext!=".DSI") return fallback;
		struct stat st{};
		if (lstat(path.c_str(),&st) || !S_ISREG(st.st_mode) || st.st_size<int64_t(offset)+0x440) return fallback;
		std::ifstream in(path,std::ios::binary);
		unsigned char bytes[256];
		if (!in.seekg(offset).read((char*)bytes,2)) return fallback;
		unsigned version=bytes[0]+256*bytes[1];
		if (version!=1 && version!=2 && version!=3 && version!=0x103) return fallback;
		if (!in.seekg(offset+0x340).read((char*)bytes,sizeof bytes)) return fallback;
		std::u32string line;
		for (unsigned i=0;i<sizeof bytes;i+=2)
		{
			unsigned ch=bytes[i]+256*bytes[i+1];
			if (ch==0 || ch==10 || ch==13) break;
			if (ch<32 || (ch>=0xd800 && ch<=0xdfff) || ch>=0xfffe) return fallback;
			if (ch!=32 || !line.empty()) line.push_back(ch);
		}
		while (!line.empty() && line.back()==32) line.pop_back();
		return line.empty() ? fallback : textfile::utf8(line);
	}

	// A profile describes at most three unsigned, little-endian counters. Match
	// the exact four-byte cartridge code AND revision. No scanning or writes.
	struct Field
	{
		unsigned address, width, limit;
		std::string label, value;
	};
	std::vector<Field> profile(const std::string& data, const std::string& code, int rev)
	{
		if (code.size() != 4 || code.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") != std::string::npos) return {};
		const auto name = "/companions/nds/" + code + "-" + std::to_string(rev) + ".tsv";
		auto file = readLocal(data + name, 4097);
		if (file.empty()) file = readLocal("/usr/share/banana" + name, 4097);
		if (file.size() > 4096) return {};
		std::istringstream lines(file);
		std::vector<Field> fields;
		std::string line;
		while (std::getline(lines, line))
		{
			if (line.empty() || line.front() == '#') continue;
			std::istringstream in(line);
			Field f{};
			if (!(in >> std::hex >> f.address >> std::dec >> f.width >> f.limit) ||
				(f.width != 1 && f.width != 2 && f.width != 4) ||
				f.address < 0x02000000 || f.address > 0x02400000 - f.width ||
				fields.size() >= 3 || !std::getline(in >> std::ws, f.label) || f.label.size() > 24) return {};
			f.value = "--";
			fields.push_back(f);
		}
		return fields;
	}

	class GamePage final : public OverlayPage
	{
		Overlay& overlay;
		CompLink& link;
		std::string title, code, base, pack, cardRoot;
		std::vector<std::string> activity;
		std::string achievements;
		status::Rows details;
		status::Plan ranges;
		int revision = 0;
		std::vector<Field> fields;
		std::shared_ptr<rnds::Font> font;
		float k;
		int tab = 0, page = 0, pressed = -1, px = -1, py = -1;
		bool close = false, loaded = false, changed = true, tracing = false;
		std::vector<std::string> lines;
		std::string elapsed = "--:--", fps = "--";
		double sampled = -1, requested = -1e6;
		uint64_t frames = 0;
		rnds::Bitmap pad;
		rnds::TexPtr paper;
		std::vector<std::vector<uint8_t>> undo;
		struct Label { rnds::TexPtr tex; int x, y; float width; LabelCenter center; };
		std::map<std::tuple<std::string,int,int>, Label> labels;
		bool ultra = false, follow = true;
		int guideStep = 0, reported = -1, power = 0, chest = 0;
		uint64_t found = 0;
		void followActivity(int step)
		{
			if (step != reported && follow && step >= 0) guideStep = step;
			reported = step;
		}
		// A running achievement session can describe a game without a custom reader.
		// Take only the cached status and counts. No network, login or save access.
		void readProgress()
		{
			activity.clear();
			achievements.clear();
			bcomp_ra state{};
			if ((!ultra && !fields.empty()) || !link.ra(state) || state.state != BCOMP_RA_ACTIVE)
			{
				if (ultra) followActivity(-1);
				return;
			}
			if (state.total)
				achievements = std::to_string(state.unlocked) + " / " + std::to_string(state.total);
			if (!font) return;
			state.rp[sizeof(state.rp)-1] = 0;
			auto message = textfile::decode(state.rp,false);
			if (ultra) followActivity(message.binary ? -1 : kirby::locate(state.rp));
			if (message.binary || !state.rp[0]) return;
			for (const auto& line : message.lines)
				for (auto r : textfile::wrap(line, 552, [&](char32_t c, char32_t next) { return font->advance(c, next, 23); }))
				{
					if (activity.size() == 2) { activity.back() += "..."; return; }
					activity.push_back(textfile::utf8(line,r.first,r.second));
				}
		}
		bool tryGuide(const std::string& path)
		{
			constexpr int cap = 128 * 1024;
			auto bytes = readLocal(path, cap + 1);
			if (bytes.empty()) return false;
			bool cut = bytes.size() > cap;
			if (cut) bytes.resize(cap);
			auto text = textfile::decode(bytes, cut);
			if (text.binary) return false;
			// wrap() already emits one row for an empty line. Keep internal
			// spacing but don't let a blank file or final page mask the guide.
			size_t blanks = 0;
			for (const auto& line : text.lines)
			{
				if (line.find_first_not_of(U" \t\u00a0\u3000") == std::u32string::npos)
				{
					if (!lines.empty()) ++blanks;
					continue;
				}
				lines.insert(lines.end(),blanks,"");
				blanks = 0;
				for (auto r : textfile::wrap(line, 552, [&](char32_t c, char32_t next) { return font->advance(c, next, 23); }))
					lines.push_back(textfile::utf8(line, r.first, r.second));
			}
			if (lines.empty()) return false;
			if (cut) lines.push_back("Guide shortened at 128 KiB.");
			return true;
		}
		void readGuide()
		{
			loaded = true;
			if (!font || tryGuide(base + ".txt") || tryGuide(base + ".md") || pack.empty()) return;
			// Only prose is shared across these releases. RAM profiles must
			// still match both the full cartridge code and revision.
			for (const auto& root : {cardRoot,std::string("/usr/share/banana")})
				if (tryGuide(root + pack) || (ultra && tryGuide(root + "/companions/nds/YKW.txt"))) return;
		}
		void readFields(double now)
		{
			if (fields.empty() && ranges.empty()) return;
			if (link.waiting())
			{
				std::string reply = link.receive();
				if (reply.empty() && link.waiting()) return;
				if (!ranges.empty())
				{
					auto next = status::decode(code,revision,reply);
					changed |= details != next;
					details = std::move(next);
				}
				std::istringstream rows(reply);
				for (auto& f : fields)
				{
					std::string line, op;
					std::getline(rows, line);
					std::istringstream in(line);
					unsigned addr = 0, value = 0;
					bool ok = (in >> op >> std::hex >> addr) && op == "READ_CORE_MEMORY" && addr == f.address;
					for (unsigned i = 0, b = 0; ok && i < f.width; ++i)
					{
						ok = (in >> b) && b <= 255;
						if (ok) value |= b << (8 * i);
					}
					auto next = ok && value <= f.limit ? std::to_string(value) : "--";
					changed |= next != f.value;
					f.value = next;
				}
			}
			if (now - requested < 250) return;
			std::ostringstream out;
			for (auto r : ranges) out << "READ_CORE_MEMORY " << std::hex << r.address << ' ' << std::dec << r.length << '\n';
			for (auto& f : fields) out << "READ_CORE_MEMORY " << std::hex << f.address << ' ' << f.width << '\n';
			link.send(out.str());
			requested = now;
		}
		void remember()
		{
			if (undo.size() == 12) undo.erase(undo.begin());
			undo.push_back(pad.px);
		}
		void trace(int x, int y)
		{
			x = (x - 24) / 2; y = (y - 84) / 2;
			if (px < 0) { px = x; py = y; }
			int n = std::max({1, std::abs(x - px), std::abs(y - py)});
			for (int i = 0; i <= n; ++i)
			{
				int a = std::clamp(px + (x - px) * i / n, 0, pad.w - 2);
				int b = std::clamp(py + (y - py) * i / n, 0, pad.h - 2);
				for (int offset : {0, 1, pad.w, pad.w + 1}) pad.px[b * pad.w + a + offset] = 255;
			}
			px = x; py = y; paper.reset(); changed = true;
		}
		int target(int x, int y) const
		{
			if (x >= 485 && y < 65) return 3;
			if (ultra)
			{
				if (y>=402 && y<470 && x>=8 && x<632)
				{
					const int tabs[]={0,3,4,5,1,2};
					return 10+tabs[(x-8)/104];
				}
				if (tab==3 && y>=324 && y<384 && x>=183 && x<457) return 7;
				if (tab==5 && y>=134 && y<310 && x>=24 && x<616)
					return 20+((y-134)/44)*2+(x>=320);
			}
			if (y >= 400 && y < 472 && x >= 8 && x < 632) return (x - 8) / 208;
			if (tab && y >= 322 && y < 389 && (x < 164 || x >= 476)) return x < 164 ? 4 : 5;
			if (tab == 2 && x >= 24 && x < 616 && y >= 84 && y < 312) return 6;
			return -1;
		}
	public:
		GamePage(Overlay& ov, CompLink& cl, const std::string& file, const std::string& name, const std::string& data,
			const std::string& assets, const uint8_t* header) : overlay(ov), link(cl), title(cartridgeTitle(file,header,name)), code((const char*)header+12,4),
			base(file.substr(0, file.find_last_of('.'))), fields(profile(data, code, header[30])), k(ov.scale())
		{
			if (code.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") != std::string::npos) code = "NDS";
			else pack = "/companions/nds/" + code + "-" + std::to_string(header[30]) + ".txt";
			cardRoot = data;
			ultra = kirby::matches(code);
			if (ultra) { title="Kirby Super Star Ultra"; tab=3; }
			revision = header[30];
			if (fields.empty()) ranges = status::plan(code,revision);
			if (code=="A2DE") title="New Super Mario Bros.";
			if (code=="C2SE" || code=="C2SP") title="Explorers of Sky";
			if (rnds::themeFiles.folioDS && !rnds::themeFiles.fontRegular.empty())
				font = rnds::Font::load(rnds::themeFiles.fontRegular);
			if (!font) font = rnds::Font::load(assets + "/fonts/PixelifySans-Regular.ttf");
			pad.w = 296; pad.h = 114; pad.alpha = true; pad.px.resize(pad.w * pad.h);
		}
		void opened() override
		{
			details.clear(); requested = -1e6; sampled = -1; fps = "--"; pressed = -1; tracing = false; changed = true;
			for (auto& f : fields) f.value = "--";
			if (link.waiting()) (void)link.receive();
		}
		bool tick(double now) override
		{
			if (!overlay.shown()) return false;
			if (ultra && !link.attached() && (reported>=0 || !details.empty()))
			{
				details.clear(); followActivity(-1); sampled=-1; changed=true;
			}
			if ((tab == 0 || ultra) && link.attached())
			{
				readFields(now);
				if (sampled < 0 || now - sampled >= 1000)
				{
					readProgress();
					auto count = __atomic_load_n(&link.raw()->frames, __ATOMIC_RELAXED);
					if (sampled >= 0 && count >= frames)
						fps = std::to_string((int)std::lround((count - frames) * 1000.0 / (now - sampled)));
					char s[40];
					const auto seconds = (unsigned)(count / 59.8261);
					snprintf(s, sizeof s, "%02u:%02u:%02u", seconds/3600, seconds/60%60, seconds%60);
					elapsed = s; frames = count; sampled = now; changed = true;
				}
			}
			const bool repaint = changed; changed = false; return repaint;
		}
		void touch(const Touch& t) override
		{
			int x = int(t.x / k), y = int(t.y / k), at = target(x,y);
			if (t.type == Touch::DOWN)
			{
				pressed = at; tracing = at == 6;
				if (tracing) { remember(); px = -1; }
			}
			if (tracing && at == 6) trace(x,y);
			else if (tracing) px = -1;
			if (t.type != Touch::UP) return;
			tracing = false;
			if (pressed == at && at >= 0)
			{
				if (at>=20)
				{
					int which=chest*8+at-20;
					if (which<60) found ^= uint64_t(1)<<which;
				}
				else if (at < 3 || at>=10)
				{
					tab = at>=10 ? at-10 : at;
					if (tab == 0) sampled = -1;
					if (tab == 1 && !loaded) readGuide();
				}
				else if (at == 3) close = true;
				else if (at == 7)
				{
					follow=true;
					if (reported>=0) guideStep=reported;
				}
				else if (tab==3)
				{
					follow=false;
					guideStep=std::clamp(guideStep+(at==4?-1:1),0,kirby::count-1);
				}
				else if (tab==4) power=std::clamp(power+(at==4?-1:1),0,int(std::size(kirby::powers))-1);
				else if (tab==5) chest=std::clamp(chest+(at==4?-1:1),0,7);
				else if (tab == 1) page = std::clamp(page + (at == 4 ? -1 : 1), 0, std::max(0, (int(lines.size())-1)/6));
				else if (at == 4 && !undo.empty()) { pad.px.swap(undo.back()); undo.pop_back(); paper.reset(); }
				else if (at == 5) { remember(); std::fill(pad.px.begin(), pad.px.end(), 0); paper.reset(); }
				changed = true;
			}
			pressed = -1;
		}
		bool wantsClose() override { bool result = close; close = false; return result; }
		void draw(rnds::Backend& be, int, int, const Rect&) override
		{
			const unsigned blue = rnds::themeFiles.folioDS ? rnds::accent.base : 0x56798f;
			auto rect = [&](int x,int y,int w,int h,unsigned c) {
				be.fill(std::round(x*k), std::round(y*k), std::round((x+w)*k)-std::round(x*k), std::round((y+h)*k)-std::round(y*k), Color::hex(c));
			};
			auto text = [&](std::string s,int x,int y,int w,int sz,unsigned c,bool center=false,int height=0) {
				if (!font || s.empty()) return;
				if (labels.size() > 96) labels.clear();
				auto& l = labels[{s,sz,w}];
				if (!l.tex)
				{
					rnds::TextStyle st; st.font = font; st.size = sz;
					auto str = rnds::utf8to32(s);
					if (str.size() > 80) str.resize(80);
					auto line = rnds::layoutLine(str,st);
					while (line.width > w && !str.empty()) { str.pop_back(); line = rnds::layoutLine(str+U"...",st); }
					auto bitmap = rnds::renderLine(line,st,k,font->ascent(sz));
					if (bitmap.bmp.empty()) return;
					l = {be.upload(bitmap.bmp,true),bitmap.padX,bitmap.padY,line.width,LabelCenter::from(bitmap.bmp)};
				}
				if (!l.tex) return;
				float dx = center ? l.center.left((x+w*0.5f)*k) : std::round(x*k)-l.x;
				float dy = height ? l.center.top((y+height*0.5f)*k) : std::round(y*k)-l.y;
				be.draw(l.tex,dx,dy,l.tex->w,l.tex->h,Color::hex(c));
			};
			auto button = [&](int x,int y,int w,int h,const std::string& label,bool on=false) {
				rect(x,y,w,h,0x40444a); rect(x+2,y+2,w-4,h-4,white);
				rect(x+5,y+5,w-8,h-8,on?0xdcecff:0xe6e7eb);
				rect(x+3,y+h-5,w-6,3,0x9da0a7);
				if (on) for (int a : {0,1}) for (int b : {0,1})
				{
					rect(x+a*(w-18),y+b*(h-6),18,6,blue); rect(x+a*(w-6),y+b*(h-18),6,18,blue);
				}
				text(label,x,y,w,25,ink,true,h);
			};
			rect(0,0,640,480,0xf5f6f7);
			for (int x=0;x<640;x+=40) rect(x,0,2,480,0xc8cacf);
			for (int y=0;y<480;y+=8) rect(0,y,640,1,0xd9dbde);
			rect(0,0,640,65,blue); rect(0,0,640,4,0x9ab7c9);
			text(title,20,0,444,27,white,true,65); button(486,5,148,55,"Game");
			rect(17,76,606,239+(!tab?72:0),ink); rect(20,79,600,233+(!tab?72:0),white);
			if (ultra && tab>=3)
			{
				rect(20,79,600,51,0xe0ebf4);
				button(18,324,146,60,"Previous"); button(476,324,146,60,"Next");
				if (tab==3)
				{
					auto& g=kirby::goals[guideStep];
					text(g.mode,36,79,403,25,ink,false,51);
					text(std::to_string(guideStep+1)+" / "+std::to_string(kirby::count),450,79,161,23,blue,true,51);
					text(g.place,38,133,562,27,blue,false,43);
					int y=180;
					for (auto line : {g.next,g.tip,g.after})
					{
						rect(38,y+12,9,9,blue);
						text(line,58,y,548,21,ink,false,40); y+=41;
					}
					button(183,324,274,60,follow ? (reported>=0?"Following game":"Follow when known") : "Follow game",follow);
				}
				if (tab==4)
				{
					const auto& info=kirby::powers[power];
					text(info.name,32,79,576,26,ink,true,51);
					text("Helper",38,137,150,23,blue,false,46); text(info.helper,202,137,395,24,ink,false,46);
					text("Planet",38,186,150,23,blue,false,46); text(info.where,202,186,395,24,ink,false,46);
					rect(36,238,568,2,0xc5c9d0);
					text(info.tip,36,243,568,21,ink,true,62);
					text(std::to_string(power+1)+" / 19",165,324,310,24,ink,true,60);
				}
				if (tab==5)
				{
					int total=0;
					for (auto n=found;n;n>>=1) total+=int(n&1);
					text("This session",38,79,300,23,ink,false,51);
					text(std::to_string(total)+" / 60 marked",326,79,272,22,blue,true,51);
					for (int i=0;i<8 && chest*8+i<60;i++)
					{
						int n=chest*8+i, x=29+296*(i%2), y=134+44*(i/2);
						bool checked=(found>>n)&1;
						if (checked) rect(x,y,285,40,0xe0ebf4);
						text(checked?"OK":std::to_string(n+1),x,y,42,20,blue,true,40);
						text(kirby::treasures[n],x+46,y,238,20,ink,false,40);
					}
					const char* areas[]={"Sub-Tree","Sub-Tree / Crystal","Crystal","Crystal / Tower","Old Tower","Tower / Garden","Garden","Garden"};
					text(areas[chest],165,324,310,22,ink,true,60);
				}
			}
			else if (!tab)
			{
				const bool live = link.attached();
				const bool sd = live && std::string(link.raw()->frontend) == "SuperDrastic";
				auto row = [&](int y,const std::string& name,const std::string& value) {
					text(name,43,y,316,24,ink); text(value,390,y,202,24,0x305980,true);
				};
				if (ultra && live && !details.empty())
				{
					rect(20,79,600,53,0xe0ebf4);
					row(90,"Adventure",code);
					for (size_t i=0;i<details.size();i++) row(142+48*i,details[i].first,details[i].second);
					rect(35,234,570,2,0xc5c9d0);
					text(activity.empty()?"Stage not reported":activity[0],38,253,564,22,ink,true);
					if (!achievements.empty()) row(307,"Achievements",achievements);
				}
				else if (live && !details.empty())
				{
					rect(20,79,600,53,0xe0ebf4);
					for (size_t i=0;i<details.size();i++) row(90+48*i,details[i].first,details[i].second);
				}
				else
				{
					rect(20,79,600,53,0xe0ebf4); row(90,"Game card",code);
					row(142,sd ? "Display time (est.)" : "Emulated time",live ? elapsed : "--");
					row(190,sd ? "Display FPS" : "Frames per second",live ? fps : "--");
					rect(35,234,570,2,0xc5c9d0);
					if (!live) text("Waiting for game data",32,275,576,23,ink,true);
					else if (!achievements.empty() || !activity.empty())
					{
						if (!achievements.empty()) row(242,"Achievements",achievements);
						for (size_t i=0;i<activity.size();i++)
							text(activity[i],43,(achievements.empty()?260:287)+36*i,554,23,blue);
					}
					else if (fields.empty())
					{
						text("The game is still running.",32,258,576,24,ink,true);
						text("Tap Game to return to the touch screen.",32,309,576,22,blue,true);
					}
					else for (size_t i=0;i<fields.size();i++) row(242+44*i,fields[i].label,fields[i].value);
				}
			}
			else if (tab == 1)
			{
				if (lines.empty())
				{
					text("Add a guide beside the game.",30,136,580,25,ink,true);
					text("Use the same filename with .txt or .md",30,190,580,22,blue,true);
				}
				for (int i=0;i<6 && page*6+i<(int)lines.size();++i)
					text(lines[page*6+i],42,88+36*i,554,23,ink);
				button(18,324,146,60,"Previous"); button(476,324,146,60,"Next");
				text(std::to_string(page+1)+" / "+std::to_string(std::max(1,(int(lines.size())+5)/6)),165,324,310,24,ink,true,60);
			}
			else
			{
				for (int y=112;y<=306;y+=32) rect(24,y,592,1,0xc0d4ea);
				rect(61,84,2,228,0xf3adb1);
				if (!paper) paper = be.upload(pad,false);
				if (paper) be.draw(paper,24*k,84*k,592*k,228*k,Color::hex(ink));
				button(18,324,146,60,"Undo"); button(476,324,146,60,"Clear");
				text("This session only",165,324,310,21,blue,true,60);
			}
			if (ultra)
			{
				const char* names[]={"Kirby","Guide","Powers","Chests","Notes","Sketch"};
				const int tabs[]={0,3,4,5,1,2};
				for (int i=0;i<6;++i) button(9+104*i,402,102,68,names[i],tab==tabs[i]);
			}
			else for (int i=0;i<3;++i) button(10+208*i,402,202,68,i==0?"Status":i==1?"Guide":"Sketch",tab==i);
		}
	};
}
std::unique_ptr<OverlayPage> makeGamePage(Overlay& ov, CompLink& link, const std::string& path,
	const std::string& title, const std::string& data, const std::string& assets, const uint8_t* header)
{
	return std::make_unique<GamePage>(ov,link,path,title,data,assets,header);
}
}
