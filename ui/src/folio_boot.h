#pragma once
#include "soft.h"
#include "folio_shutdown.h"
#include "folio_birthday.h"
#include <cmath>
#include <algorithm>
#include <vector>

namespace banana::folio
{
	// Construct before the library worker starts. That worker may reload the
	// theme while the splash is on screen, so keep our own textures and font.
	class Boot
	{
		SoftBackend& be;
		float scale;
		bool birthday;
		rnds::TexPtr word, ds, seal, warning, prompt, outline;
		rnds::TexPtr logo, upper, lower, glow, accent;
		std::shared_ptr<rnds::Font> font;

		void line(const char* label, float size, float cx, float top, float alpha, uint32_t rgb = 0x202127)
		{
			if (!font || alpha <= 0) return;
			rnds::TextStyle style;
			style.font = font;
			style.size = size;
			auto text = rnds::layoutLine(rnds::utf8to32(label), style);
			auto mask = rnds::renderLine(text, style, scale, font->ascent(size));
			if (mask.bmp.empty()) return;
			auto tex = be.upload(mask.bmp, true);
			be.draw(tex, std::round((cx - text.width / 2.f) * scale) - mask.padX,
				std::round(top * scale) - mask.padY, tex->w, tex->h, rnds::Color::hex(rgb, alpha));
		}

	public:
		Boot(SoftBackend& backend, const std::string& assets, bool celebrate = false) : be(backend), scale(be.height() / 480.f), birthday(celebrate)
		{
			const auto& theme = rnds::themeFiles;
			auto image = [&](const std::string& path) -> rnds::TexPtr
			{
				if (path.empty()) return {};
				auto bmp = rnds::decodeFile(path);
				return bmp.empty() ? nullptr : be.upload(bmp, true);
			};
			auto layer = [&](const char* name) -> rnds::TexPtr
			{
				auto i = theme.icons.find(name);
				return i == theme.icons.end() ? nullptr : image(i->second);
			};
			word = layer("classic-word");
			ds = layer("classic-ds");
			seal = layer("classic-seal");
			outline = layer("classic-outline");
			warning = layer("classic-warning");
			prompt = layer("classic-prompt");
			if (classic()) return;
			logo = image(theme.logo);
			upper = layer("boot-upper-screen");
			lower = layer("boot-lower-screen");
			glow = layer("boot-halo");
			accent = layer("boot-accent");
			if (!theme.fontMedium.empty()) font = rnds::Font::load(theme.fontMedium);
			if (!font) font = rnds::Font::load(assets + "/fonts/PixelifySans-Medium.ttf");
		}

		bool classic() const { return word && ds && seal && outline && warning && prompt; }

		// Keep just the small boot mark. No reads from either card on shutdown.
		void keepMark() {
			warning.reset(); prompt.reset(); upper.reset(); lower.reset();
			glow.reset(); accent.reset(); font.reset(); logo.reset();
		}

		static void drawShutdown(SoftBackend& backend, const Boot* art,
			const std::vector<uint32_t>* snapshot, double ms)
		{
			const int w=backend.width(), h=backend.height();
			if (ms<Shutdown::clearMs || ms>=Shutdown::duration) {
				for(int side=0;side<2;++side) {
					auto out=backend.canvas(side);
					if(ms>=Shutdown::duration) std::fill_n(out,w*h,0xff000000u);
					else Shutdown::clear(out,snapshot[side].data(),w*h,ms);
				}
				return;
			}
			const float unit=h/192.f;
			const bool mark=art && art->word && art->ds && art->seal && art->outline;
			const float cx=mark?153.5f:128.f, cy=mark?79.5f:96.f;
			auto ring=[&](float x,float y,float width,float height,uint32_t rgb,float alpha) {
				if(alpha<=0) return;
				const float l=(x-width*.5f)*unit, top=(y-height*.5f)*unit;
				auto col=rnds::Color::hex(rgb,alpha);
				if(mark) backend.draw(art->outline,l,top,width*unit,height*unit,col);
				else {
					// A minimal pair of screens also works without the private layers.
					for(int i=0;i<2;++i) {
						backend.fill(l,top+i*(height-1)*unit,width*unit,unit,col);
						backend.fill(l+i*(width-1)*unit,top,unit,height*unit,col);
					}
				}
			};
			for(int side=0;side<2;++side) {
				backend.beginScreen(side);
				backend.fill(0,0,w,h,rnds::Color(1,1,1));
				if(side==0) {
					if(mark && Shutdown::ink(ms)>0) {
						auto color=rnds::Color(1,1,1,Shutdown::ink(ms));
						backend.draw(art->word,24*unit,63*unit,120*unit,17*unit,color);
						backend.draw(art->ds,164*unit,62*unit,72*unit,34*unit,color);
						backend.draw(art->seal,65*unit,133*unit,126*unit,34*unit,color);
					}
					for(int dir : {-1,1}) {
						for(int j=0;j<3;++j) {
							const auto e=Shutdown::echo(ms,j);
							ring(cx+dir*e.offsetX,cy+dir*(8+e.offsetY),e.width,e.width*.82f,0x666666,e.alpha);
						}
						ring(cx,cy+dir*(8+42*Shutdown::ramp(ms,885,1190)),18,15,dir==1?0x999999:0x111111,Shutdown::screens(ms));
					}
				}
				if(Shutdown::dim(ms)>0) backend.fill(0,0,w,h,rnds::Color(0,0,0,Shutdown::dim(ms)));
				backend.endScreen();
			}
		}

