// Classic pages use the same Item, change(), save and confirmation paths as LIST.
// The six-cell page is purely a view. Never step through intermediate values to save.
bool Settings::dsClassic() const
{
	return rnds::themeFiles.folioDS && rnds::themeFiles.icons.count("classic-grid");
}

void Settings::dsPanel(float x,float y,float w,float h,bool active)
{
	if(w<12 || h<12) return;
	folio::Paper p{*be,s};
	p.rect(x,y,w,h,0x555555);
	p.rect(x+2.5,y+2.5,w-5,h-5,0xaaaaaa);
	p.rect(x+2.5,y+2.5,w-7.5,h-7.5,0xffffff);
	for(int i=0;i<16;++i) {
		int shade=255-i*3;
		p.rect(x+5,y+5+i*(h-10)/16,w-10,(h-10)/16,shade*0x010101);
	}
	if(active) dsFocus(x,y,w,h);
}

void Settings::dsFocus(float x,float y,float w,float h)
{
	folio::Paper p{*be,s};
	for(int i:{0,1}) for(int j:{0,1}) {
		float l=x-5+i*(w+2.5f), t=y-5+j*(h+2.5f);
		float u=x-5+i*(w-12.5f), v=y-5+j*(h-12.5f);
		p.rect(l-2.5,v-2.5,12.5,27.5,0xffffff);
		p.rect(u-2.5,t-2.5,27.5,12.5,0xffffff);
		p.rect(l,v,7.5,22.5,dsTint());
		p.rect(u,t,22.5,7.5,dsTint());
	}
}

void Settings::dsKey(const char* key,const std::string& label,float x,float y,float width)
{
	dsPanel(x,y,width,45);
	int size=32;
	while(size>20 && text(label,true,size,0,0,Color(),false,0,true)>width-46) size-=2;
	float w=std::min(width-46,text(label,true,size,0,0,Color(),false,0,true));
	// The right shoulder button follows its label, mirroring the left one.
	const bool trailing=*key=='R';
	float cx=x+width/2+(trailing?1:-1)*(w/2+3);
	folio::Paper p{*be,s};
	for(int j=-6;j<=6;++j) {
		float half=std::sqrt(42.25f-j*j)*2.4f;
		p.rect(cx-half,y+21.25f+2.5f*j,2*half,2.5,0x242424);
	}
	static const int masks[][7]={{14,17,17,31,17,17,17},{30,17,17,30,17,17,30},{17,17,10,4,4,4,4},
		{17,17,10,4,10,17,17},{16,16,16,16,16,16,31},{30,17,17,30,20,18,17}};
	auto& mask=masks[*key=='A'?0:*key=='B'?1:*key=='X'?3:*key=='L'?4:trailing?5:2];
	for(int j=0;j<7;++j) for(int i=0;i<5;++i)
		if(mask[j]&(16>>i)) p.rect(cx-6.25f+i*2.5f,y+13.75f+j*2.5f,2.5,2.5,0xffffff);
	dsCenter(label,cx+(trailing?-1:1)*(21+w/2),y+22.5f,w+1,size);
}

void Settings::dsBackground(bool bars)
{
	folio::Paper p{*be,s};
	p.rect(0,0,640,480,0xf8f8f8);
	for(int y=0;y<480;y+=5) p.rect(0,y,640,2.5,0xeeeeee);
	for(int x=0;x<640;x+=40) p.rect(x,0,2.5,480,0xc7c7c7);
	for(int y=0;y<480;y+=40) p.rect(0,y,640,2.5,0xc7c7c7);
	if(!bars) return;
	dsBand(0); dsBand(420);
}

void Settings::dsBand(int y)
{
	folio::Paper p{*be,s};
	p.rect(0,y,640,60,dsTint());
	for(int j=0;j<24;++j) be->fill(0,X(y+j*2.5f),X(640),X(2.5f),Color(1,1,1,(y?j:23-j)*.028f));
	p.rect(0,y?420:57.5f,640,2.5,0x333333);
}

void Settings::dsReveal()
{
	if(scr!=1 || (sync ? dsSampleMs<0 : !dsEntered)) return;
	// The real tab slide and branch expansion do not enter a new page.
	if(page==LIST && inGroups && langPick<0 && !dsEdit) { dsEntered=0; return; }
	double t=(sync ? dsSampleMs : steadyMs()-dsEntered)/155.;
	if(t>=1) { dsEntered=0; return; }
	float h=180*(1-std::clamp(t,0.,1.));
	for(float y:{60.f,420-h}) {
		be->pushClip(0,X(y),X(640),X(h));
		dsBackground(false);
		be->popClip();
	}
}

