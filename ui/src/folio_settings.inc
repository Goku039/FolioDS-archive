// Included inside namespace banana. These shortcuts share the stock Item objects,
// their validation, and the existing settings and recovery handlers.
namespace {
struct DsEntry { const char* name; const char* dest; const char* icon; };
struct DsGroup { const char* label; uint32_t tint; std::vector<DsEntry> rows; };
const DsGroup dsGroups[] = {
	{"Options",0xc51967,{{"Language","@language","book"},{"Quick resume","@quick_resume","cart"},{"Screens","Screens","picture"}}},
	{"Clock",0x1754d4,{{"Time zone","@timezone","recent"},{"Date format","@date_format","book"},{"Clock format","@clock","recent"}}},
	{"User",0x17ac32,{{"User name","@ds_name","nds"},{"Color","#color","picture"},{"Birthday","#birth","star"},{"Message","#message","book"}}},
	{"Touch Screen",0xd49d00,{}},
	{"Games",0x6b47af,{{"Nintendo DS","Nintendo DS","nds"},{"SuperDrastic","SuperDrastic","cart"},{"BananaDS","BananaDS","nds"},{"DS buttons","DS buttons","gamepad"},{"Other systems","Other systems","gba"}}},
	{"Display & audio",0x008796,{{"Screens","Screens","picture"},{"Sound","Sound","music"},{"Look & sound","Look & sound","gear"},{"Cartridge scans","Scrape artworks","picture"}}},
	{"Connections",0xd76223,{{"Network","Network","phone"},{"Bluetooth","Bluetooth","phone"},{"File sharing","File sharing","files"},{"Home server","Home server","computer"}}},
	{"Device",0x4f627e,{{"System","System","gear"},{"Sleep & power","Sleep & power","moon"},{"Save Manager","@folio_saves","cart"},{"Recovery","Recovery","tools"},{"Updates","Updates","computer"},{"Power","Power","moon"}}}
};
const uint32_t dsPalette[] = {0x62849b,0xb84b00,0xf31217,0xf386fc,0xff9100,0xf2c400,0x9bdf00,0x00c900,
	0x009c3b,0x00a993,0x00aeef,0x0058ed,0x070992,0x8d10ca,0xd518dc,0xf91b85};
int birthdayDays(int month) {
	static const int days[] = {31,29,31,30,31,30,31,31,30,31,30,31};
	return days[month-1];
}
const int dsTargets[][2] = {{78,78},{558,398},{320,240},{45,140},{595,140},{45,355},{595,355}};

// Sixteen-pixel, monochrome sprites on the two distinct sets of tile colors.
void dsBadge(folio::Paper& p,int id,float x,float y,bool active)
{
	static const uint16_t glyph[][16] = {
		{0,0x1800,0x4c00,0x6600,0x7e00,0x7e00,0x3f00,0x1f80,0x03c0,0x01e0,0xf0,0x78,0x3c,0x1c,8,0},
		{0,0x0ffe,0x0ffe,0x0802,0x0ffe,0x0aaa,0x3e02,0x7f2a,0x7782,0x77fe,0x73c0,0x79c0,0x7fc0,0x3f80,0x1f00,0},
		{0,0x07e0,0x0810,0x1008,0x1008,0x1008,0x0810,0x0810,0x1008,0x2004,0x4002,0x4002,0x4002,0x4002,0x7ffe,0},
		{0x180,0x180,0x180,0x180,0xff0,0x990,0x990,0xffff,0xffff,0x990,0x990,0xff0,0x180,0x180,0x180,0x180},
		{0,0,0,0x1ff8,0x3ffc,0x37ec,0x77fe,0x41b6,0x77fe,0x77ee,0x7ffe,0x7c3e,0x781e,0x300c,0,0},
		{0,0x001e,0x01fe,0x07fe,0x0606,0x0606,0x0606,0x0606,0x0606,0x063e,0x067e,0x3e7e,0x7e3c,0x7e00,0x3c00,0},
		{0,0,0x07e0,0x3ffc,0x781e,0x6006,0x07e0,0x1ff8,0x1818,0,0x03c0,0x07e0,0,0x0180,0x0180,0},
		{0,0x1ff8,0x1008,0x13c8,0x13c8,0x13c8,0x1008,0x1ff8,0x3ffc,0x2004,0x2bdd,0x3bc4,0x2bd4,0x2004,0x3ffc,0}
	};
	p.panel(x,y,120,120,dsGroups[id].tint,active);
	for(int j=0;j<16;++j) for(int i=0;i<16;++i)
		if(glyph[id][j] & (0x8000>>i)) p.rect(x+20+5*i,y+20+5*j,5,5,0xffffff);
}
}

bool Settings::dsArt(const std::string& name,float x,float y,float w,float h,float alpha)
{
	std::string key="classic-"+name;
	const auto& icons=rnds::themeFiles.icons;
	auto file=icons.find(key);
	if(file==icons.end()) return false;
	auto it=cache.find(key);
	if(it==cache.end()) {
		auto b=rnds::decodeFile(file->second);
		Cached c;
		if(!b.empty()) c.tex=be->upload(b,false);
		it=put(key,c,b);
	}
	const Cached& entry=keep(it);
	if(!entry.tex) return false;
	be->draw(entry.tex,std::round(X(x)),std::round(X(y)),std::round(X(w)),std::round(X(h)),Color(1,1,1,alpha));
	return true;
}

// Hit tests and drawing share the same positions, including the mirrored right branches.
static std::pair<int,int> dsCell(int id,int i)
{
	if(id==1 && i==2) return {320,180}; // Time, to the right of Alarm
	if(id==2 && i==3) return {440,180}; // Message
	static const int columns[][3]={{0,1,2},{1,0,2},{2,1,3},{3,2,1}};
	return {80+120*columns[id%4][i/2], i%2?60:180};
}

