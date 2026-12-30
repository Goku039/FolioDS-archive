// Folio DS. Uses the shared overlay and CompLink. Only file metadata is used for the game record.
#include "game_page.h"
#include "pages.h"
#include "label_center.h"
#include "title_status.h"
#include "kirby.h"
#include "offline_guide.h"
#include "starter_guide.h"
#include "walkthrough.h"
#include "personal_book.h"
#include "route_reader.h"
#include "puzzle_index.h"
#include "spirit_tracks.h"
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
	std::vector<Field> profile(const std::string& data, const std::string& code, int rev, std::string& source, const std::string& firmware)
	{
		if (code.size() != 4 || code.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") != std::string::npos) return {};
		const auto name = "/companions/nds/" + code + "-" + std::to_string(rev) + ".tsv";
		source=data;
		auto file = readLocal(source + name, 4097);
		if (file.empty()) {
			source=firmware;
			file=readLocal(source + name, 4097);
		}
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
		std::string title, code, base, pack, cardRoot, profileRoot, builtins;
		GameHistory history;
		std::string saveTime, resumeTime, engine;
		double lastRecord=-1;
		static std::string date(std::time_t when)
		{
			std::tm tm{};
			char text[32];
			if (when<=0 || !localtime_r(&when,&tm) || !std::strftime(text,sizeof text,"%Y-%m-%d %H:%M",&tm)) return "--";
			return text;
		}
		static std::string fileTime(const std::string& path)
		{
			struct stat st{};
			return !lstat(path.c_str(),&st) && S_ISREG(st.st_mode) && st.st_size>0 ? date(st.st_mtime) : "--";
		}
		void refreshRecord()
		{
			saveTime=resumeTime="--";
			engine=link.attached()?link.raw()->frontend:"";
			if (engine=="bananads" || engine=="BANANADS") engine="BananaDS";
			std::string stem=base.substr(base.find_last_of('/')+1);
			if (stem.empty() || stem=="." || stem=="..") return;
			// Same basenames as run-drastic and run-bananads, including TF2.
			const std::string root=cardRoot+"/../";
			if (engine=="SuperDrastic") {
				saveTime=fileTime(root+"drastic/backup/"+stem+".dsv");
				resumeTime=fileTime(root+"drastic/savestates/"+stem+".resume.dss");
			} else if (engine=="BananaDS") {
				saveTime=fileTime(root+"saves/nds/"+stem+".sav");
				resumeTime=fileTime(root+"states/nds/"+stem+".resume.mst");
			}
			changed=true;
		}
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
		kirby::Live adventure;
		offline::Rules rules;
		status::Plan fieldPlan;
		std::vector<std::string> objective;
		bool guided=false, dropReply=false;
		const starter::Route* route=nullptr;
		int chapter=0;
		walk::Book book;
		walk::PersonalBook personal;
		spirit::Reader tracks;
		const puzzles::Layout* puzzleIndex=nullptr;
		banana::nds::route::Reader signals;
		bool reading() const {
			return !book.pages.empty() && (guided ? tab==3 : tab==1 && lines.empty());
		}
		std::string guideAssets;
		std::unique_ptr<Pages> reader;
		bool swiping = false;
		bool savedInventory() const { return signals && (code=="AZEE" || code=="AZEP"); }
		const char* signalLabel(const char* fallback) const {
			if (code=="AMHP" && revision==1) return "Current room";
			if (book.suggestion && code=="AS2X") return "Highest unlock (estimate)";
			if (book.suggestion) return "Suggested page";
			if (savedInventory()) return "Saved inventory";
			return signals.milestones() ? "Suggested route" : fallback;
		}
		const char* statusLabel() const {
			if (puzzleIndex && puzzleIndex->kind==puzzles::Kind::Zones) return "Scores";
			if (puzzleIndex && puzzleIndex->kind==puzzles::Kind::Scores) return "Stages";
			if (puzzleIndex && puzzleIndex->kind==puzzles::Kind::Stars) return "File 1";
			if (puzzleIndex && puzzleIndex->kind==puzzles::Kind::Medals) return "Medals";
			if (puzzleIndex) return puzzleIndex->kind==puzzles::Kind::Career?"Career":"Puzzles";
			if (signals.milestones()) return "Story";
			if (signals) return code.substr(0,3)=="AMC" ? "Race" : "Status";
			if (tracks.layout) return "Story";
			if (!guided) return "Status";
			if (code=="ASMP") return "Stars";
			if (code=="A2DE") return "World";
			if (code=="C2SE" || code=="C2SP") return "Team";
			return "Status";
		}
		bool guideTab() const { return (ultra || guided) ? tab==3 : tab==1; }
		bool browsing() const
		{
			return route && (guided ? tab==3 && objective.empty() : tab==1 && lines.empty());
		}
		bool guideNavigation() const { return ultra || personal || reading() || browsing() || (!guided && !lines.empty()); }
		void clearLive()
		{
			if (signals) { signals.reset(); ranges=signals.plan(); }
			if (tracks.layout) { tracks.reset(); ranges=tracks.plan(); }
			book.observe({});
			details.clear(); adventure={}; objective.clear(); reported=-1;
			activity.clear(); achievements.clear();
			for (auto& f:fields) f.value="--";
			changed=true;
		}
		void updateRoute(const std::string& reply)
		{
			auto sample=status::readSample(fieldPlan,code,revision,reply);
			std::vector<unsigned> values;
			for (size_t i=0;i<fields.size() && !sample.empty();i++)
			{
				unsigned v=0;
				for (size_t j=0;j<sample[i+1].size();j++) v|=unsigned(sample[i+1][j])<<(j*8);
				if (v>fields[i].limit) { clearLive(); return; }
				values.push_back(v);
			}
			if (values.size()!=fields.size()) { clearLive(); return; }
			for (size_t i=0;i<fields.size();i++)
			{
				auto value=std::to_string(values[i]);
				changed |= fields[i].value!=value;
				fields[i].value=value;
			}
			int index=offline::match(rules,values);
			book.observe(index>=0 ? rules[index].text[0] : "");
			if (index!=reported)
			{
				reported=index; changed=true; objective.clear();
				if (index>=0) objective.assign(rules[index].text.begin(),rules[index].text.end());
			}
		}
		void followLocation(int step)
		{
			if (step != reported && follow && step >= 0) guideStep = step;
			reported = step;
		}
		// A running achievement session can describe a game without a custom reader.
		// Take only the cached status and counts. No network, login or save access.
		void readAchievements()
		{
			activity.clear();
			achievements.clear();
			bcomp_ra state{};
			if (ultra || guided || !fields.empty() || !link.ra(state) || state.state!=BCOMP_RA_ACTIVE) return;
			if (state.total)
				achievements = std::to_string(state.unlocked) + " / " + std::to_string(state.total);
			if (!font) return;
			state.rp[sizeof(state.rp)-1] = 0;
			auto message = textfile::decode(state.rp,false);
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
				// Avoid a whole six-row notes page of whitespace.
				lines.insert(lines.end(),blanks >= 6 ? 1 : blanks,"");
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
			for (const auto& root : {cardRoot,builtins})
				if (tryGuide(root + pack) || (ultra && tryGuide(root + "/companions/nds/YKW.txt")) ||
					((guided || book.pages.empty()) && (code=="AMCE" || code=="AMCP" || code=="AMCJ" || code=="AMCK") &&
					 tryGuide(root + "/companions/nds/AMC.txt"))) return;
			if (!guided && !ultra && book.pages.empty() && !route && code.size()==4) {
				auto path="/companions/nds/books/"+code+".book";
				for (const auto& root : {cardRoot,builtins}) {
					personal=walk::PersonalBook::parse(readLocal(root+path,walk::PersonalBook::limit+1),code);
					if (personal) break;
				}
			}
		}
		void readFields(double now)
		{
			if (fields.empty() && ranges.empty()) return;
			if (link.waiting())
			{
				std::string reply = link.receive();
				if (reply.empty() && link.waiting()) return;
				if (dropReply) dropReply=false;
				else if (puzzleIndex) {
					auto snap=puzzles::read(*puzzleIndex,reply);
					status::Rows rows;
					if (!snap.suggestion.empty()) {
						rows={{"Index","Experimental"},{"Suggestion",snap.suggestion}};
						if (puzzleIndex->kind==puzzles::Kind::Career)
							rows.emplace_back("Events won",std::to_string(snap.cleared)+" / 69");
						else if (puzzleIndex->kind==puzzles::Kind::Medals)
							rows.emplace_back("Medals",std::to_string(snap.cleared)+" / 185");
						else if (puzzleIndex->kind==puzzles::Kind::Zones) {
							rows.emplace_back("Sonic scores",std::to_string(snap.cleared)+" / 21");
							rows.emplace_back("Blaze scores",std::to_string(snap.found)+" / 21");
						}
						else if (puzzleIndex->kind==puzzles::Kind::Scores)
							rows.emplace_back("Clears",std::to_string(snap.cleared)+" / 50");
						else if (puzzleIndex->kind==puzzles::Kind::Stars) {
							rows.emplace_back("File 1 stars",std::to_string(snap.cleared)+" / 96");
							rows.emplace_back("Six-star sets",std::to_string(snap.found)+" / 16");
						}
						else rows.emplace_back("Solved / open set",std::to_string(snap.cleared)+" / "+std::to_string(snap.found));
					} else if (!snap.key.empty()) {
						rows={{"Index","Experimental"},{"Found",std::to_string(snap.found)},
						      {"Solved",std::to_string(snap.cleared)},
						      {"First open",snap.key=="Index"?"None":snap.key.substr(1)}};
					}
					int last=book.current;
					auto prior=book.flags;
					book.observe(snap.key,snap.solved);
					changed |= rows!=details || last!=book.current || prior!=book.flags;
					details=std::move(rows);
				}
				else if (signals) {
					int last=book.current;
					auto prior=book.flags;
					signals.sample(reply,book);
					ranges=signals.plan();
					changed |= last!=book.current || prior!=book.flags;
				}
				else if (tracks.layout) {
					auto mark=tracks.sample(reply);
					changed |= book.flags!=tracks.flags;
					ranges=tracks.plan();
					status::Rows rows;
					if (!mark.empty()) rows={{"Slot",std::to_string(tracks.slot+1)}};
					int last=book.current;
					book.observe(mark,tracks.flags);
					changed |= rows!=details || last!=book.current;
					details=std::move(rows);
				}
				else if (!rules.empty()) updateRoute(reply);
				else if (!ranges.empty())
				{
					kirby::Live next;
					auto rows=status::decode(code,revision,reply,&next);
					changed |= details!=rows || reported!=next.goal || adventure.ability!=next.ability ||
					           adventure.hasChests!=next.hasChests || adventure.chests!=next.chests ||
					           adventure.switches!=next.switches || adventure.room!=next.room;
					details=std::move(rows);
					if (ultra)
					{
						if (next.powerIndex>=0 && next.powerIndex!=adventure.powerIndex) power=next.powerIndex;
						adventure=next; followLocation(adventure.goal);
					}
					else {
						objective=offline::directions(code,details);
						// Floor numbers change inside a dungeon. Match the stable name.
						if (!book.pages.empty()) {
							std::string key;
							if (!details.empty() && details.front().second.rfind("Floor ",0)==0)
								key=details.front().first;
							else if (!objective.empty()) key=objective.front();
							book.observe(key);
						}
					}
				}
				else
				{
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
			}
			if (now - requested < 250) return;
			std::ostringstream out;
			if (!rules.empty()) out << "READ_CORE_MEMORY 23ffe0c 19\n";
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
			if (guideTab()) {
				if (y>=424 && y<476 && x>=18 && x<622) {
					const int tabs[]={0,3,1,2}, kirbyTabs[]={0,3,4,5,1,2};
					return 10+(ultra ? kirbyTabs[(x-18)*6/604] : tabs[(x-18)*4/604]);
				}
				if (x>=512 && y<56) return 3;
				if (y>=346 && y<406 && guideNavigation()) {
					if (x>=18 && x<164) return 4;
					if (x>=476 && x<622) return 5;
					if ((ultra || (reading() && book.tracking)) && x>=183 && x<457) return 7;
				}
				return -1;
			}
			if (x>=485 && y<65) return 3;
			if (ultra)
			{
				if (y>=402 && y<470 && x>=8 && x<632)
				{
					const int tabs[]={0,3,4,5,1,2};
					return 10+tabs[(x-8)/104];
				}
				if (tab==5 && y>=134 && y<310 && x>=24 && x<616)
					return 20+((y-134)/44)*2+(x>=320);
			}
			if (!ultra && y>=402 && y<470 && x>=8 && x<632)
			{
				const int tabs[]={0,3,1,2};
				return 10+tabs[(x-8)/156];
			}
			if (!ultra && tab==3) return -1;
			if (tab==1 && lines.empty()) return -1;
			if (tab && y >= 322 && y < 389 && (x < 164 || x >= 476)) return x < 164 ? 4 : 5;
			if (tab == 2 && x >= 24 && x < 616 && y >= 84 && y < 312) return 6;
			return -1;
		}
	public:
		GamePage(Overlay& ov, CompLink& cl, const std::string& file, const std::string& name, const std::string& data,
			const std::string& assets, const uint8_t* header, GameHistory stats, const std::string& firmware) : overlay(ov), link(cl), title(cartridgeTitle(file,header,name)), code((const char*)header+12,4),
			base(file.substr(0, file.find_last_of('.'))), builtins(firmware), history(stats), fields(profile(data, code, header[30], profileRoot, firmware)), k(ov.scale())
		{
			if (code.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") != std::string::npos) code = "NDS";
			else pack = "/companions/nds/" + code + "-" + std::to_string(header[30]) + ".txt";
			guideAssets = assets;
			cardRoot = data;
			ultra = kirby::matches(code);
			route = starter::lookup(code);
			if (ultra) { title="Kirby Super Star Ultra"; tab=3; }
			revision = header[30];
			if (fields.empty()) {
				tracks.select(code,revision);
				ranges=tracks.layout ? tracks.plan() : status::plan(code,revision);
			}
			else if (!ultra && !pack.empty())
			{
				auto file=pack.substr(0,pack.size()-4)+".steps";
				// A card override may change the field order. Never mix packs.
				rules=offline::parse(readLocal(profileRoot+file,65537),fields.size());
				if (!rules.empty())
				{
					fieldPlan.push_back({0x023ffe0c,19});
					for (const auto& f:fields) fieldPlan.push_back({f.address,f.width});
				}
			}
			guided=!ultra && (!ranges.empty() || !rules.empty());
			if (!ultra) for (const auto& entry:walk::catalog) {
				if (code!=entry.code) continue;
				bool tracking=guided && walk::supports(entry,revision) &&
					(rules.empty() || profileRoot==firmware);
				std::string file=firmware+"/companions/nds/"+entry.file;
				if (file==firmware+"/companions/nds/ASMP-0.steps") {
					if (tracking) book=walk::missions(rules,true);
					else if (!guided) book=walk::missions(offline::parse(readLocal(file,65537),3),false);
				}
				else book=walk::parse(readLocal(file,262145),tracking);
				if (!guided && fields.empty() && walk::supports(entry,revision) && !book.pages.empty()) {
					if ((puzzleIndex=puzzles::find(code,revision))) {
						ranges=puzzles::plan(*puzzleIndex);
						guided=book.tracking=true;
						break;
					}
					auto path=firmware+"/companions/nds/"+code+"-"+std::to_string(revision)+".track";
					signals=banana::nds::route::parse(readLocal(path,65537),code,revision,book);
					if (signals) {
						ranges=signals.plan();
						guided=book.tracking=true;
					}
				}
				break;
			}
			if (code=="ASMP" && !revision) title="Super Mario 64 DS";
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
			clearLive();
			swiping = false;
			if (link.waiting()) (void)link.receive();
			dropReply=link.waiting();
			lastRecord=-1;
		}
		bool tick(double now) override
		{
			if (!overlay.shown()) return false;
			if (!ultra && !guided && tab==3 && (lastRecord<0 || now-lastRecord>=2000 ||
			    (!link.attached() && !engine.empty())))
			{
				refreshRecord(); lastRecord=now;
			}
			if (!link.attached() && sampled>=0)
			{
				clearLive(); sampled=-1;
			}
			if ((tab == 0 || ultra || guided) && link.attached())
			{
				readFields(now);
				if (sampled < 0 || now - sampled >= 1000)
				{
					readAchievements();
					auto count = __atomic_load_n(&link.raw()->frames, __ATOMIC_RELAXED);
					if (sampled >= 0 && count >= frames)
						fps = std::to_string((int)std::lround((count - frames) * 1000.0 / (now - sampled)));
					char s[40];
					const auto seconds = (unsigned)(count / 59.8261);
					snprintf(s, sizeof s, "%02u:%02u:%02u", seconds/3600, seconds/60%60, seconds%60);
					elapsed = s; frames = count; sampled = now; changed = true;
				}
			}
			if (reader && guideTab() && reader->update(now)) changed = true;
			const bool repaint = changed; changed = false; return repaint;
		}
		void touch(const Touch& t) override
		{
			int x = int(t.x / k), y = int(t.y / k), at = target(x,y);
			if (t.type==Touch::DOWN) swiping = reader && guideTab() && y>=56 && y<(guideNavigation()?342:418);
			if (swiping) {
				if (t.type==Touch::DOWN) reader->touchDown(t.x,t.y,t.ms);
				else if (t.type==Touch::MOVE) reader->touchMove(t.x,t.y,t.ms);
				else { reader->touchUp(t.x,t.y,t.ms); swiping=false; }
				changed=true;
				return;
			}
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
					if (which<60 && !adventure.hasChests) found ^= uint64_t(1)<<which;
				}
				else if (at < 3 || at>=10)
				{
					tab = at>=10 ? at-10 : at;
					if (tab == 0) sampled = -1;
					if (!ultra && !guided && tab==3) lastRecord=-1;
					if (tab == 1 && !loaded) readGuide();
				}
				else if (at == 3) close = true;
				else if (at == 7 && reading()) book.resume();
				else if (at == 7)
				{
					follow=true;
					if (reported>=0) guideStep=reported;
				}
				else if (guideTab() && personal) personal.move(at==4?-1:1);
				else if (reading()) book.move(at==4?-1:1);
				else if (browsing()) chapter=at==4?0:1;
				else if (tab==3 && ultra)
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
			if (!guideTab()) {
				rect(0,0,640,480,0xf5f6f7);
				for (int x=0;x<640;x+=40) rect(x,0,2,480,0xc8cacf);
				for (int y=0;y<480;y+=8) rect(0,y,640,1,0xd9dbde);
				rect(0,0,640,65,blue); rect(0,0,640,4,0x9ab7c9);
				text(title,20,0,444,27,white,true,65); button(486,5,148,55,"Game");
				const int extra = !browsing() && (!tab || (!ultra && tab==3) || (tab==1 && lines.empty())) ? 72 : 0;
				rect(17,76,606,239+extra,ink); rect(20,79,600,233+extra,white);
			}
			if (!ultra && !guided && tab==3)
			{
				rect(20,79,600,53,0xe0ebf4);
				text((pack.empty()?"DS game":code+" / Rev. "+std::to_string(revision))+
				     (engine.empty()?"":"     "+engine),30,79,580,25,ink,true,53);
				auto record=[&](int y,const char* label,const std::string& value) {
					text(label,38,y,255,22,ink,false,38);
					text(value,298,y,304,22,blue,true,38);
				};
				record(138,"Previous sessions",std::to_string(history.plays));
				record(176,"Previous play time",std::to_string(history.seconds/3600)+" h "+std::to_string(history.seconds/60%60)+" min");
				record(214,"Last played",date(history.last));
				record(252,"Save file modified",saveTime);
				record(290,"Resume file modified",resumeTime);
				rect(35,334,570,2,0xc5c9d0);
				text("Story tracking unavailable for this release.",24,336,592,21,ink,true,45);
			}
			else if (guideTab())
			{
				// Reuse Pokémon's goal, instruction rows and scroll behaviour.
				// Only a matching reader may describe the current location.
				GameGuide guide;
				guide.navigation=guideNavigation();
				std::string position;
				if (ultra) {
					const auto& g=kirby::goals[guideStep];
					bool done=adventure.switches>=0 && ((guideStep==5 && (adventure.switches&1)) ||
						  (guideStep==7 && (adventure.switches&2)));
					std::string next=done?"This trial room is open.":g.next;
					if (adventure.hasChests && reported==guideStep && guideStep>=12 && guideStep<=15)
					{
						const int first[]={0,13,29,45,60};
						int area=guideStep-12, n=first[area];
						while (n<first[area+1] && ((adventure.chests>>n)&1)) ++n;
						next=n==first[area+1]?"All chests in this area collected.":
							std::string("Still missing here: ")+kirby::treasures[n];
					}
					guide.road.viewing=guideStep;
					guide.road.current=reported;
					for (const auto& stage:kirby::goals)
						guide.road.stops.push_back({std::string(stage.mode)+" / "+stage.place});
					guide.browse=[this](int n){ follow=false; guideStep=n; };
					guide.goal=g.place;
					guide.context=std::string(g.mode)+"    "+std::to_string(guideStep+1)+" / "+std::to_string(kirby::count);
					guide.steps={next,done?"Return to the main route.":g.tip,done?"Take the exit to the next stage.":g.after};
				} else if (personal) {
					guide.goal=personal.titles[personal.page];
					position=std::to_string(personal.page+1)+" / "+std::to_string(personal.body.size());
					guide.context="Local guide   /   "+position;
					guide.steps={personal.body[personal.page]};
					personal.road(guide.road);
					guide.browse=[this](int i) {
						if (i>=0 && i<int(personal.jumps.size())) personal.page=personal.jumps[i];
					};
				} else if (reading()) {
					const auto& row=book.pages[book.selected];
					guide.goal=row[0];
					auto skip=book.road(guide.road);
					guide.browse=[this](int n){ book.move(n-book.selected); };
					guide.steps=book.visible(skip);
					position=std::to_string(book.selected+1)+" / "+std::to_string(book.pages.size());
					guide.suggestion=puzzleIndex!=nullptr || book.suggestion;
					if (!book.following()) guide.context="Browse manually";
					else if (puzzleIndex && puzzleIndex->kind!=puzzles::Kind::Layton && details.size()>=2)
						guide.context=details[1].second;
					else if (puzzleIndex) {
						auto index=book.index.find("Index");
						guide.context=index!=book.index.end() && index->second==book.selected?"Puzzle index":"First open puzzle";
					} else guide.context=signals?signalLabel("Current event"):tracks.layout?"Saved progress":code=="ASMP"?"Selected mission":"Current area";
					if (book.following() && !details.empty() && details.front().second.rfind("Floor ",0)==0)
						guide.context+="   "+details.front().second;
					guide.context+="   /   "+position;
				} else if (browsing()) {
					const auto& step=route->pages[chapter];
					guide.road.viewing=chapter;
					for (const auto& page:route->pages) guide.road.stops.push_back({page.title});
					guide.browse=[this](int n){ chapter=n; };
					guide.goal=step.title;
					guide.context="Opening guide   /   Browse manually";
					guide.steps={step.first,step.second,step.third};
					position=chapter?"2 / 2":"1 / 2";
				} else if (guided && objective.size()>=4) {
					guide.goal=objective.front();
					guide.context="Based on the current game location";
					guide.steps.assign(objective.begin()+1,objective.end());
				} else if (guided) {
					guide.goal="Waiting for a known location";
					guide.context="No matching objective yet";
					guide.steps={"Enter a stage or resume playing.","See Notes for offline tips."};
				} else if (!lines.empty()) {
					guide.goal="Offline guide";
					guide.context="Browse manually   /   Page "+std::to_string(page+1);
					for (int i=page*6;i<(int)lines.size() && i<page*6+6;i++)
						if (!lines[i].empty()) guide.steps.push_back(lines[i]);
					if (guide.steps.empty()) guide.steps.push_back("Continue to the next page.");
					position=std::to_string(page+1)+" / "+std::to_string((lines.size()+5)/6);
				} else {
					guide.goal="Saving and returning to play";
					guide.context="No story guide for "+code+" (rev "+std::to_string(revision)+")";
					guide.steps={"Save from the game menu when possible.","Wait for saving to finish before exiting.",
					             "Use the same emulator to reload a save state."};
				}
				if (!reader) {
					reader=std::make_unique<Pages>(&overlay.backend(),1,overlay.width(),overlay.height(),guideAssets,true);
					reader->setCorner(overlay.width()-int(53*k),0,int(53*k),int(53*k));
					reader->show(Page::GUIDE);
				}
				if (ultra) guide.tabs={"Kirby","Guide","Powers","Chests","Notes","Sketch"};
				else guide.tabs={statusLabel(),guided?"Guide":"Record",guided?"Notes":"Guide","Sketch"};
				guide.selected=(ultra || guided) ? 1 : 2;
				reader->drawGameGuide(guide);
				if (guide.navigation) {
					button(18,346,146,60,"Previous"); button(476,346,146,60,"Next");
					if (ultra) button(183,346,274,60,follow ? (reported>=0?(code=="YKWJ"?"Following offline":"Following (test)"):"Browse guide") : "Follow game",follow);
					else if (reading() && book.tracking)
						button(183,346,274,60,book.paused?"Follow game":book.following()?"Following offline":"No live match",book.following());
					else if (!reading()) text(position,165,346,310,23,blue,true,60);
				}
				return;
			}
			else if (ultra && tab>=4)
			{
				rect(20,79,600,51,0xe0ebf4);
				button(18,324,146,60,"Previous"); button(476,324,146,60,"Next");
				if (tab==4)
				{
					const auto& info=kirby::powers[power];
					text((power==adventure.powerIndex?"Equipped  /  ":"")+std::string(info.name),32,79,576,26,ink,true,51);
					text("Helper",38,137,150,23,blue,false,46); text(info.helper,202,137,395,24,ink,false,46);
					text("Planet",38,186,150,23,blue,false,46); text(info.where,202,186,395,24,ink,false,46);
					rect(36,238,568,2,0xc5c9d0);
					text(info.tip,36,243,568,21,ink,true,62);
					text(std::to_string(power+1)+" / 19",165,324,310,24,ink,true,60);
				}
				if (tab==5)
				{
					uint64_t marked=adventure.hasChests?adventure.chests:found;
					int total=0;
					for (auto n=marked;n;n>>=1) total+=int(n&1);
					text(adventure.hasChests?"In game":"Manual checklist",38,79,300,23,ink,false,51);
					text(std::to_string(total)+" / 60 marked",326,79,272,22,blue,true,51);
					for (int i=0;i<8 && chest*8+i<60;i++)
					{
						int n=chest*8+i, x=29+296*(i%2), y=134+44*(i/2);
						bool checked=(marked>>n)&1;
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
					text(reported<0?"Stage unavailable":kirby::goals[reported].mode,38,248,564,23,ink,true);
					if (!adventure.ability.empty()) row(304,"Ability",adventure.ability);
				}
				else if (live && signals) {
					rect(20,79,600,53,0xe0ebf4);
					row(90,"Game card",code);
					text(book.current<0?"No live match":signalLabel("Following offline"),30,160,580,23,ink,true);
					text(book.current<0?"Browse the Guide or resume play.":book.pages[book.current][0],
						30,204,580,24,0x305980,true);
					if (savedInventory()) text("Save in the game to refresh the Guide.",30,290,580,21,ink,true);
				}
				else if (live && tracks.layout && book.current>=0) {
					rect(20,79,600,53,0xe0ebf4);
					row(90,"Save slot",std::to_string(tracks.slot+1));
					text("Last saved milestone",30,160,580,23,ink,true);
					text(book.pages[book.current][0],30,204,580,24,0x305980,true);
					text("Save in the game to refresh the Guide.",30,290,580,21,ink,true);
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
					rect(20,79,600,53,0xe0ebf4);
					text("No notes for "+code+" (rev "+std::to_string(revision)+")",30,79,580,25,ink,true,53);
					text("1. Save inside the game when possible.",35,151,575,22,ink);
					text("2. Let saving finish before you exit.",35,198,575,22,ink);
					text("3. Load states with the same emulator.",35,245,575,22,ink);
					text("Tap Game to return to play.",30,323,580,23,blue,true,60);
				}
				else {
					for (int i=0;i<6 && page*6+i<(int)lines.size();++i)
						text(lines[page*6+i],42,88+36*i,554,23,ink);
					button(18,324,146,60,"Previous"); button(476,324,146,60,"Next");
					text(std::to_string(page+1)+" / "+std::to_string(std::max(1,(int(lines.size())+5)/6)),165,324,310,24,ink,true,60);
				}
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
			else
			{
				const char* names[]={statusLabel(),guided?"Guide":"Record",guided?"Notes":"Guide","Sketch"};
				const int tabs[]={0,3,1,2};
				for (int i=0;i<4;i++) button(9+156*i,402,152,68,names[i],tab==tabs[i]);
			}
		}
	};
}
std::unique_ptr<OverlayPage> makeGamePage(Overlay& ov, CompLink& link, const std::string& path,
	const std::string& title, const std::string& data, const std::string& assets, const uint8_t* header, GameHistory history, const std::string& firmware)
{
	return std::make_unique<GamePage>(ov,link,path,title,data,assets,header,history,firmware);
}
}
