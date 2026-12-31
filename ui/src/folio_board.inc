// The picker owns its preview. Changing the preview never writes a preference.
// The existing A confirmation and B cancellation in pressGame stay authoritative.
bool Settings::stepBoard(double t)
{
	if (pgBoard==NO_BOARD || page!=GAME) {
		pgOpening = false; pgOpen = 0; pgHop = 1; pgChip = pgEmu; pgBoardTime = t;
		return false;
	}
	// U1 is a third spatial destination, never an emulator setting.
	const float wasOpen=pgOpen, wasHop=pgHop;
	const int previous=pgChip;
	const int chip = (pgBoard==U1 || pgBoard==OPTIONS) ? 3 : pgPreview ? pgPreview : pgSystemChip;
	const float target = pgBoard==SHUT ? 0.f : 1.f;
	const bool opening = pgBoard!=SHUT;
	const bool queued = chip!=pgChip && pgHop<1 && pgOld!=chip;
	const float dt = opening == pgOpening && (chip == pgChip || queued) ? std::max(0., t - pgBoardTime) : 0;
	pgOpening = opening;
	pgBoardTime = t;
	bool changed = pgOpen != target || pgHop < 1 || chip != pgChip;
	if (chip != pgChip) {
		if(pgHop<1 && pgOld==chip) {
			std::swap(pgOld,pgChip);
			pgHop=1-pgHop;
		} else if(pgHop>=1) {
			pgOld=pgChip; pgChip=chip; pgHop=0;
		}
		// A different third destination is picked up at the next landing.
	}
	if (!pgMotion) { pgOpen = target; pgHop = 1; }
	else {
		// Present a visible first step even when X and render share a timestamp.
		const float advance = opening && !wasOpen ? 16.f : dt;
		pgOpen = std::clamp(pgOpen + (target ? advance / 420.f : -dt / 320.f), 0.f, 1.f);
		pgHop = std::min(1.f, pgHop + dt / 180.f);
	}
	if (auto cue=board_audio::cue(wasOpen, pgOpen, wasHop, pgHop, previous!=pgChip, !opening, pgMotion))
		pgCue=cue;
	return changed;
}

bool Settings::boardMoving() const
{
	int target=(pgBoard==U1 || pgBoard==OPTIONS) ? 3 : pgPreview ? pgPreview : pgSystemChip;
	return page==GAME && pgBoard!=NO_BOARD && pgMotion &&
		(pgChip!=target || pgHop<1 || pgOpen != (pgBoard==SHUT ? 0.f : 1.f));
}

Settings::Result Settings::finishBoard()
{
	if(!mOpen || page!=GAME || pgBoard!=SHUT || pgOpen>0) return NONE;
	close();
	return pgArtDone || pgArtPicked ? TITLES : pgChanged ? CHANGED : CLOSED;
}

// Snapshot only the three card rectangles, once, before the menu takes
// ownership of the top screen. No file reads on the animation path.
void Settings::captureBoard(const SoftBackend& screen, bool shelf)
{
	auto crop = [&](int left,int top,int width,int height,bool rounded) {
		int w=screen.width(),h=screen.height();
		rnds::Bitmap b;
		b.w=width*w/640; b.h=height*h/480;
		b.px.resize(size_t(b.w)*b.h*4);
		const uint32_t* src=screen.pixels(0)+top*h/480*w+left*w/640;
		int r=rounded ? b.w/28 : 0;
		for (int j=0;j<b.h;j++) for (int i=0;i<b.w;i++) {
			int dx=std::max(0,r-std::min(i,b.w-1-i)),dy=std::max(0,r-std::min(j,b.h-1-j));
			if(dx*dx+dy*dy>r*r) continue;
			unsigned c=src[j*w+i];
			auto p=&b.px[4*(j*b.w+i)];
			p[0]=c>>16; p[1]=c>>8; p[2]=c; p[3]=255;
		}
		return b;
	};
	pgLid=shelf ? crop(168,87,304,330,true) : crop(189,97,262,284,true);
	if(shelf) for(int i=0;i<2;i++) {
		auto b=crop(i?507:0,187,133,230,false);
		// A one-game shelf has no neighbours. Do not darken empty paper.
		int dark=0;
		for(size_t j=0;j<b.px.size();j+=4) dark+=b.px[j]<125;
		if(dark>b.w*b.h/25) pgSides[i]=be->upload(b,false);
	}
}