void Settings::dsClassicGroups()
{
	const int id=4*dsTab+dsTile;
	auto& group=dsGroups[id];
	const std::string key=std::to_string(id);
	const bool root=dsChild<0;
	folio::Paper p{*be,s};
	beginScreen(0);
	p.grid();
	if(drawFolioClock) drawFolioClock();
	if(root && !dsTab && id==3)
		dsHeader("Settings","Touch Screen","Calibrate the Touch Screen.",false);
	else if(!root && id==5 && dsChild==3)
		dsHeader("Folio   /   Display & audio","Cartridge scans","Find DS cartridge fronts over Wi-Fi.",false);
	else if(root && !dsTab) dsArt("help-"+key,0,320,640,160);
	else {
		std::string info=root?"root-"+std::to_string(dsTile):"help-"+key;
		if(!root && dsTab) info+="-"+std::to_string(dsChild);
		dsArt(info,0,320,640,160);
	}
	be->endScreen();
	beginScreen(1);
	dsArt("grid",0,0,640,480);
	dsBand(0);
	if(root) {
		for(int i=0;i<2;++i) {
			float x=305+20*i;
			p.rect(x-2.5f,22.5f,15,15,0x555555);
			p.rect(x,25,10,10,i==dsTab?0xffffff:dsTint());
		}
		if(dsTab) dsKey("L","DS",20,7.5f,150);
		else dsKey("R","Folio",460,7.5f,150);
	}
	dsBand(420);
	dsKey("B",root?"Home":"Go back",80,427.5f,200);
	dsKey("A","Select",360,427.5f,200);
	float slide=dsSlide*dsSlide*(3-2*dsSlide);
	for(int t=0;t<2;++t) for(int i=0;i<4;++i) {
		float x=80+120*i+std::round((t-slide)*640);
		if(x<=-120 || x>=640) continue;
		dsArt("badge-"+std::to_string(i+t*4),x,300,120,120,1-.82f*dsSpread);
	}
	if(dsSpread>0) for(int i=0;i<(int)group.rows.size();++i) {
		auto [cx,cy]=dsCell(id,i);
		float x=(80+120*dsTile)*(1-dsSpread)+cx*dsSpread;
		float y=300+(cy-300)*dsSpread;
		dsArt("child-"+key+"-"+std::to_string(i),x,y,120,120);
	}
	// Draw selection last so adjacent opaque cells cannot cover its corners.
	if(root) dsFocus(80+120*dsTile+std::round((dsTab-slide)*640),300,120,120);
	else if(dsSpread>0) {
		auto [cx,cy]=dsCell(id,dsChild);
		dsFocus((80+120*dsTile)*(1-dsSpread)+cx*dsSpread,300+(cy-300)*dsSpread,120,120);
	}
	dsReveal(); be->endScreen();
}

void Settings::dsCenter(const std::string& value,float cx,float cy,float width,float size,uint32_t rgb)
{
	auto ink = Color::hex(rgb);
	float w = text(value,true,size,0,0,ink,false,0,true);
	while(w>width && size>15) {
		size=std::max(15.f,std::min(size-1,std::floor(size*width/w)));
		w=text(value,true,size,0,0,ink,false,0,true);
	}
	if(w>width) {
		auto clipped=fit(value,true,size,width);
		w=text(clipped,true,size,0,0,ink,false,0,true);
		text(clipped,true,size,cx-w/2,cy,ink,false,0,false,true);
	} else text(value,true,size,cx-w/2,cy,ink,false,0,false,true);
}

void Settings::dsBars(const std::string& title,const std::string& back,const std::string& next)
{
	folio::Paper p{*be,s};
	p.rect(0,0,640,60,dsClassic()?dsTint():rnds::accent.base);
	p.rect(0,58,640,2,0x353535);
	p.rect(0,420,640,60,dsClassic()?dsTint():rnds::accent.base);
	p.rect(0,420,640,2,0x353535);
	dsCenter(title,320,29,580,34,0xffffff);
	for(int i=0;i<2;++i) {
		float x = i ? 360 : 80;
		p.panel(x,427,200,46,0xf0f0f0);
		std::string label=i?next:back;
		if(label.size()>4 && label[1]==' ') {
			// Center the key and the word as a unit, with the letter on the disk's center.
			auto word=label.substr(4);
			float width=text(word,true,29,0,0,Color::hex(0),false,0,true);
			float cx=x+95-std::min(125.f,width)/2;
			for(int j=-6;j<=6;++j) {
				float half=std::round(std::sqrt(42.25f-j*j))*2.5f;
				p.rect(cx-half,448.75f+j*2.5f,half*2,2.5,0x272727);
			}
			dsCenter(label.substr(0,1),cx,450,26,25,0xffffff);
			dsCenter(word,cx+25+std::min(125.f,width)/2,450,125,29);
		} else dsCenter(label,x+100,450,182,30);
	}
}

