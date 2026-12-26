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

		// Hand-gridded glyphs. The colors identify sections even when a
		// translated label needs to scroll.
		void badge(const std::string& section, float cx, float cy, float dot = 5) const
		{
			int group = section == "Look & sound" ? 0 : section == "Sleep & power" || section == "Power" ? 1 :
				section == "Nintendo DS" ? 2 : section == "Other systems" ? 3 : section == "Network" ? 4 : 5;
			static constexpr uint32_t colors[] = {0x65cb83, 0x79afff, 0xffb558, 0xbda0f4, 0x5ccdd7, 0xf58b9c};
			static const char* const glyphs[][16] = {
				{
					".......##.......", ".......##.......", "..##........##..", "..##..####..##..",
					".....#wwww#.....", "....#wwwwww#....", "...#wwwwwwww#...", "##.#wwwwwwww#.##",
					"##.#wwwwwwww#.##", "...#wwwwwwww#...", "....#wwwwww#....", ".....#wwww#.....",
					"..##..####..##..", "..##........##..", ".......##.......", ".......##......."
				}, {
					"......###.......", "....##ww#.......", "...#www#....#...", "..#www#....###..",
					".#wwww#.....#...", ".#wwww#.........", "#wwwww#.........", "#wwwww#.........",
					"#wwwwww#........", "#wwwwwww##....##", ".#wwwwwwww####w#", ".#wwwwwwwwwwww#.",
					"..#wwwwwwwwwww#.", "...#wwwwwwwww#..", "....##wwwww##...", "......#####....."
				}, {
					"..############..", ".#wwwwwwwwwwww#.", ".#w##########w#.", ".#w#bbbbbblb#w#.",
					".#w#bbbbblbb#w#.", ".#w#bbbblbbb#w#.", ".#w##########w#.", "..############..",
					".##############.", "#wwwwwwwwwwwwww#", "#ww##########ww#", "#w##bbbblbbb##w#",
					"####bbblbbbb#w##", "#w##bblbbbbb##w#", "#ww##########ww#", ".##############."
				}, {
					"................", ".....###........", "........#.......", "........#.......",
					"..############..", ".#wwwwwwwwwwww#.", ".#ww#wwwwwwwrw#.", "#ww###wwwwrwww#.",
					"#www#wwwwwwwbww#", "#wwwwwwwwwbwwww#", "#wwww######wwww#", "#www#......#www#",
					"#ww#........#ww#", ".##..........##.", "................", "................"
				}, {
					"................", ".....######.....", "...##########...", "..###......###..",
					".##..........##.", "#....######....#", "...##########...", "..###......###..",
					"...#..####..#...", ".....######.....", "....##....##....", "................",
					".......##.......", "......####......", ".......##.......", "................"
				}, {
					".........####...", "........#ww#....", ".......#ww#.....", ".......#ww#....#",
					".......#www####w", ".......#wwwwwww#", "......#wwwwwww#.", ".....#wwww####..",
					"....#wwww#......", "...#wwww#.......", "..#wwww#........", ".#wwww#.........",
					"#wwww#..........", "#w#w#...........", "#ww#............", ".##............."
				}
			};
			const float x = cx - 10 * dot, y = cy - 10 * dot;
			panel(x, y, 20 * dot, 20 * dot, colors[group]);
			for (int j = 0; j < 16; ++j) for (int i = 0; i < 16; ++i)
			{
				char v = glyphs[group][j][i];
				if (v == '.') continue;
				uint32_t color = v == 'w' ? 0xffffff : v == 'b' ? 0x70b1eb : v == 'l' ? 0xcceeff : v == 'r' ? 0xed5254 : 0x30333d;
				rect(x + (2 + i) * dot, y + (2 + j) * dot, dot, dot, color);
			}
		}
	};
}