// During rapid scrolling the previous frame may still show a different
// game. Compose just the chosen front once, from the new game record.
void Settings::fallbackCard(int mode)
{
	folio::Paper paper{*be,s};
	float left=189,top=97;
	auto art = [&](const std::string& path,bool cover) {
		if(path.empty()) return false;
		std::string id=(cover?"board-box:":"board-scan:")+path;
		auto it=cache.find(id);
		if(it==cache.end()) {
			auto bitmap=rnds::decodeFile(path);
			if(!bitmap.empty() && cover) bitmap=rnds::cover(rnds::coverWithoutStrip(bitmap),440,342);
			Cached entry;
			if(!bitmap.empty()) entry.tex=be->upload(bitmap,false);
			it=put(id,entry,bitmap);
		}
		const Cached& entry=keep(it);
		if(!entry.tex) return false;
		be->draw(entry.tex,X(left+(cover?21:0)),X(top+(cover?55:0)),X(cover?220:262),X(cover?174:284),Color(1,1,1,1));
		return true;
	};
	if (mode || !art(pgFront,false)) {
		paper.rect(left+5,top+5,252,274,0x313337);
		paper.rect(left+21,top+20,220,229,0xf9f9f9);
		if(mode!=1 || !art(pgCover,true)) {
			paper.rect(left+21,top+55,220,174,0xdde7eb);
			boardIcon(left+83,top+68,96);
			dsCenter(pgTitle,left+131,top+(pgIcon.empty()?141:193),202,26);
		}
		dsArt("card",left,top,262,284);
		if (dsArt("word",left+60,top+25.7f,86,11.2f)) {
			dsArt("ds",left+160.5f,top+25.1f,44.5f,21.85f);
			for(int dy : {26,38}) {
				paper.rect(left+147,top+dy,11.4f,10.4f,0x131418);
				paper.rect(left+148.3f,top+dy+1.3f,8.8f,7.8f,0xf7f6f2);
			}
			dsCenter("™",left+211,top+43,13,12);
		} else dsCenter("Nintendo DS",left+131,top+37,208,28);
		dsCenter("DS GAME CARD",left+131,top+239,186,17);
	}
}