Settings::Result Settings::dsPressGroups(Key k)
{
	if(dsApp==1 || dsApp==2) return dsAppKey(k);
	if(dsEdit) return dsPressEditor(k);
	if(k==Key::START || (k==Key::B && dsChild<0)) { mOpen=false; return CLOSED; }
	if(k==Key::B) { dsChild=-1; return MOVED; }
	if(k==Key::Y) { openPower(); return MOVED; }
	if(k==Key::L || k==Key::R) {
		if(dsChild>=0 || dsTab==(k==Key::R)) return NONE;
		dsTab=k==Key::R;
		dsTile=0;
		return MOVED;
	}
	auto& g=dsGroups[4*dsTab+dsTile];
	int& pos=dsChild<0 ? dsTile : dsChild;
	int count=dsChild<0 ? 4 : (int)g.rows.size();
	if(k==Key::LEFT||k==Key::RIGHT||k==Key::UP||k==Key::DOWN) {
		const int dx=(k==Key::RIGHT)-(k==Key::LEFT);
		const int dy=(k==Key::DOWN)-(k==Key::UP);
		auto cell=[&](int i) -> std::pair<int,int> {
			if(dsChild<0) return {i,0};
			if(dsClassic()) return dsCell(4*dsTab+dsTile,i);
			return {i%2,i/2};
		};
		auto [x,y]=cell(pos);
		int best=pos, distance=10000;
		for(int i=0;i<count;i++) {
			auto [u,v]=cell(i);
			int along=(u-x)*dx+(v-y)*dy;
			if((u-x)*dy!=(v-y)*dx || along<=0 || along>=distance) continue;
			best=i; distance=along;
		}
		if(best==pos) return NONE;
		pos=best; return MOVED;
	}
	if(k!=Key::A) return NONE;
	if(dsChild<0) {
		if(g.rows.empty()) dsLoad(3);
		else dsChild=0;
		return MOVED;
	}
	// The classic Clock art depicts Alarm, Date and Time. The format and
	// time zone rows remain available under Folio settings.
	prepareRows();
	if(dsClassic() && !dsTab && dsTile==1) {
		dsLoad(dsChild==0?6:dsChild==1?4:5);
		return MOVED;
	}
	std::string to=g.rows[dsChild].dest;
	if(to=="Scrape artworks") returnTo.erase("sys_boxart");
	if(to=="#message") {
		std::string saved=getConfValue(data+"/folio-profile.conf","message","");
		if(saved.size()<2 || saved.size()>106 || rnds::utf8to32(saved).size()>28 || saved.front()!='|' || saved.back()!='|') saved="||";
		startEntry(ENTRY_DS_MESSAGE,"Personal message","26 characters at most",LIST,saved.substr(1,saved.size()-2));
		entryHelp="START saves. SELECT cancels. Save an empty message to clear it.";
		return MOVED;
	}
	if(to[0]=='#') { dsLoad(to=="#color"?1:2); return MOVED; }
	if(to[0]=='@') {
		for(int j=0;j<(int)items.size();++j) if(items[j].key==to.substr(1)) {
			if(dsClassic() && to=="@ds_name") {
				startEntry(ENTRY_DS_NAME,"User Name","10 characters at most",LIST,dsName());
				return MOVED;
			}
			if(dsClassic() && to=="@quick_resume" && items[j].values.size()==2) {
				// Start-up controls how an already played DS game opens.
				// Reuse the existing emulator preference without writing a draft.
				sel=j; dsEdit=7; dsField=items[j].at; return MOVED;
			}
			if(dsClassic() && to=="@language") { openLangPick(false); return MOVED; }
			inGroups=false; sel=j; top=std::max(groupStart(groupOf(j)),j-2); armed=-1;
			return items[j].kind==Item::PAGE || items[j].key=="language" ? press(Key::A) : MOVED;
		}
		// A single-language installation has no menu language row.
		if(to=="@language") { openSection("Nintendo DS"); return MOVED; }
	} else openSection(to);
	if(inGroups) openSection("System");
	return MOVED;
}

Settings::Result Settings::dsTouchGroups(float x,float y)
{
	if(dsEdit) return dsTouchEditor(x,y);
	bool classic=rnds::themeFiles.icons.count("classic-grid");
	if(classic && y<60) {
		float left=dsTab?20:460;
		if(dsChild<0 && x>=left && x<left+150) return dsPressGroups(dsTab?Key::L:Key::R);
		return NONE;
	}
	if(y<60 && ((!dsTab && x>350)||(dsTab && x<290))) return dsPressGroups(dsTab?Key::L:Key::R);
	if(y>=420 && x>=80 && x<=560 && std::abs(x-320)>=40) return dsPressGroups(x<320?Key::B:Key::A);
	if(y>=300 && y<420 && x>=80 && x<560) {
		if(classic && dsChild>=0) return NONE; // dimmed parent row
		dsTile=int(x-80)/120; dsChild=-1; return dsPressGroups(Key::A);
	}
	if(classic && dsChild>=0) {
		int id=dsTab*4+dsTile;
		for(int i=0;i<(int)dsGroups[id].rows.size();++i) {
			auto [cx,cy]=dsCell(id,i);
			if(x>=cx && x<cx+120 && y>=cy && y<cy+120) { dsChild=i; return dsPressGroups(Key::A); }
		}
		return NONE;
	}
	if(dsChild>=0 && x>=64 && x<576 && y>=72 && y<294) {
		int hit=int(y-72)/74*2+int(x>=320);
		if(hit<(int)dsGroups[dsTab*4+dsTile].rows.size()) { dsChild=hit; return dsPressGroups(Key::A); }
	}
	return NONE;
}

void Settings::dsDrawGroups()
{
	if(dsApp==1 || dsApp==2) { dsDrawApp(); return; }
	if(dsEdit) { dsDrawEditor(); return; }
	advance(); aGroup=-1;
	if(rnds::themeFiles.icons.count("classic-grid")) { dsClassicGroups(); return; }
	const int id=4*dsTab+dsTile;
	auto& g=dsGroups[id];
	folio::Paper p{*be,s};
	beginScreen(0);
	p.grid();
	if(drawFolioClock) drawFolioClock();
	p.panel(0,360,120,120,0xeeeef1);
	if(dsChild<0) iconCentred("gear",60,372,3);
	else dsBadge(p,id,0,360,false);
	p.rect(120,360,520,42,0xd7d7d7);
	p.rect(120,402,520,78,0x282828);
	text(dsTab?"Settings  /  Folio":"Settings",true,29,130,364,Color::hex(0x222222));
	text(g.label,true,30,130,405,Color::hex(0xffffff));
	text(dsChild<0 ? (id==3?"Test stylus accuracy.":"Select a setting to change.") : g.rows[dsChild].name,
		true,27,130,440,Color::hex(0xffffff));
	be->endScreen();
	beginScreen(1);
	p.grid();
	for(int i=1;i<8;++i) p.rect(i*80,60,2.5,360,0xbababa);
	for(int j=1;j<3;++j) p.rect(0,60+120*j,640,2.5,0xbababa);
	dsBars("",dsChild<0?"B   Home":"B   Go back","A   Select");
	float hx=dsTab?20:360;
	p.panel(hx,7,260,46,0xefefef);
	dsCenter(dsTab?"L   DS Settings":"Folio   R",hx+130,30,235,31);
	float slide=dsSlide*dsSlide*(3-2*dsSlide);
	for(int t=0;t<2;++t) for(int i=0;i<4;++i) {
		float x=80+120*i+std::round((t-slide)*640);
		if(x>-120 && x<640) dsBadge(p,i+t*4,x,300,t==dsTab && i==dsTile);
	}
	if(dsChild>=0) for(int i=0;i<(int)g.rows.size();++i) {
		float x=64+256*(i%2), y=72+74*(i/2);
		p.panel(x,y,255,70,0xf6f6f6,i==dsChild);
		p.rect(x+9,y+10,6,50,g.tint);
		dsCenter(g.rows[i].name,x+131,y+35,215,29);
	}
	be->endScreen();
}

