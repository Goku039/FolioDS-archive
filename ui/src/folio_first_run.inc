// Included in settings.cpp. All keyboard geometry is expressed in DS pixels.
// Rendering, D-pad positions and stylus hit tests use the same key list.
namespace {
enum FirstAction { Character, Caps, Shift, Erase, Space };
struct FirstKey {
	int x, w;
	std::string label;
	FirstAction action;
};

std::vector<std::string> firstLetters(const std::string& value)
{
	std::vector<std::string> out;
	for(unsigned char ch:value) {
		if(out.empty() || (ch&0xc0)!=0x80) out.emplace_back();
		out.back()+=char(ch);
	}
	return out;
}

std::vector<FirstKey> firstRow(int row,int tab,bool upper)
{
	static const char* const rows[][5]={
		{"1234567890-=","qwertyuiop","asdfghjkl;'","zxcvbnm,./",";'[]"},
		{"1234567890-=","abcdefghij","klmnopqrstu","vwxyz!?,./",";'[]"},
		{"あいうえおかきくけこさし","すせそたちつてとなに","ぬねのはひふへほまみむ","めもやゆよらりるれろ","わをんー"},
		{"!@#$%^&*()_+","~|<>?/\\:;=","[]{}'\".,-+*","0123456789","!?()"},
		{"★☆○●◎◇◆□■△▲▽","▼♡♥♪♭♯※→←↑","↓♂♀×÷±≠∞°¢£","¥§©®™€¿¡…・","!?()"}
	};
	static const char* const shifted[]={"!@#$%^&*()_+","QWERTYUIOP","ASDFGHJKL:\"","ZXCVBNM<>?",";\"{}"};
	auto chars=firstLetters(upper && tab==0?shifted[row]:rows[tab][row]);
	if(upper && tab==1) for(auto& c:chars) if(c[0]>='a' && c[0]<='z') c[0]-=32;
	std::vector<FirstKey> keys;
	int x=40;
	auto add=[&](int w,std::string label,FirstAction action) {
		keys.push_back({x,w,label,action}); x+=w;
	};
	if(row==2) add(19,"CAPS",Caps);
	else if(row==3) add(26,"SHIFT",Shift);
	else x+=row==1?11:row==4?35:3;
	for(int i=0;i<(int)chars.size();++i) {
		if(row==4 && i==2) add(78,"SPACE",Space);
		add(16,chars[i],Character);
	}
	if(row==1) add(28,"←",Erase);
	return keys;
}
}

uint32_t Settings::dsTint() const
{
	return dsPalette[dsEdit==1 ? dsColor : dsStoredColor];
}

void Settings::firstEnter()
{
	dsFirst.saved.clear();
	dsFirst.error.clear();
	dsFirst.askLanguage=dsFirst.yes=false;
	dsFirst.until=0;
	dsFirst.entered=steadyMs();
	if(slides[wsel]==SL_NAME) {
		dsFirst.name=dsName();
		dsFirst.tab=dsFirst.row=dsFirst.col=0;
		dsFirst.shift=dsFirst.caps=false;
	}
}

void Settings::firstSaved(const std::string& label)
{
	dsFirst.saved=label+" saved.";
	dsFirst.until=now+1450;
	dsFirst.entered=steadyMs();
	dsFirst.error.clear();
}