float Settings::DsPage::width() const { return columns==1?555:275; }
float Settings::DsPage::height() const { return columns==1?75:90; }
float Settings::DsPage::x(int i) const { return count==1 || columns==1 ? (640-width())/2 : 27.5f+310*(i%2); }
float Settings::DsPage::y(int i) const
{
	float step=columns==1?87.5f:115;
	return 240-(height()+((count-1)/columns)*step)/2+(i/columns)*step;
}

Settings::DsPage Settings::dsPage()
{
	bool editing=dsChoice>=0;
	// Limit rendering, hit testing and D-pad navigation to the same single action.
	if(!editing && items[sel].key=="folio_cards") return {sel,1,sel,sel,sel+1,1,4};
	int begin=editing?0:groupStart(groupOf(sel));
	int end=editing?(int)items[sel].names.size():groupEnd(groupOf(sel));
	int pos=editing?dsChoice:sel;
	int cols=2;
	for(int i=begin;i<end;++i) if((editing?items[sel].names[i]:items[i].label).size()>25) { cols=1; break; }
	int cap=cols==1?4:6, first=begin+((pos-begin)/cap)*cap;
	return {first,std::min(cap,end-first),pos,begin,end,cols,cap};
}

Settings::Result Settings::dsListKey(Key k)
{
	if(k==Key::Y || (dsInfo && (k==Key::B || k==Key::A))) { dsInfo=!dsInfo; return MOVED; }
	if(k==Key::B) { dsChoice=-1; return MOVED; }
	dsInfo=false;
	auto& item=items[sel];
	if(item.section=="Recovery") message.clear();
	if(k==Key::A) {
		if(dsChoice>=0) {
			int delta=dsChoice-item.at;
			dsChoice=-1;
			return delta?change(delta):MOVED;
		}
		if(item.key=="theme") { openThemes(); return MOVED; }
		if(item.key!="language" && (item.kind==Item::CHOICE || item.kind==Item::VOLUME || item.kind==Item::BRIGHTNESS)
			&& item.names.size()>1 && item.names.size()==item.values.size()) {
			dsChoice=item.at; return MOVED;
		}
		return change(1);
	}
	auto pg=dsPage();
	int delta=k==Key::LEFT?-1:k==Key::RIGHT?1:k==Key::UP?-pg.columns:k==Key::DOWN?pg.columns:
		k==Key::L?-pg.capacity:k==Key::R?pg.capacity:0;
	if(!delta) return NONE;
	int next=std::clamp(pg.pos+delta,pg.start,pg.end-1);
	if(next==pg.pos) return NONE;
	armed=-1;
	if(dsChoice>=0) dsChoice=next;
	else { sel=next; top=dsPage().first; if(items[sel].kind==Item::INFO) refreshInfo(); }
	return MOVED;
}

Settings::Result Settings::dsListTouch(float x,float y,Key* key)
{
	auto send=[&](Key k) { if(key) *key=k; return press(k); };
	if(std::abs(y-downY)>60) return send(y<downY?Key::R:Key::L);
	if(std::abs(x-downX)>60) return send(x<downX?Key::R:Key::L);
	if(dsInfo && downY<420 && downX<555) return send(Key::B);
	if(downY>=420) {
		if(downX>=80 && downX<280) return send(Key::B);
		if(downX>=360 && downX<560) return send(Key::A);
		return NONE;
	}
	auto pg=dsPage();
	if(downY<60) {
		if(downX>=555) return send(Key::Y);
		if(pg.end-pg.start>pg.capacity && downX>=315 && downX<550) return send(downX<430?Key::L:Key::R);
		return NONE;
	}
	for(int i=0;i<pg.count;++i) {
		if(downX<pg.x(i) || downX>=pg.x(i)+pg.width() || downY<pg.y(i) || downY>=pg.y(i)+pg.height()) continue;
		if(dsChoice>=0) { dsChoice=pg.first+i; return MOVED; }
		if(sel!=pg.first+i) {
			if(items[sel].section=="Recovery") message.clear();
			sel=pg.first+i; armed=-1; dsInfo=false;
			if(items[sel].kind==Item::INFO) refreshInfo();
			// Keep actions and service launches behind a separate deliberate activation.
			if(items[sel].kind==Item::ACTION || items[sel].kind==Item::PAGE) return MOVED;
		}
		return send(Key::A);
	}
	return NONE;
}