		void draw(double ms, bool first = false)
		{
			auto fade = [ms](double start, double duration)
			{
				return (float)std::clamp((ms - start) / duration, 0., 1.);
			};
			auto picture = [&](const rnds::TexPtr& tex, float x, float y, float w, float h, float alpha)
			{
				if (tex && alpha > 0) be.draw(tex, x * scale, y * scale, w * scale, h * scale, rnds::Color(1, 1, 1, alpha));
			};
			auto white = [&]{ be.fill(0, 0, be.width(), be.height(), rnds::Color(1, 1, 1)); };
			float ink = fade(60, 320), flash = fade(350, 120) * (1 - fade(550, 340));
			be.beginScreen(0);
			white();
			if (classic())
			{
				// The two displays converge before the echo rings expand outwards.
				const float unit = 2.5f * scale;
				auto ring = [&](float x, float y, float w, float h, uint32_t color, float a)
				{
					if (a > 0) be.draw(outline, (x-w/2)*unit, (y-h/2)*unit, w*unit, h*unit, rnds::Color::hex(color, a));
				};
				picture(word, 60, 157.5f, 300, 42.5f, fade(470,145));
				picture(ds, 410, 155, 180, 85, fade(520,270));
				picture(seal, 162.5f, 332.5f, 315, 85, fade(520,270));
				for (int dir : {-1, 1})
				{
					ring(153.5f, 79.5f+dir*(8+42*(1-fade(520,225))), 18, 15,
						dir==1 ? 0x999999 : 0x111111, fade(490,320));
					for (int j=0; j<3; ++j)
					{
						float u = fade(735+j*85,1180);
						if (u<=0 || u>=1) continue;
						float travel = 1-(1-u)*(1-u)*(1-u);
						float w = 18+22*std::sin(std::min(1.f,u*3.5f)*3.141593f);
						ring(153.5f+dir*(j-1)*45*travel,79.5f+dir*(8+55*travel),w,w*.82f,
							0x666666,.64f*std::pow(1-u,1.75f));
					}
				}
				if (birthday && !first && ms>1850)
					birthdayCake(be,320*scale,85*scale,3.5f*scale,fade(1850,260));
				be.endScreen();
				be.beginScreen(1);
				white();
				if (!first) {
					picture(warning,0,0,640,410,fade(445,140));
					if (ms>=2310) {
						// The prompt fades in and out while the health notice stays still.
						const double phase=std::fmod(ms-2310.,1200.);
						picture(prompt,0,410,640,70,Shutdown::ramp(phase,0,350)*(1-Shutdown::ramp(phase,600,990)));
					}
				}
				be.endScreen();
				return;
			}
			if (logo)
			{
				picture(logo, 120, 212.25, 400, 55.5, ink);
				picture(upper, 336, 212.25, 36.5, 28, ink);
				picture(lower, 336, 240.25, 36.5, 27.5, ink);
				picture(glow, 318, 222.25, 72.5, 63.5, flash);
				picture(accent, 336, 240.25, 36.5, 27.5, flash);
			}
			else
			{
				line("FOLIO", 64, 252, 198, ink);
				line("DS", 64, 436, 198, ink);
				for (int i = 0; i < 2; ++i)
				{
					float y = 211 + 30 * i;
					be.fill(348 * scale, y * scale, 39 * scale, 28 * scale, rnds::Color::hex(0x202127, ink));
					be.fill(352 * scale, (y + 4) * scale, 31 * scale, 20 * scale, rnds::Color(1, 1, 1));
				}
				be.fill(352 * scale, 245 * scale, 31 * scale, 20 * scale, rnds::Color::hex(0x4baaff, flash));
			}
			be.endScreen();
			be.beginScreen(1);
			white();
			float info = fade(420, 220);
			// Keep the safety heading and warning mark together across fonts.
			if (font && info > 0)
			{
				rnds::TextStyle heading;
				heading.font = font;
				heading.size = 28;
				const char* title = "WARNING - HEALTH AND SAFETY";
				float w = rnds::layoutLine(rnds::utf8to32(title), heading).width;
				float x = 320 - (w + 45) / 2;
				for (int i = 0; i < 13; ++i)
				{
					float y = (84 + i * 2.5f) * scale;
					be.fill((x + 15 - i * 1.25f) * scale, y, (2.5f + i * 2.5f) * scale, 2.5f * scale,
						rnds::Color::hex(0x222222, info));
					if (i > 2 && i < 12)
						be.fill((x + 18 - i * 1.25f) * scale, y, (i * 2.5f - 3.5f) * scale, 2.5f * scale,
							rnds::Color::hex(0xfddb27, info));
				}
				be.fill((x + 14) * scale, 95 * scale, 4 * scale, 10 * scale, rnds::Color::hex(0x171717, info));
				be.fill((x + 14) * scale, 107 * scale, 4 * scale, 4 * scale, rnds::Color::hex(0x171717, info));
				line(title, 28, 342.5f, 84, info);
			}
			line("Before playing, read the safety", 26, 320, 165, info);
			line("information for your handheld.", 26, 320, 201, info);
			line("Take regular breaks while playing.", 26, 320, 255, info);
			line("Touch the screen to continue.", 26, 320, 396, fade(850, 120), 0x385078);
			be.endScreen();
		}
	};
}