Settings::Result Settings::firstType()
{
	if(dsFirst.row==5) {
		if(page==KEYBOARD) {
			pw=dsFirst.name;
			return finishEntry();
		}
		auto name=trim(dsFirst.name);
		auto letters=firstLetters(name);
		if(letters.empty() || letters.size()>10) { dsFirst.error="Enter 1 to 10 characters."; return MOVED; }
		setDsName(name);
		if(dsName()!=name) { dsFirst.error="Could not save the name."; return MOVED; }
		dsFirst.name=name;
		firstSaved("User Name");
		return CHANGED;
	}
	if(dsFirst.col<0) {
		dsFirst.tab=dsFirst.row;
		dsFirst.col=0;
		return MOVED;
	}
	const auto keys=firstRow(dsFirst.row,dsFirst.tab,dsFirst.shift!=dsFirst.caps);
	const auto& key=keys.at(dsFirst.col);
	switch(key.action) {
	case Caps: dsFirst.caps=!dsFirst.caps; break;
	case Shift: dsFirst.shift=!dsFirst.shift; break;
	case Erase: return firstPress(Key::B);
	case Space: return firstPress(Key::Y);
	case Character:
		if(firstLetters(dsFirst.name).size()>=(page==KEYBOARD?entryMax:10)) return NONE;
		dsFirst.name+=key.label;
		dsFirst.shift=false;
		break;
	default: break;
	}
	return MOVED;
}

Settings::Result Settings::firstPress(Key k)
{
	if(k==Key::NONE) return NONE;
	if(!dsFirst.error.empty()) { dsFirst.error.clear(); return MOVED; }
	if(!dsFirst.saved.empty()) return NONE;
	const Slide sl=page==KEYBOARD ? SL_NAME : slides[wsel];
	if(sl==SL_LANG) {
		if(dsFirst.askLanguage) {
			if(k==Key::LEFT || k==Key::RIGHT) { dsFirst.yes=k==Key::RIGHT; return MOVED; }
			if(k!=Key::A && k!=Key::B) return NONE;
			dsFirst.askLanguage=false;
			if(k==Key::A && dsFirst.yes) return setupAct(SA_NEXT);
			return MOVED;
		}
		if(k==Key::A) { dsFirst.askLanguage=true; dsFirst.yes=false; dsFirst.entered=steadyMs(); return MOVED; }
		if(k==Key::B && !wizardBoot) {
			wizard=false; page=LIST; unlink((data+"/setup-step").c_str()); return MOVED;
		}
		const auto& langs=dsFirst.languages;
		int count=langs.size();
		if(!count) return NONE;
		int pos=std::find(langs.begin(),langs.end(),langAt)-langs.begin();
		int d=k==Key::LEFT?-1:k==Key::RIGHT?1:k==Key::UP?-2:k==Key::DOWN?2:0;
		if(k==Key::L || k==Key::R) {
			int pages=(count+5)/6;
			pos=std::min(count-1,6*((pos/6+pages+(k==Key::L?-1:1))%pages)+pos%6);
		} else if(d) {
			int start=pos/6*6, n=std::min(6,count-start);
			pos=start+((pos-start+d+2*n)%n);
		} else return NONE;
		langAt=langs[pos];
		return MOVED;
	}
	if(sl==SL_WELCOME) {
		if(!wizardBoot && k==Key::B && wsel>0) { setupGo(0); return MOVED; }
		return setupAct(SA_NEXT);
	}
	if(sl==SL_DONE) {
		if(k==Key::B) { setupGo(wsel-1); return MOVED; }
		if(k!=Key::A) return NONE;
		// Never request shutdown on a failed write or while replaying from Settings.
		if(!setupMarker(data,"setup-done",std::string(SETUP_MARK)+"\n")) {
			dsFirst.error="Could not save. Check TF1."; return MOVED;
		}
		unlink((data+"/setup-step").c_str());
		wizard=false; mOpen=false; page=LIST; dsEdit=0;
		return wizardBoot && !sync ? POWEROFF : CLOSED;
	}
	if(sl==SL_NAME) {
		if(page==KEYBOARD && k==Key::SELECT) {
			page=entryBack; pw.clear(); message.clear(); return MOVED;
		}
		if(k==Key::B) {
			auto letters=firstLetters(dsFirst.name);
			if(!letters.empty()) dsFirst.name.resize(dsFirst.name.size()-letters.back().size());
			else if(page==KEYBOARD) return firstPress(Key::SELECT);
			else if(!wizardBoot) { setupGo(0); }
			return MOVED;
		}
		if(k==Key::START) {
			int row=dsFirst.row,col=dsFirst.col;
			dsFirst.row=5; dsFirst.col=0;
			auto result=firstType();
			if(dsFirst.saved.empty()) { dsFirst.row=row; dsFirst.col=col; }
			return result;
		}
		if(k==Key::A) return page==KEYBOARD && dsFirst.row==5 && dsFirst.col==1 ?
			firstPress(Key::SELECT) : firstType();
		if(k==Key::Y) {
			if(firstLetters(dsFirst.name).size()>=(page==KEYBOARD?entryMax:10)) return NONE;
			dsFirst.name+=" "; return MOVED;
		}
		if(k==Key::X) { dsFirst.shift=!dsFirst.shift; return MOVED; }
		if(k==Key::L || k==Key::R) { dsFirst.tab=(dsFirst.tab+(k==Key::R?1:4))%5; return MOVED; }
		int v=k==Key::UP?-1:k==Key::DOWN?1:0, h=k==Key::LEFT?-1:k==Key::RIGHT?1:0;
		if(!v && !h) return NONE;
		if(dsFirst.row==5) {
			if(h && page==KEYBOARD) { dsFirst.col=h<0; return MOVED; }
			if(!v) return NONE;
			dsFirst.row=v>0?0:4; dsFirst.col=0;
		} else if(dsFirst.col==-1 && v) {
			dsFirst.row=(dsFirst.row+5+v)%5;
		} else {
			auto keys=firstRow(dsFirst.row,dsFirst.tab,false);
			int n=keys.size();
			if(h) dsFirst.col=(dsFirst.col+1+h+n+1)%(n+1)-1;
			if(v) {
				int x=keys[dsFirst.col].x+keys[dsFirst.col].w/2;
				dsFirst.row=(dsFirst.row+v+6)%6; dsFirst.col=0;
				if(dsFirst.row<5) {
					auto dest=firstRow(dsFirst.row,dsFirst.tab,false);
					while(dsFirst.col+1<(int)dest.size() && dest[dsFirst.col].x+dest[dsFirst.col].w<=x) ++dsFirst.col;
				}
			}
		}
		return MOVED;
	}
	if(k==Key::B) { setupGo(wsel-1); return MOVED; }
	if(k==Key::START) return NONE;
	return dsPressEditor(k);
}