void Settings::dsHeader(const std::string& title,const std::string& subtitle,const std::string& copy,bool expanded)
{
	folio::Paper p{*be,s};
	// Three stacked panels leave one title strip from each ancestor visible.
	const bool profile=page==KEYBOARD && (entry==ENTRY_DS_MESSAGE || entry==ENTRY_DS_NAME);
	if(!expanded && (profile || langPick>=0 || dsEdit==1 || dsEdit==2 || dsEdit>=4)) {
		const int group=(langPick>=0 || dsEdit==7) ? 0 : dsEdit>=4 ? 1 : 2;
		const int leaf=profile ? (entry==ENTRY_DS_MESSAGE?3:0) :
		                group==0 ? (dsEdit==7?1:0) : group==2 ? dsEdit : dsEdit==6 ? 0 : dsEdit==4 ? 1 : 2;
		const std::string id=std::to_string(group);
		dsArt("help",0,280,640,120);
		dsArt("badge-"+id,0,320,120,120);
		dsPanel(120,320,520,40);
		textFit(dsGroups[group].label,true,32,130,323,492,Color::hex(0x222222),false);
		p.rect(0,360,640,120,0xffffff);
		dsArt("child-"+id+"-"+std::to_string(leaf),0,360,120,120);
		dsPanel(120,360,520,40);
		textFit(subtitle,true,32,130,363,492,Color::hex(0x222222),false);
		p.rect(122.5f,400,515,77.5f,0x252525);
		rnds::TextStyle style;
		style.font=R; style.size=30;
		if(R && rnds::layoutWrap(rnds::utf8to32(copy),style,493,3).size()==1)
			textFit(copy,false,30,130,419,493,Color::hex(0xffffff),false);
		else wrapped(copy,26,130,401,493,2,Color::hex(0xffffff));
		return;
	}
	float y=expanded?60:320;
	p.rect(0,y,640,480-y,0x252525);
	for(int j=0;j<2;j++) {
		dsPanel(120,y+j*40,520,40);
		textFit(j?subtitle:title,true,32,130,y+3+40*j,492,Color::hex(0x222222),false);
	}
	std::string icon="badge-"+std::to_string(4*dsTab+dsTile);
	if(page==NETWORKS) icon="child-6-0";
	else if(page==LIST && !inGroups && items[sel].section=="Recovery") icon="child-7-3";
	else if(page==LIST && !inGroups && items[sel].key=="folio_files") icon="child-6-2";
	else if(langPick>=0) icon="child-0-0";
	else if(dsEdit==1 || dsEdit==2) icon="child-2-"+std::to_string(dsEdit);
	else if(dsChild>=0) icon="child-"+std::to_string(4*dsTab+dsTile)+"-"+std::to_string(dsChild);
	dsArt(icon,0,y,120,120);
	// Centre the key and its caption together inside the dark help strip.
	auto hint=[&](char key,const char* caption,float cx,float cy,float width) {
		float size=28;
		float w=text(caption,true,size,0,0,Color(),false,0,true);
		while(w>width-40 && size>15) w=text(caption,true,--size,0,0,Color(),false,0,true);
		w=std::min(w,width-40);
		folio::keycap(*be,key,X(cx-(w+10)/2),X(cy),s,1,true);
		dsCenter(caption,cx+20,cy+2,width-40,size,0xffffff);
	};
	if(expanded) {
		hint('Y',"Close",380,y+100,466);
		helpText(copy,y+132,465,Color::hex(0xffffff));
	} else if(page==LIST && !inGroups && items[sel].key=="battery" && batteryReading && dsChoice<0) {
		hint('A',"Change indicator",250,440,240);
		hint('Y',"About readings",510,440,240);
	} else wrapped(copy,26,130,401,497,2,Color::hex(0xffffff));
}

