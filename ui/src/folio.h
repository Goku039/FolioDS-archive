#pragma once
#include "../rnds/RndsUI.h"
#include <cmath>

namespace banana::folio
{
	// One dot is one pixel at DS resolution. Round endpoints, not widths, so
	// the rows of a sprite meet at both 2.5x and 4x physical scales.
	struct Paper
	{
		rnds::Backend& be;
		float scale;

		void rect(float x, float y, float w, float h, uint32_t c) const
		{
			float l = std::round(x * scale), t = std::round(y * scale);
			be.fill(l, t, std::round((x + w) * scale) - l, std::round((y + h) * scale) - t, rnds::Color::hex(c));
		}
		void grid() const
		{
			rect(0, 0, 640, 480, 0xfafafa);
			for (int x = 0; x < 640; x += 20) rect(x, 0, 2.5, 480, 0xe4e5e8);
			for (int y = 0; y < 480; y += 20) rect(0, y, 640, 2.5, 0xe4e5e8);
		}
		void panel(float x, float y, float w, float h, uint32_t face, bool focus = false) const
		{
			rect(x, y, w, h, 0x444750);
			rect(x + 2.5, y + 2.5, w - 5, h - 5, 0xa3a7af);
			rect(x + 2.5, y + 2.5, w - 10, h - 10, 0xffffff);
			rect(x + 7.5, y + 7.5, w - 15, h - 15, face);
			if (!focus) return;
			for (int i : {0, 1}) for (int j : {0, 1})
			{
				auto color = rnds::accent.base;
				rect(x - 5 + i * (w - 15), y - 5 + j * (h + 2.5), 25, 7.5, color);
				rect(x - 5 + i * (w + 2.5), y - 5 + j * (h - 15), 7.5, 25, color);
			}
		}
	};

	inline const char* groupSprite(const std::string& section)
	{
		if (section == "Nintendo DS") return "nds";
		if (section == "Other systems") return "gba";
		if (section == "Look & sound") return "picture";
		if (section == "Network") return "phone";
		if (section == "Sleep & power" || section == "Power") return "moon";
		return "gear";
	}
}