Settings::Result Settings::firstTouch(float x,float y)
{
	if(!dsFirst.error.empty() || !dsFirst.saved.empty()) return firstPress(Key::A);
	auto sl=page==KEYBOARD ? SL_NAME : slides[wsel];
	if(sl==SL_WELCOME) return firstPress(Key::A);
	if(sl==SL_LANG) {
		if(dsFirst.askLanguage) {
			if(y<262 || y>320 || x<92 || x>=548 || (x>=304 && x<336)) return NONE;
			dsFirst.yes=x>=336;
			return firstPress(Key::A);
		}
		if(y<60) return firstPress(x<320?Key::L:Key::R);
		if(y>=420 && x>=360 && x<560) return firstPress(Key::A);
		auto& langs=dsFirst.languages;
		int start=(std::find(langs.begin(),langs.end(),langAt)-langs.begin())/6*6;
		for(int i=0;i<6 && start+i<(int)langs.size();++i) {
			int l=40+320*(i%2),t=80+120*(i/2);
			if(x>=l && x<l+240 && y>=t && y<t+80) { langAt=langs[start+i]; return MOVED; }
		}
		return NONE;
	}
	if(y>=420) {
		if(x>=80 && x<280) return firstPress(Key::B);
		if(x>=360 && x<560) return firstPress(Key::A);
		return NONE;
	}
	if(sl==SL_DONE) return NONE;
	if(sl!=SL_NAME) return dsTouchEditor(x,y);
	x/=2.5f; y/=2.5f;
	if(page==KEYBOARD && y>=143 && y<160 && x>=40 && x<140) return firstPress(Key::SELECT);
	if(y>=143 && y<160 && x>=140 && x<240) return firstPress(Key::START);
	if(y<63 || y>=143) return NONE;
	int row=(int(y)-63)/16;
	if(x>=15 && x<32) { dsFirst.tab=row; return MOVED; }
	auto keys=firstRow(row,dsFirst.tab,false);
	for(int i=0;i<(int)keys.size();++i)
		if(x>=keys[i].x && x<keys[i].x+keys[i].w) {
			dsFirst.row=row; dsFirst.col=i; return firstType();
		}
	return NONE;
}