int Settings::dsDays() const
{
	int y=dsDigits[2],m=dsDigits[0];
	if(m==2 && !(y%4==0 && (y%100!=0 || y%400==0))) return 28;
	return birthdayDays(m);
}

void Settings::dsNumber(int value,int digits,int middle,int y,int scale)
{
	static const char* glyphs[]={"75557","26227","71747","71717","55711","74717","74757","71111","75757","75717"};
	folio::Paper p{*be,s};
	int x=middle+(4*digits-1)*scale/2-3*scale;
	for(int i=0;i<digits;i++,x-=4*scale,value/=10)
		for(int j=0;j<5;++j) for(int col=0;col<3;++col)
			if((glyphs[value%10][j]-'0')&(4>>col)) p.rect(x+col*scale,y+j*scale,scale,scale,0xffffff);
}

void Settings::dsLoad(int mode)
{
	dsEdit=mode; dsField=dsTarget=0;
	if(!mode && page!=SETUP) return;
	if(dsClassic()) dsStoredColor=std::clamp(atoi(getConfValue(data+"/settings.conf","folio_color","0").c_str()),0,15);
	if(mode==6) {
		auto alarm=folio::Alarm::parse(getConfValue(data+"/settings.conf","folio_alarm",""));
		dsDigits[0]=alarm.hour;
		dsDigits[1]=alarm.minute;
		dsDigits[2]=alarm.enabled;
		dsClockError=false;
		return;
	}
	if(mode==4 || mode==5) {
		time_t epoch=time(nullptr);
		struct tm local{};
		localtime_r(&epoch,&local);
		dsClockError=false;
		dsDigits[0]=mode==4?local.tm_mon+1:local.tm_hour;
		dsDigits[1]=mode==4?local.tm_mday:local.tm_min;
		dsDigits[2]=std::clamp(1900+local.tm_year,2000,2099);
		std::copy_n(dsDigits,3,dsOriginal);
		return;
	}
	auto read=[&](const char* key,int lo,int hi) {
		int value=atoi(getConfValue(data+"/settings.conf",key,"0").c_str());
		return std::clamp(value,lo,hi);
	};
	dsColor=read("folio_color",0,15);
	dsMonth=read("folio_month",1,12);
	dsDay=read("folio_day",1,birthdayDays(dsMonth));
}
Settings::Result Settings::dsPressEditor(Key k)
{
	if(dsEdit==7) {
		if(k==Key::B || k==Key::START) { dsEdit=0; return MOVED; }
		if(k==Key::A) {
			int delta=dsField-items[sel].at;
			dsEdit=0;
			return delta?change(delta):MOVED;
		}
		int next=k==Key::UP?0:k==Key::DOWN?1:dsField;
		if(next==dsField) return NONE;
		dsField=next;
		return MOVED;
	}
	if(dsClassic() && dsEdit==6 && k==Key::X) {
		dsDigits[2]^=1;
		return MOVED;
	}
	if(dsClassic() && dsEdit==3 && dsTarget==7 && k==Key::X) { dsTarget=0; return MOVED; }
	if(k==Key::B || k==Key::START) {
		dsEdit=0;
		return page==SETUP ? pressSetup(k) : MOVED;
	}
	if(k==Key::A) {
		if(dsEdit==3 && dsTarget<7) return NONE;
		if(dsEdit==6) {
			const auto value=folio::Alarm{dsDigits[0],dsDigits[1],dsDigits[2]!=0}.encode();
			const auto path=data+"/settings.conf";
			setConfValue(path,"folio_alarm",value);
			if(getConfValue(path,"folio_alarm","")!=value) { dsClockError=true; return MOVED; }
			dsEdit=0;
			return CHANGED;
		}
		if(dsEdit>=4 && !std::equal(dsDigits,dsDigits+3,dsOriginal)) {
			// Preserve the unedited component. A headless walkthrough never sets its host clock.
			time_t epoch=time(nullptr);
			struct tm tm{};
			localtime_r(&epoch,&tm);
			if(dsEdit==4) { tm.tm_mon=dsDigits[0]-1; tm.tm_mday=dsDigits[1]; tm.tm_year=dsDigits[2]-1900; }
			else { tm.tm_hour=dsDigits[0]; tm.tm_min=dsDigits[1]; tm.tm_sec=0; }
			tm.tm_isdst=-1;
			int hour=tm.tm_hour,minute=tm.tm_min;
			struct timespec next{mktime(&tm),0};
			if(next.tv_sec==-1 || hour!=tm.tm_hour || minute!=tm.tm_min || (!sync && clock_settime(CLOCK_REALTIME,&next)!=0)) {
				dsClockError=true;
				if(page==SETUP && dsClassic()) dsFirst.error="Could not set the clock.";
				return MOVED;
			}
		}
		if(dsEdit==1) {
			setConfValue(data+"/settings.conf","folio_color",std::to_string(dsColor));
			if(getConfValue(data+"/settings.conf","folio_color","")!=std::to_string(dsColor)) {
				if(page==SETUP && dsClassic()) dsFirst.error="Could not save the color.";
				else message="Could not save the color.";
				return MOVED;
			}
			dsStoredColor=dsColor;
		}
		if(dsEdit==2) {
			setConfValue(data+"/settings.conf","folio_month",std::to_string(dsMonth));
			setConfValue(data+"/settings.conf","folio_day",std::to_string(dsDay));
			if(page==SETUP && dsClassic() &&
				(getConfValue(data+"/settings.conf","folio_month","")!=std::to_string(dsMonth) ||
				 getConfValue(data+"/settings.conf","folio_day","")!=std::to_string(dsDay))) {
				dsFirst.error="Could not save the birthday."; return MOVED;
			}
		}
		if(page==SETUP && dsClassic()) {
			firstSaved(dsEdit==1?"Color setting":dsEdit==2?"Birthday setting":dsEdit==4?"Date setting":"Time setting");
			return CHANGED;
		}
		dsEdit=0;
		return page==SETUP?setupAct(SA_NEXT):MOVED;
	}
	int h=k==Key::LEFT?-1:k==Key::RIGHT?1:0;
	int v=k==Key::UP?-1:k==Key::DOWN?1:0;
	if(dsEdit>=4) {
		int count=dsEdit==4 || (dsEdit==6 && !dsClassic()) ? 3 : 2;
		dsField=(dsField+count+h)%count;
		if(dsEdit==6 && dsField==2) {
			if(v) dsDigits[2]^=1;
			return h||v?MOVED:NONE;
		}
		int low=dsEdit>=5?0:dsField==2?2000:1;
		int n=dsEdit>=5?(dsField?60:24):dsField==2?100:dsField==0?12:dsDays();
		int& value=dsDigits[dsField];
		value=low+(value-low+n-v)%n;
		if(dsEdit==4) dsDigits[1]=std::min(dsDays(),dsDigits[1]);
		if(v) dsClockError=false;
	} else if(dsEdit==1) {
		int next=std::clamp(dsColor%4+h,0,3)+4*std::clamp(dsColor/4+v,0,3);
		if(next==dsColor) return NONE;
		dsColor=next;
	}
	else if(dsEdit==2) {
		if(h) dsField=1-dsField;
		int& value=dsField?dsDay:dsMonth;
		int n=dsField?birthdayDays(dsMonth):12;
		value=1+(value-1-v+n)%n;
		dsDay=std::min(dsDay,birthdayDays(dsMonth));
	}
	return h||v ? MOVED : NONE;
}
Settings::Result Settings::dsTouchEditor(float x,float y)
{
	if(y>=420) {
		if(dsClassic() && !((x>=80 && x<280)||(x>=360 && x<560))) return NONE;
		if(page==SETUP && !dsClassic() && x>=220 && x<420) return dsPressEditor(Key::START);
		return dsPressEditor(x<320?Key::B:Key::A);
	}
	if(dsEdit==7) {
		if(x<37.5 || x>=602.5 || y<80 || y>=400) return NONE;
		dsField=y>=240;
		return MOVED;
	}
	if(dsEdit==3 && dsTarget==7 && dsClassic() && y>=7 && y<53 && x>=360 && x<560)
		return dsPressEditor(Key::X);
	if(dsEdit==3 && dsTarget<7 && std::abs(x-dsTargets[dsTarget][0])<=22 && std::abs(y-dsTargets[dsTarget][1])<=22) {
		++dsTarget; return MOVED;
	}
	if(dsEdit==1 && x>=60 && x<380 && y>=80 && y<400) {
		dsColor=int(x-60)/80+4*(int(y-80)/80); return MOVED;
	}
	if(dsEdit>=4) {
		if(dsEdit==6 && x>=330 && x<630 && y>=7 && y<53) {
			return dsPressEditor(Key::X);
		}
		if(y<80 || y>=360) return NONE;
		for(int i=0;i<(dsEdit==4?3:2);++i) {
			int left=dsEdit==4?40+i*160:160+i*200;
			if(x<left || x>=left+(i==2?240:120)) continue;
			dsField=i;
			return y<160?dsPressEditor(Key::UP):y>=280?dsPressEditor(Key::DOWN):MOVED;
		}
		return NONE;
	}
	if(dsEdit==2 && dsClassic()) {
		if(y<80 || y>=360 || !((x>=160 && x<280)||(x>=360 && x<480))) return NONE;
		dsField=x>=360;
		return y<160?dsPressEditor(Key::UP):y>=280?dsPressEditor(Key::DOWN):MOVED;
	}
	if(dsEdit==2 && x>=95 && x<545 && y>=120 && y<360) {
		dsField=x>=320;
		return y<200?dsPressEditor(Key::UP):y>=280?dsPressEditor(Key::DOWN):MOVED;
	}
	return NONE;
}
void Settings::dsDrawEditor()
{
	folio::Paper p{*be,s};
	if(dsEdit==7) {
		beginScreen(0); dsBackground(false);
		if(drawFolioClock) drawFolioClock();
		dsHeader("Options","Start-up","Choose how a DS game starts after you quit.",false);
		be->endScreen();
		beginScreen(1); dsBackground();
		for(int i=0;i<2;i++) {
			const float y=80+i*160;
			dsPanel(37.5f,y,565,160);
			p.rect(40,y+42.5f,560,115,0xffffff);
			if(dsField==i) be->fill(X(40),X(y+42.5f),X(560),X(115),Color::hex(dsTint(),.15f));
			dsCenter(i?"Quick Resume":"Manual Mode",320,y+21,520,32);
			dsCenter(i?"Keep your place when you quit.":"Start the game from its title screen.",320,y+82,530,32);
			dsCenter(i?"Continue next time you play.":"Load progress from your in-game save.",320,y+120,530,32);
		}
		dsFocus(37.5f,80+dsField*160,565,160);
		dsKey("B","Cancel",80,430,200); dsKey("A","Confirm",360,430,200);
		dsReveal(); be->endScreen(); return;
	}
	const char* title=dsEdit==1?"Favorite color":dsEdit==2?"Birthday":dsEdit==4?"Date":dsEdit==5?"Time":dsEdit==6?"Alarm":"Touch Screen";
	if(dsClassic()) {
		std::string tip=dsEdit==1?"Select your favorite color.":dsEdit==2?"Enter your birthday.":"Tap the center of each square.";
		if(dsEdit>=4) tip=dsClockError?"Could not set the clock. START skips.":dsEdit==4?"Set the date. START keeps the current date.":"Use the 24-hour clock. START skips.";
		if(dsEdit==6) tip=dsClockError?"Could not save. Check TF1.":"Use X to change the alarm. Sounds while the menu is awake.";
		if(page!=SETUP && (dsEdit==4 || dsEdit==5)) tip=dsClockError?"Could not set the clock. B cancels.":dsEdit==4?"Enter today's date.":"Enter the current time in 24-hour format.";
		if(page==SETUP) firstTop();
		else {
			beginScreen(0); dsBackground(false); if(drawFolioClock) drawFolioClock();
			dsHeader(dsEdit==3?"Settings":dsEdit>=4?"Settings   /   Clock":"Settings   /   User",title,tip,false);
			be->endScreen();
		}
		beginScreen(1); dsBackground();
		dsKey("B",page==SETUP?"Go back":"Cancel",80,430,200);
		dsKey("A","Confirm",360,430,200);
	} else {
		beginScreen(0);
		p.grid();
		p.panel(42,84,556,310,0xfafafa);
		dsBadge(p,dsEdit==3?3:2,260,108,false);
		dsCenter(title,320,269,500,42);
		dsCenter(dsEdit==1?"Choose your profile color.":dsEdit==2?"Choose the month and day.":"Tap the center of each square.",320,333,518,31);
		be->endScreen();
		beginScreen(1);
		p.grid();
		dsBars(title,page==SETUP?"":"B   Back",page==SETUP?"":"A   Confirm");
		if(page==SETUP) {
			p.panel(65,427,150,46,0xf6f6f6); p.panel(219,427,202,46,0xf6f6f6); p.panel(425,427,150,46,0xf6f6f6);
			dsCenter("B   Back",140,450,140,30); dsCenter("Start   Skip",320,450,190,28); dsCenter("A   OK",500,450,140,30);
		}
	}
	if(dsEdit==1) {
		p.rect(40,80,362.5f,322.5f,0x888888); p.rect(42.5f,82.5f,357.5f,317.5f,0xffffff);
		for(int i=0;i<16;++i) {
			int x=80+80*(i%4),y=100+80*(i/4);
			p.rect(x,y,40,40,dsPalette[i]);
			if(i==dsColor) for(int j=0;j<60;j+=8) for(int side : {-10,48}) {
				p.rect(x-10+j,y+side,5,2,dsTint()); p.rect(x+side,y-10+j,2,5,dsTint());
			}
		}
		p.rect(440,160,162.5f,202.5f,0x888888); p.rect(442.5f,162.5f,157.5f,197.5f,0xffffff);
		dsCenter("Choose Color",520,185,150,30);
		p.rect(442.5f,199,157.5f,2.5f,0xbfbfbf);
		p.rect(480,240,80,80,dsPalette[dsColor]);
	} else if((dsEdit==2 || dsEdit>=4) && dsClassic()) {
		if(dsEdit==6) {
			dsKey("X",dsDigits[2]?"Turn Alarm Off":"Turn Alarm On",330,7.5f,300);
		}
		if(dsEdit>=5) {
			p.rect(280,160,80,120,0x777777);
			for(int y:{180,240}) p.rect(308,y,24,23,0xffffff);
		}
		for(int i=0;i<(dsEdit==4?3:2);++i) {
			int x=dsEdit==4?40+160*i:160+200*i,w=i==2?240:120;
			int v=dsEdit==2?(i?dsDay:dsMonth):dsDigits[i];
			for(int k=0;k<2;++k) {
				int y=80+200*k;
				dsPanel(x,y,w,80);
				for(int j=-4;j<=4;++j) p.rect(x+w/2-3.75f+7.5f*j,y+(k?50:20)+(k?-1:1)*7.5f*std::abs(j),7.5f,7.5f,0x454545);
			}
			p.rect(x,160,w,120,i==dsField?dsTint():0x777777);
			dsNumber(v,i==2?4:2,x+w/2,182,15);
			dsCenter(dsEdit>=5?(i?"Minute":"Hour"):i==2?"Year":i?"Day":"Month",x+w/2,383,w,32);
		}
	} else if(dsEdit==2) {
		for(int i=0;i<2;++i) {
			float x=95+i*225;
			dsCenter(i?"Day":"Month",x+112,101,190,31);
			p.panel(x+38,124,148,60,0xededed); dsCenter("+",x+112,154,132,38);
			p.panel(x+12,192,200,96,0xffffff,i==dsField);
			dsCenter(std::to_string(i?dsDay:dsMonth),x+112,240,178,56);
			p.panel(x+38,296,148,60,0xededed); dsCenter("-",x+112,326,132,38);
		}
	} else if(dsTarget<7) {
		auto t=dsTargets[dsTarget];
		p.rect(t[0]-17,t[1]-17,34,34,0xd02032);
		p.rect(t[0]-11,t[1]-11,22,22,0xffffff);
		p.rect(t[0]-3,t[1]-3,6,6,0xd02032);
	} else if(dsClassic()) {
		dsKey("X","Try again",360,7.5f,200);
		p.rect(0,120,640,240,0xfafafa);
		dsCenter("Touch check complete.",320,216,570,32);
		dsCenter("Press X to try again.",320,254,570,32);
	} else dsCenter("All seven targets reached.",320,240,580,36);
	dsReveal();
	if(page==SETUP && dsClassic()) firstPrompt();
	be->endScreen();
}