void Settings::dsBattery(const folio::Power& b)
{
	folio::Paper p{*be,s};
	dsBand(0);
	const bool drawing=b.current!=folio::Power::unknown && b.current<0;
	const bool external=b.plugged || b.charging;
	const bool available=b.percent>=0;
	std::string state=!available?"No reading":external && drawing?"Plugged in, draining":
		b.full?"Full":external && b.current>0?"Charging":external?"Plugged in":
		b.discharging?"On battery":"Battery";
	dsCenter("Battery",320,30,550,34,0xffffff);
	dsPanel(24,76,592,226);
	dsCenter(available?std::to_string(b.percent)+"%":"--",123,127,160,54);
	dsCenter(state,123,217,178,26);
	// Ten segments show the same kernel percentage used by the Home screen.
	p.rect(49,165,145,35,0x393b42);
	p.rect(194,175,6,15,0x393b42);
	p.rect(52,168,139,29,0xffffff);
	for(int i=0;i<10;++i) {
		float x=55+13.5f*i;
		p.rect(x,171,11.5f,23,0xdddddd);
		if(b.percent>10*i) p.rect(x,171,1.15f*std::min(10,b.percent-10*i),23,b.percent<=20?0xc04633:0x328055);
	}
	p.rect(223,93,2,147,0xb8b8bd);
	auto row=[&](int i,const char* title,const std::string& value) {
		float cy=116+48*i;
		dsCenter(title,302,cy,145,26,0x454e57);
		dsCenter(value,497,cy,199,28);
	};
	char volts[20];
	std::snprintf(volts,sizeof volts,"%.2f V",b.voltage/1e6);
	row(0,"Voltage",b.voltage<0?"--":volts);
	row(1,drawing?"Draw":b.current>0?"Input":"Current",
	    b.current==folio::Power::unknown?"--":std::to_string((std::abs(b.current)+500)/1000)+" mA");
	row(2,"Counter",b.charge<0?"--":std::to_string(b.charge/1000)+" / "+std::to_string(b.capacity/1000)+" mAh");
	p.rect(38,245,564,2,0xababaf);
	std::string note="Time estimate unavailable";
	if(!available) note="Waiting for battery data";
	else if(external) note=drawing?"Device is drawing from the battery":"External power connected";
	else if(b.percent<=5 || (b.voltage>0 && b.voltage<=3400000)) note="Battery low. Save your game.";
	else if(b.mismatch()) note="Gauge readings differ. Time estimate paused.";
	else if(b.minutes>=0) {
		std::string left=b.minutes<5?"under 5 min":(b.minutes>=60?std::to_string(b.minutes/60)+" h ":"")+
			std::to_string(b.minutes%60)+" min";
		note="About "+left+" left at this load";
	} else if(b.charge>0 && b.current!=folio::Power::unknown && b.voltage>0 && b.discharging)
		note="Measuring usage for a time estimate...";
	dsCenter(note,320,272,551,28,0x234568);
}