void Settings::firstTop()
{
	const Slide sl=slides[wsel];
	int step=sl==SL_NAME?0:sl==SL_COLOR?1:sl==SL_DATE?2:sl==SL_TIME?3:4;
	bool done=sl==SL_DONE;
	beginScreen(0);
	dsBackground(false);
	folio::Paper dot{*be,2.5f*s};
	// The answers climb down the top screen on dotted leaders.
	time_t epoch=time(nullptr);
	struct tm local{};
	localtime_r(&epoch,&local);
	char date[20],clock[12],birth[16];
	strftime(date,sizeof date,"%m/%d/%Y",&local);
	strftime(clock,sizeof clock,"%H:%M",&local);
	snprintf(birth,sizeof birth,"%02d/%02d",dsMonth,dsDay);
	const std::string answer[]={dsFirst.name,"",date,clock,birth};
	const char* const digits[][5]={{"010","010","010","010","010"},{"111","001","111","100","111"},
		{"111","001","111","001","111"},{"101","101","111","001","001"},{"111","100","111","001","111"}};
	for(int i=0;i<5;++i) {
		const int cx=32+48*i, cy=23+i*16;
		bool past=done || i<step;
		if(past || (i==step && !dsFirst.saved.empty())) {
			for(int j=cy+8;j<94;j+=3) dot.rect(cx,j,1,2,0x888888);
			if(i==1) dot.rect(cx-4,cy-4,9,9,dsTint());
			else dsCenter(answer[i],cx*2.5f,cy*2.5f,i==0?155:160,31,dsTint());
		}
		if(i<4 && !past) for(int y=-4;y<=4;y+=2)
			dot.rect(cx+26-std::abs(y)*1.5f,109+y*1.5f,3,3,0x444444);
		dsPanel((cx-16)*2.5f,237.5,80,80);
		for(int pass=0;pass<2;++pass) {
			int pad=pass?0:1;
			for(int y=0;y<5;++y) for(int x=0;x<3;++x) if(digits[i][y][x]=='1')
				dot.rect(cx-7+x*5-pad,100+y*4-pad,5+2*pad,4+2*pad,pass?0xfafafa:0x555555);
		}
		if(past) be->fill(X((cx-16)*2.5f),X(95*2.5f),X(80),X(80),Color(1,1,1,.88f));
	}
	if(!done) {
		static const char* titles[]={"User Name","Color","Date","Time","Birthday"};
		static const char* prompts[]={"Enter your nickname.","Select your favorite color.","Enter today's date.","Enter the current time.","Enter your birthday."};
		static const char* icons[]={"child-2-0","child-2-1","child-1-1","child-1-2","child-2-2"};
		const double elapsed=sync ? (dsSampleMs<0?180:dsSampleMs) : steadyMs()-dsFirst.entered;
		float t=std::clamp(float(elapsed/180),0.f,1.f);
		float mid=32+48*step;
		if(step && dsFirst.saved.empty()) mid-=48*(1-t)*(1-t);
		dot.rect(0,143,256,49,0x555555);
		for(int j=0;j<16;++j) {
			dot.rect(0,144+j,256,1,(255-3*j)*0x010101);
			dot.rect(mid-j*.5f-1,127+j,j+2,1,0x555555);
			if(j>1) dot.rect(mid-j*.5f,127+j,j,1,0xffffff);
		}
		dot.rect(mid-8,143,16,1,0xffffff);
		dot.rect(0,160,256,32,0xffffff);
		dot.rect(49,160,206,30,0x252525);
		dsArt(icons[step],0,360,120,120);
		text(titles[step],true,32,128,361,Color::hex(0x242424));
		text(prompts[step],true,32,128,419,Color::hex(0xffffff));
	}
	be->endScreen();
}