void Settings::dsDrawSetup(const char* title,const char* iconName,const std::string& help,const std::string& status)
{
	if(dsClassic()) {
		const auto sl=slides[wsel];
		std::string line=status;
		std::string tip;
		switch(sl) {
		case SL_NAME: tip="Enter a nickname of up to ten characters."; break;
		case SL_WIFI:
			tip="Choose a network or continue offline.";
			if(tLink>=0) line=tLink==0?"Could not connect":tNet==0?"Connected without internet":tNet==1?"Connected to the internet":status;
			break;
		case SL_TZ: tip="Use Left or Right to change the time zone."; break;
		case SL_RA: tip="Link an account or skip this step."; if(!raLine.empty()) line=raLine; break;
		case SL_ART: tip="Scan now or choose Finish to go Home."; break;
		case SL_DONE: tip="Choose Finish to open the menu."; line=dsName().empty()?"Player":dsName(); break;
		default: tip=help; break;
		}
		if(!message.empty() && sl!=SL_DONE) line=message;
		dsSetupTop(title,line,tip);
		beginScreen(1);
		dsBackground();
		dsCenter("Folio DS",110,30,198,35,0xffffff);
		dsCenter(std::to_string(wsel-(int)slides.size()+6)+" / 4",552,30,142,32,0xffffff);
		auto choices=setupChoices();
		wpick=std::clamp(wpick,0,std::max(0,(int)choices.size()-1));
		if(sl==SL_DONE) {
			dsCenter("Ready to finish setup?",320,118,570,38);
			dsCenter("Your choices are shown above.",320,164,566,31,0x555555);
		}
		for(int i=0;i<(int)choices.size();++i) {
			auto& ch=choices[i];
			float y=dsSetupY(i,choices.size());
			dsPanel(65,y,510,66,i==wpick);
			std::string label=ch.label+(ch.value.empty()?"":"   "+ch.value);
			if(ch.act==SA_TZ) label="<   "+label+"   >";
			dsCenter(label,320,y+33,485,33,ch.act==SA_WAIT?0x666666:0x222222);
		}
		dsKey("B","Go back",80,430,200); dsKey("A","Select",360,430,200);
		dsCenter(sl==SL_ART?"Finish":sl==SL_TZ?"Next":"Skip",320,450,72,24);
		dsReveal(); be->endScreen();
		return;
	}
	folio::Paper p{*be,s};
	beginScreen(0); p.grid();
	p.panel(32,35,576,410,0xfafafa);
	p.rect(40,43,560,52,rnds::accent.base);
	dsCenter("Folio DS",320,69,520,36,0xffffff);
	iconCentred(iconName,320,112,3);
	dsCenter(title,320,242,508,42);
	std::string line=status;
	switch(slides[wsel]) {
	case SL_LANG: line="Select the language for your system."; break;
	case SL_NAME: line="User name   "+status; break;
	case SL_DONE: line=dsName().empty()?"Player":dsName(); break;
	case SL_RA: if(!raLine.empty()) line=raLine; break;
	case SL_WIFI: if(tLink>=0) line=tLink==0?"Could not connect":tNet==0?"Connected without internet":tNet==1?"Connected to the internet":status; break;
	default: break;
	}
	dsCenter(line,320,300,516,31);
	static const char* copy[]={"You can change this later in Settings.","You can continue offline.","Left and right change your region.",
		"Enter up to 10 characters.","An account is optional.","Covers are optional.","Select Finish to open the menu."};
	dsCenter(copy[slides[wsel]],320,366,516,28,0x52545a);
	be->endScreen();
	beginScreen(1); p.grid();
	dsBars(std::string(title)+"     "+std::to_string(wsel+1)+" / "+std::to_string(slides.size()),"","");
	auto choices=setupChoices();
	wpick=std::clamp(wpick,0,std::max(0,(int)choices.size()-1));
	for(int i=0;i<(int)choices.size();++i) {
		auto& ch=choices[i];
		float y=SETUP_Y+i*SETUP_PITCH;
		p.panel(18,y,604,SETUP_H,0xf6f6f6,i==wpick);
		auto value=ch.value.empty()?ch.label:ch.label+"     "+ch.value;
		if(ch.act==SA_TZ) value="<   "+value+"   >";
		dsCenter(value,320,y+SETUP_H/2,560,31,ch.act==SA_WAIT?0x858585:0x222222);
	}
	if(slides[wsel]==SL_DONE) {
		dsCenter(wstat.connected?"Wi-Fi connected":"Offline",320,213,560,32);
		dsCenter(account("ra_user").empty()?"No achievement account":"Achievement account saved",320,269,560,29);
		dsCenter(scraping()?"Fetching artwork":scrapeShort(),320,324,560,28);
	}
	for(int i=0;i<3;++i) {
		p.panel(22+200*i,427,196,46,0xeeeeee);
		dsCenter(i==0?"B   Back":i==1?(slides[wsel]==SL_DONE?"Start   Finish":"Start   Skip"):"A   Select",120+200*i,450,178,28);
	}
	be->endScreen();
}