void Settings::dsListDraw()
{
	auto pg=dsPage();
	auto& cur=items[sel];
	bool editing=dsChoice>=0;
	const bool scans=cur.key=="folio_cards";
	std::string title=scans?"Cartridge scans":editing?cur.label:cur.section;
	std::string desc=cur.key=="sys_boxart"?"Find DS cartridge fronts over Wi-Fi.":helpOf(sel);
	if(scans) {
		auto sep=scrapeLine.find('|');
		std::string detail;
		if(sep!=std::string::npos && scrapeLine.find(" cards")<sep) {
			detail=scrapeLine.substr(sep+1);
			if(detail=="Checking") detail="Checking saved cartridge fronts.";
			else if(detail=="GameTDB" || detail=="LaunchBox") detail="Searching "+detail+".";
		}
		if(dsInfo) {
			if(!detail.empty()) desc=detail+" "+desc;
		} else if(!message.empty()) desc=message;
		else if(!detail.empty()) desc=detail;
		else if(scrapeLine.find("cards paused")!=std::string::npos) desc="Check Wi-Fi and try again later.";
		else if(scrapeLine=="error card cache") desc="Cannot save artwork. Check TF1 space.";
		else desc="Find missing DS cartridge fronts over Wi-Fi.";
	}
	bool recovery=cur.section=="Recovery";
	if(recovery && dsInfo && !message.empty() && (cur.key=="folio_check" || cur.key=="folio_report" ||
	    cur.key=="folio_diagnose" || cur.key=="folio_battery_log")) desc=message;
	int at=editing?dsChoice:cur.at;
	if(at>=0 && at<(int)cur.hints.size() && !cur.hints[at].empty()) desc=cur.hints[at]+" "+desc;
	bool more=dsInfo || armed==sel;
	beginScreen(0);
	dsBackground(false);
	if(cur.key=="battery" && batteryReading) {
		if(!more) dsBattery(batteryReading());
		else desc="The percentage comes from the battery gauge. Counter shows measured charge and the gauge's full capacity. Time left uses recent drain and current. Allow two minutes of steady use. A game or brighter screens may change it.";
	} else if(!more && drawFolioClock) drawFolioClock();
	if(!more && desc.size()>64) {
		auto split=desc.rfind(' ',50);
		desc=desc.substr(0,split==std::string::npos?48:split)+"...  Y More";
	}
	dsHeader("Folio   /   "+(scans?title:cur.section),cur.key=="sys_boxart"?"Cartridge scans":
		editing?cur.label+"   /   "+cur.names[at]:cur.label,desc,more);
	if(cur.key=="about" && !aboutFacts.empty() && !more) {
		folio::Paper p{*be,s}; p.rect(0,0,640,320,0xfafafa);
		float step=std::min(34.f,310.f/aboutFacts.size()), y=4;
		for(const auto& row:aboutFacts) {
			textFit(row.first,true,step*.9f,18,y,215,Color::hex(0x333333),false);
			textFit(row.second,true,step*.9f,244,y,375,Color::hex(0x333333),false); y+=step;
		}
	}
	if(!more && cur.key=="hs_sync" && syncing()) syncBar(50,273,540);
	be->endScreen();
	beginScreen(1);
	dsBackground();
	int total=(pg.end-pg.start+pg.capacity-1)/pg.capacity;
	textFit(title,true,32,18,12,total>1?280:520,Color::hex(0xffffff),false);
	if(total>1) {
		for(int i=0;i<2;++i) {
			float x=i?485:315;
			dsPanel(x,7.5f,62.5f,45); dsCenter(i?">":"<",x+31,30,53,35);
		}
		dsCenter(std::to_string((pg.first-pg.start)/pg.capacity+1)+" / "+std::to_string(total),431,30,102,31,0xffffff);
	}
	dsKey("Y","?",555,7.5f,72.5f);
	for(int i=0;i<pg.count;++i) {
		int idx=pg.first+i;
		float x=pg.x(i),y=pg.y(i),w=pg.width(),h=pg.height();
		dsPanel(x,y,w,h,idx==pg.pos);
		if(recovery && !editing) {
			const auto& row=items[idx];
			const auto& k=row.key;
			std::string layer=k=="folio_check"?"child-7-0":k=="folio_restore"?"child-7-2":k=="folio_theme"?"child-5-2":
				k=="folio_reset"?"badge-0":k=="folio_previous"?"child-7-4":k=="folio_report"?"child-6-2":
				k=="folio_diagnose"?"child-7-3":k=="folio_battery_log"?"child-7-1":"child-7-5";
			dsArt(layer,x+12,y+18,54,54);
			if(k=="folio_battery_log") {
				dsCenter(row.label,x+73+(w-85)/2,y+29,w-85,28);
				dsCenter(diagnostics::recorder.state(),x+73+(w-85)/2,y+60,w-85,28,0x234568);
				continue;
			}
			const std::string label=idx==armed?"Press A again":k=="folio_theme"?"Restore theme":row.label;
			auto split=label.find(' ');
			const auto color=row.kind==Item::ACTION?0x97233c:0x222222;
			if(split!=std::string::npos && text(label,true,30,0,0,Color(),false,0,true)>w-85) {
				dsCenter(label.substr(0,split),x+73+(w-85)/2,y+29,w-85,28,color);
				dsCenter(label.substr(split+1),x+73+(w-85)/2,y+60,w-85,28,color);
			} else dsCenter(label,x+73+(w-85)/2,y+45,w-85,30,color);
			continue;
		}
		bool raw=false;
		std::string v=editing?"":rowValue(idx,raw);
		if(editing && idx==cur.at) {
			folio::Paper p{*be,s};
			p.rect(x+12,y+h/2-6,12,12,rnds::accent.base);
		}
		dsCenter(editing?cur.names[idx]:items[idx].key=="sys_boxart"?"Cartridge scans":items[idx].label,x+w/2,y+h/2-(v.empty()?0:15),w-(editing?54:20),v.empty()?35:32);
		if(!v.empty()) {
			AsNamed named(*this,raw);
			dsCenter(v,x+w/2,y+h/2+16,w-20,31,armed==idx?0xa82028:0x375778);
		}
	}
	if(scans && scraping()) {
		// The counter is already in the tile. Keep the bar off the clock
		// and omit the scraper's internal provider and system names.
		std::istringstream in(scrapeLine);
		std::string state;
		int current=0,total=0;
		if(in>>state>>current>>total && total>0) {
			folio::Paper p{*be,s};
			p.rect(70,310,500,15,0x888888);
			p.rect(72.5f,312.5f,495,10,0xffffff);
			p.rect(72.5f,312.5f,495.f*std::clamp(current,0,total)/total,10,dsTint());
		}
	}
	dsKey("B",editing?"Cancel":"Go back",80,430,200);
	dsKey("A",editing || armed==sel?"Confirm":"Select",360,430,200);
	dsReveal();
	be->endScreen();
}