void Settings::firstKeyboard()
{
	folio::Paper dot{*be,2.5f*s};
	auto letters=firstLetters(dsFirst.name);
	const bool two=page==KEYBOARD && entry==ENTRY_DS_MESSAGE;
	const int left=two?24:48;
	for(int i=0;i<(two?26:10);++i) {
		int x=left+16*(i%13), dy=two?(i/13*16-7):0;
		dot.rect(x,31+dy,16,17,0x555555);
		dot.rect(x+1,32+dy,14,15,0x292929);
		if(i<(int)letters.size()) dsCenter(letters[i],(x+8)*2.5f,99+dy*2.5f,34,31,0xffffff);
		else if(i==(int)letters.size()) {
			dot.rect(x,31+dy,16,17,0xffffff);
			dot.rect(x+1,32+dy,14,15,0xe96800);
		}
	}
	for(int j=1;j<=8;++j) for(int x:{left-j*2,255-left+j*2})
		dot.rect(x,two?24:31,1,two?33:17,(86+18*j)*0x010101);
	dot.rect(40,63,200,81,0x555555);
	dot.rect(41,64,198,79,0xfafafa);
	auto focus=[&](int x,int y,int w) {
		dot.rect(x,y,w,1,0xd04b53); dot.rect(x,y+15,w,1,0xd04b53);
		dot.rect(x,y,1,16,0xd04b53); dot.rect(x+w-1,y,1,16,0xd04b53);
	};
	for(int row=0;row<5;++row) {
		int y=63+row*16;
		static const char* tabs[]={"QW","A","あ","@","☺"};
		dsPanel(40,y*2.5f,40,40);
		if(dsFirst.tab==row) dot.rect(17,y+1,14,14,dsTint());
		dsCenter(tabs[row],60,(y+8)*2.5f,35,row?29:20,dsFirst.tab==row?0xffffff:0x222222);
		if(dsFirst.row==row && dsFirst.col<0) focus(16,y,16);
		auto keys=firstRow(row,dsFirst.tab,dsFirst.caps!=dsFirst.shift);
		for(int i=0;i<(int)keys.size();++i) {
			const auto& key=keys[i];
			bool small=key.action==Space || key.action==Shift || key.action==Caps;
			bool active=(key.action==Caps && dsFirst.caps)||(key.action==Shift && dsFirst.shift);
			dot.rect(key.x+1,y+1,key.w-1,15,active?dsTint():key.action==Character?0xeeeeee:0xcccccc);
			dsCenter(key.label,(key.x+key.w*.5f)*2.5f,(y+8)*2.5f,2.5f*key.w-3,small?16:30,active?0xffffff:0x202020);
			if(dsFirst.row==row && dsFirst.col==i) focus(key.x,y,key.w);
		}
	}
	dot.rect(40,143,200,17,0x333333);
	dot.rect(41,144,98,15,page==KEYBOARD && dsFirst.row==5 && dsFirst.col==1?dsTint():0xcdcdcd);
	if(page==KEYBOARD) dsCenter("Cancel",225,379,234,32);
	bool valid=page==KEYBOARD || (!trim(dsFirst.name).empty() && letters.size()<=10);
	dot.rect(141,144,98,15,dsFirst.row==5 && !dsFirst.col?dsTint():0xcdcdcd);
	if(valid) dsCenter("Confirm",475,379,234,32);
	dsKey("B","Erase",80,430,200);
	dsKey("A","Input",360,430,200);
}