bool Settings::openFolioApp(const std::string& key, bool locked)
{
	if(!rnds::themeFiles.folioDS) return false;
	if(key=="deck-search") { openSearch(""); return true; }
	if(key=="deck-settings") {
		if(locked) openLocked(); else open(true);
		return true;
	}
	if(key!="picto" && key!="download") return false;
	if(locked) { openLocked(); return true; }
	open();
	if(key=="download") { dsApp=3; openUpdates(); }
	else { dsRoom=0; dsApp=1; }
	return true;
}
Settings::Result Settings::dsAppKey(Key k)
{
	if(k==Key::B || k==Key::START) {
		penX=-1;
		if(dsApp==2 && k==Key::B) { dsApp=1; return MOVED; }
		dsApp=0; mOpen=false; return CLOSED;
	}
	if(dsApp==1) {
		if(dsClassic() && (k==Key::UP || k==Key::DOWN)) dsRoom=std::clamp(dsRoom+(k==Key::DOWN?1:-1),0,3);
		else if(dsClassic() && (k==Key::LEFT || k==Key::RIGHT)) return NONE;
		else if(k==Key::LEFT || k==Key::RIGHT) dsRoom^=1;
		else if(k==Key::UP || k==Key::DOWN) dsRoom^=2;
		else if(k==Key::A) {
			dsApp=2; penX=-1; dsInk.assign(212*80,0);
			for(auto& post:dsPosts) post.clear();
		} else return NONE;
	} else {
		if(k==Key::A) { dsPosts[0].swap(dsPosts[1]); dsPosts[1]=dsInk; }
		else if(k!=Key::X) return NONE;
		penX=-1; dsInk.assign(212*80,0);
	}
	return MOVED;
}
bool Settings::drawFolioStroke(float x,float y)
{
	if(!folioPad() || penX<0) return false;
	int tx=std::clamp(int((x/s-55)/2.5f),0,211), ty=std::clamp(int((y/s-135)/2.5f),0,79);
	int dx=tx-penX,dy=ty-penY,steps=std::max(1,std::max(std::abs(dx),std::abs(dy)));
	for(int i=0;i<=steps;++i) {
		int u=penX+dx*i/steps,v=penY+dy*i/steps;
		dsInk[u+v*212]=1;
		if(u<211) dsInk[u+1+v*212]=1;
		if(v<79) dsInk[u+(v+1)*212]=1;
	}
	penX=tx; penY=ty; return true;
}
void Settings::dsDrawApp()
{
	folio::Paper p{*be,s};
	auto show=[&](const Ink& ink,float y) {
		p.rect(52.5,y-2.5,535,205,0x777777); p.rect(55,y,530,200,0xffffff);
		if(dsClassic()) {
			for(int j=1;j<4;++j) p.rect(55,y+50*j,530,2.5,0xecd9d9);
			p.rect(52.5,y-2.5,535,2.5,dsTint());
			p.rect(52.5,y+200,535,2.5,dsTint());
			for(float x:{52.5f,585.f}) p.rect(x,y,2.5,200,dsTint());
		}
		if(ink.empty()) return;
		for(int j=0;j<80;++j) for(int i=0;i<212;) {
			if(!ink[j*212+i]) { ++i; continue; }
			int left=i;
			while(i<212 && ink[j*212+i]) ++i;
			p.rect(55+left*2.5,y+j*2.5,(i-left)*2.5,2.5,0x222222);
		}
	};
	std::string title=std::string("Room ")+char('A'+dsRoom);
	if(dsClassic() && dsApp==1) {
		beginScreen(0);
		p.rect(0,0,640,480,0xc6c6c6);
		for(int y=0;y<480;y+=5) p.rect(0,y,640,2.5f,0xbcbcbc);
		p.rect(0,0,48,480,0xffffff);
		for(int y:{215,224,233}) p.rect(7,y,34,5,dsTint());
		p.rect(55,420,572,51,0x666666);
		dsCenter("PICTOCHAT",191,445,255,40,0xffffff);
		dsCenter("Local drawing only",470,445,286,28,0xffffff);
		be->endScreen();
		beginScreen(1); dsBackground();
		dsCenter("Choose a Chat Room to join.",320,30,586,34);
		for(int i=0;i<4;++i) {
			int y=87+82*i;
			dsPanel(80,y,480,80);
			dsPanel(81,y,83,80);
			dsCenter(std::string(1,char('A'+i)),122,y+39,68,54);
			dsCenter(std::string("Chat Room ")+char('A'+i),275,y+40,207,31);
			p.rect(389,y+20,137,41,0x888888);
			p.rect(392,y+23,131,35,0xfafafa);
			dsCenter("Local",457,y+40,129,29);
		}
		dsFocus(80,87+82*dsRoom,480,80);
		dsKey("B","Quit",80,430,200); dsKey("A","Join",360,430,200);
		be->endScreen(); return;
	}
	beginScreen(0); p.grid();
	if(dsApp==1) {
		p.panel(50,89,540,302,0xffffff); iconCentred("book",320,118,3);
		dsCenter("PictoChat",320,244,460,44);
		dsCenter("Local drawing only",320,306,480,31);
		dsCenter("Drawings clear when you re-enter.",320,351,490,26);
	} else {
		p.rect(0,0,640,42,dsClassic()?dsTint():rnds::accent.base);
		dsCenter(title+"   /   Local",320,21,580,31,0xffffff);
		show(dsPosts[0],50); show(dsPosts[1],265);
	}
	be->endScreen();
	beginScreen(1); p.grid();
	if(dsApp==1) {
		dsBars("PictoChat","B   Home","A   Enter");
		dsCenter("Choose a room.",320,93,560,31);
		for(int i=0;i<4;++i) {
			int x=66+256*(i%2),y=125+130*(i/2);
			p.panel(x,y,248,118,0xf9f9f9,i==dsRoom);
			p.rect(x+14,y+14,18,90,dsGroups[i].tint);
			dsCenter(std::string("Room ")+char('A'+i),x+132,y+59,198,38);
		}
	} else {
		dsBars(title,"B   Leave","A   Send");
		dsCenter("Draw a message.",320,99,500,32);
		show(dsInk,135);
		p.panel(225,350,190,57,0xfafafa);
		dsCenter("X   Clear",320,378,170,31);
	}
	be->endScreen();
}