float Settings::dsSetupY(int i,int count) const
{
	return 207+(i-(count-1)*.5f)*std::min(82.f,340.f/std::max(1,count));
}

void Settings::dsSetupTop(const std::string& title,const std::string& status,const std::string& description)
{
	folio::Paper p{*be,s};
	beginScreen(0);
	dsBackground(false);
	if(slides[wsel]==SL_DONE) {
		time_t epoch=time(nullptr); struct tm local{}; localtime_r(&epoch,&local);
		char date[32]; strftime(date,sizeof date,"%m/%d/%Y    %H:%M",&local);
		auto setting=[&](const std::string& name) -> std::string {
			const Item* i=itemByKey(name);
			return i && i->at>=0 && i->at<(int)i->names.size()?i->names[i->at]:"";
		};
		int y=10;
		auto row=[&](const std::string& label,const std::string& value) {
			p.rect(15,y,610,46,0xffffff);
			textFit(label,true,30,25,y+5,216,Color::hex(0x555555),false);
			dsCenter(value,430,y+23,365,32);
			y+=51;
		};
		std::string language=setting("language");
		row("Language",language.empty()?"English":language);
		row("DS name",dsName().empty()?"Player":dsName());
		p.rect(15,y,610,46,0xffffff);
		text("Color",true,30,25,y+5,Color::hex(0x555555));
		p.rect(414,y+7,32,32,dsPalette[dsColor]); y+=51;
		row("Date and time",date);
		row("Birthday",std::to_string(dsMonth)+" / "+std::to_string(dsDay));
		row("Wi-Fi",wstat.connected?"Connected":"Offline");
		row("Time zone",setting("timezone"));
		row("Achievements",account("ra_user").empty()?"Skipped":"Account saved");
		row("Box art",scraping()?"Fetching artwork":scrapeShort());
		be->endScreen();
		return;
	}
	static const char* icons[]={"child-2-0","child-2-1","child-1-1","child-1-2","child-2-2",
		"child-6-0","child-1-2","child-7-3","child-5-2","child-7-2"};
	int step=std::clamp(wsel-(int)slides.size()+10,0,9), index=step%5;
	if(step<5) {
		for(int i=0;i<5;++i) {
			int x=40+120*i;
			dsPanel(x,240,80,80,i==index);
			p.rect(x+10,250,60,60,i<index?0xaaaaaa:0x555555);
			dsNumber(i+1,1,x+40,255,10);
			if(i<4) dsCenter(">",x+100,280,35,34);
			if(i<index) {
				for(int y=80+i*40;y<240;y+=6) p.rect(x+40,y,2.5,3,0x666666);
				if(i==0) dsCenter(dsName().empty()?"Player":dsName(),x+40,55,145,29,rnds::accent.base);
				else if(i==1) p.rect(x+30,85,22,22,dsPalette[dsColor]);
				else {
					time_t epoch=time(nullptr); struct tm t{}; localtime_r(&epoch,&t);
					char value[16]; strftime(value,sizeof value,i==2?"%m/%d/%Y":"%H:%M",&t);
					dsCenter(value,x+40,55+i*40,150,30,rnds::accent.base);
				}
			}
		}
		for(int j=0;j<16;++j) p.rect(80+120*index-j,320+2.5*j,2*j+2,2.5,0x777777);
	} else {
		dsArt(icons[step],260,15,120,120);
		dsCenter(status.empty()?title:status,320,173,596,35);
		for(int i=0;i<4;++i) {
			int x=100+120*i;
			dsArt(icons[i+5],x,230,80,80,i<index?.38f:1.f);
			if(i==index) dsArt("focus",x-2,228,84,84);
			if(i<3) dsCenter(">",x+100,270,35,34);
		}
	}
	dsArt(icons[step],0,360,120,120);
	dsPanel(120,360,520,40);
	textFit(title,true,32,132,362,490,Color::hex(0x252525),false);
	p.rect(120,400,520,80,0x262626);
	wrapped(description,29,131,405,498,2,Color::hex(0xffffff));
	be->endScreen();
}