void Settings::drawBoard(const std::string& global)
{
	if (pgLid.empty()) {
		fallbackCard(pgStyle);
		const auto* screen=dynamic_cast<const SoftBackend*>(be);
		if (!screen) return;
		be->endScreen();
		captureBoard(*screen,false);
		beginScreen(0);
	}
	folio::Paper paper{*be,s};
	auto ease=[](float u) { u=std::clamp(u,0.f,1.f); return u*u*u*(u*(6*u-15)+10); };
	// Start moving at once, ease to rest where the hinge takes over.
	const float rail=std::min(1.f,pgOpen*420.f/160.f);
	const float slide=rail*(1+rail-rail*rail), lift=ease((pgOpen*420.f-160.f)/260.f);
	paper.grid();
	for(int i=0;i<2;i++) if(pgSides[i]) {
		float dim=1-.56f*lift;
		be->draw(pgSides[i],X(i?507:0),X(187),X(133),X(230),Color(dim,dim,dim,1));
	}
	float w=304-42*lift,h=330-46*lift, x=320-w/2, y=87+64*lift;
	const float z=w/262;
	auto rect=[&](float a,float b,float dw,float dh,uint32_t ink) {
		paper.rect(x+a*z,y+b*z,dw*z,dh*z,ink);
	};
	auto label=[&](int i) -> std::string {
		return i ? GAME_EMU_NAMES[i] : global=="bananads" ? "BananaDS" : "SuperDrastic";
	};
	if(pgOpen>0) {
		if(!dsArt(pgInfrared?"board-ir":"board",x,y,w,h)) {
			rect(0,0,262,284,0x262a2f); rect(11,10,240,264,0x165d4f);
			for(int i=0;i<17;i++) rect(19+i*13,225,10,37+(i==0||i==7||i==16?7:0),0xf0cb6d);
		}
		// One moving package, three footprints. The settled widths and pin
		// positions line up with the illustrated U4, U2 and U1 contacts.
		struct Seat { float x,y,w,h; };
		static constexpr Seat seats[]={{51,67,52,40},{184,70,43,53},{43,119,112,68}};
		auto mark=[&](int id,bool active) {
			auto r=seats[id-1];
			float cx=x+(r.x+r.w/2)*z,cy=y+(r.y+r.h/2)*z;
			uint32_t ink=active?0xffffff:0xa6d4b7;
			if(id==3) dsCenter("Options",cx,cy,101*z,22*z,ink);
			else {
				dsCenter(id==1?"Super":"Banana",cx,cy-6*z,(r.w-5)*z,13*z,ink);
				dsCenter(id==1?"Drastic":"DS",cx,cy+6*z,(r.w-5)*z,13*z,ink);
			}
		};
		for(int id=1;id<=3;id++) mark(id,false);
		auto from=seats[pgOld-1],to=seats[pgChip-1];
		float u=ease(pgHop),arc=std::sin(pgHop*3.14159265f);
		auto mix=[&](float a,float b){return a+(b-a)*u;};
		float cw=mix(from.w,to.w),ch=mix(from.h,to.h);
		float a=mix(from.x,to.x),b=mix(from.y,to.y)-18*arc;
		rect(a+1,b+2+5*arc,cw,ch,0x0b392f);
		if(arc>.01f) {
			// Apply a four degree tilt in the direction of travel. Use one
			// vertical span per column so the bevel follows the leading edge.
			float slope=(to.x>from.x?1.f:-1.f)*.06993f*arc;
			for(int j=0;j<int(cw);j++) {
				float dy=(j-cw*.5f)*slope;
				rect(a+j,b+dy,1.1f,ch,0x090d19);
				rect(a+j,b+dy+1,1.1f,ch-4,0x172337);
				rect(a+j,b+dy+1,1.1f,1,0x525c6c);
			}
		} else {
			rect(a,b,cw,ch,0x060b11);
			rect(a+1,b+1,cw-2,ch-3,0x434e5a);
			rect(a+2,b+2,cw-4,ch-5,0x171e2b);
			rect(a+4,b+4,3,3,0x0b1016);
			mark(pgHop<.5f?pgOld:pgChip,true);
		}
	}
	// The front slides along the rails first, then lifts clear and tilts
	// five degrees. Rasterise the small turning lid only while it moves.
	float lw=304-205*lift, lh=330-223*lift;
	float cy=(252-76*slide)*(1-lift)+78*lift;
	if(pgLastLift!=lift || !pgLidTexture) {
		pgLastLift=lift;
		if(!lift) pgLidTexture=be->upload(pgLid,true);
		else {
			rnds::Bitmap out;
			out.w=std::max(1,int(X(lw*1.12f))); out.h=std::max(1,int(X(lh*1.12f)));
			out.px.resize(size_t(out.w)*out.h*4);
			float a=.08726646f*lift,c=std::cos(a),sn=std::sin(a);
			for(int v=0;v<out.h;v++) for(int u=0;u<out.w;u++) {
				float dx=u+.5f-out.w*.5f,dy=v+.5f-out.h*.5f;
				int i=int((.5f+(c*dx-sn*dy)/X(lw))*pgLid.w);
				int j=int((.5f+(sn*dx+c*dy)/X(lh))*pgLid.h);
				if(i>=0 && i<pgLid.w && j>=0 && j<pgLid.h)
					memcpy(&out.px[4*(v*out.w+u)],&pgLid.px[4*(j*pgLid.w+i)],4);
			}
			pgLidTexture=be->upload(out,false);
		}
	}
	float pad=lift?1.12f:1.f;
	be->draw(pgLidTexture,X(320-lw*pad/2),X(cy-lh*pad/2),X(lw*pad),X(lh*pad),Color(1,1,1,1));
	// A single legend on the board screen. The lower panel stays passive.
	paper.rect(0,440,640,40,rnds::accent.base);
	paper.rect(0,440,640,2,0x404348);
	if(pgBoard==SHUT || pgBoard==OPTIONS) {
		dsCenter(pgBoard==OPTIONS?"Game options":label(pgEmu),320,461,600,28,0xffffff);
		return;
	}
	auto arrow=[&](float cx,int dx,int dy) {
		for(int i=0;i<5;++i) {
			float span=2*i+1, pos=2-i;
			paper.rect(cx+(dx?pos*dx:-i)*2-1,461+(dy?pos*dy:-i)*2-1,
			           dx?2:2*span,dy?2:2*span,0xffffff);
		}
	};
	const bool options=pgBoard==U1;
	if(!options) {
		arrow(19,-1,0); arrow(204,1,0);
	}
	dsCenter(options?"Game options":label(pgPreview),112,461,157,28,0xffffff);
	arrow(246,0,options?-1:1);
	dsCenter(options?"Emulators":"Options",322,461,122,27,0xffffff);
	for(int i=0;i<2;++i) {
		float x=418+122*i;
		folio::keycap(*be,i?'A':'B',X(x),X(461),s);
		dsCenter(i?(options?"Open":"Set"):"Back",x+54,461,71,28,0xffffff);
	}
}

// Passive game details only. U1 opens the touch menu.
void Settings::drawChipControls()
{
	dsBackground();
	dsCenter("Nintendo DS",320,30,580,34,0xffffff);
	dsPanel(72,85,496,310);
	if(!boardIcon(270,122,100)) dsArt("child-4-0",270,122,100,100);
	{ AsNamed named(*this); dsCenter(pgTitle,320,269,454,39); }
	dsCenter("Nintendo DS Game Card",320,335,444,27,0x485865);
}

bool Settings::boardIcon(float x,float y,float size)
{
	if(pgIcon.empty()) return false;
	const std::string key="board-icon:"+pgIcon;
	auto it=cache.find(key);
	if(it==cache.end()) {
		auto icon=rnds::decodeFile(pgIcon);
		Cached c;
		if(!icon.empty()) c.tex=be->upload(icon,false);
		it=put(key,c,icon);
	}
	const auto& c=keep(it);
	if(!c.tex) return false;
	be->draw(c.tex,X(x),X(y),X(size),X(size),Color(1,1,1,1));
	return true;
}