void Settings::firstPrompt()
{
	Slide sl=slides[wsel];
	bool question=dsFirst.askLanguage;
	bool final=sl==SL_DONE && dsFirst.error.empty();
	if(!question && !final && sl!=SL_WELCOME && dsFirst.saved.empty() && dsFirst.error.empty()) return;
	folio::Paper dot{*be,2.5f*s};
	int top=question?48:62,h=question?88:66;
	if((!sync || dsSampleMs>=0) && dsFirst.error.empty()) {
		const double elapsed=sync ? dsSampleMs : steadyMs()-dsFirst.entered;
		float t=std::clamp(float(elapsed/160),0.f,1.f);
		top+=int((1-t)*(1-t)*130);
	}
	for(int j=0;j<h;++j) {
		int cut=std::max(0,6-std::min(j,h-1-j));
		dot.rect(25+cut,top+j,206-cut*2,1,0x080808);
		if(j>=2 && j<h-2) dot.rect(27+cut,top+j,202-cut*2,1,0xf77500);
		if(j>=4 && j<h-4) dot.rect(28+cut,top+j,200-cut*2,1,j%2?0x262626:0x202020);
	}
	auto line=[&](const std::string& value,int offset) {
		int size=31;
		while(size>16 && text(value,true,size,0,0,Color(),false,0,true)>438) --size;
		text(value,true,size,101,(top+offset)*2.5f+(31-size)*.5f,Color::hex(0xffffff));
	};
	if(!dsFirst.error.empty() || !dsFirst.saved.empty()) {
		dsCenter(dsFirst.error.empty()?dsFirst.saved:dsFirst.error,320,(top+33)*2.5f,468,31,0xffffff);
	} else if(question) {
		line("This will change your settings to",18);
		for(auto& it:items) if(it.key=="language") line(it.names[langAt]+". Is this OK?",31);
		for(int i=0;i<2;++i) {
			int x=100+240*i;
			dsPanel(x,(top+58)*2.5f,200,45,dsFirst.yes==bool(i));
			dsCenter(i?"Yes":"No",x+100,(top+67)*2.5f,180,31);
		}
	} else if(final) {
		if(wizardBoot) {
			line("In order for the new settings",15);
			line("to take effect, you must restart",27);
			line("your system. Shut down now?",39);
		} else line("Return to the main menu?",27);
		dsKey("B","Cancel",80,430,200);
		dsKey("A","Yes",360,430,200);
	} else {
		line("Before you begin, you must adjust",15);
		line("system settings. Please touch the",27);
		line("Touch Screen or press any button.",39);
	}
}

void Settings::firstDraw()
{
	Slide sl=slides[wsel];
	if(sl==SL_LANG || sl==SL_WELCOME) {
		beginScreen(0);
		if(sl==SL_WELCOME || !dsArt("language",0,0,640,480)) dsBackground(false);
		be->endScreen();
		beginScreen(1); dsBackground();
		if(sl==SL_LANG) {
			auto& langs=dsFirst.languages;
			int start=(std::find(langs.begin(),langs.end(),langAt)-langs.begin())/6*6;
			for(auto& it:items) if(it.key=="language") {
				for(int i=0;i<6 && start+i<(int)langs.size();++i) {
					int x=40+320*(i%2),y=80+120*(i/2),index=langs[start+i];
					dsPanel(x,y,240,80,index==langAt);
					dsCenter(it.names[index],x+120,y+40,222,35);
				}
				if(langs.size()>6) { dsCenter("L",30,29,42,29); dsCenter("R",610,29,42,29); }
			}
			dsKey("A","OK",360,430,200);
		}
	} else if(sl==SL_NAME) {
		firstTop();
		beginScreen(1); dsBackground();
		firstKeyboard();
	} else {
		dsDrawEditor();
		return;
	}
	dsReveal();
	firstPrompt();
	be->endScreen();
}
