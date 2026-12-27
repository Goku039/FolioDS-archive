#pragma once

#include "../../rnds/RndsRaster.h"
#include <algorithm>
#include <cmath>

namespace banana::nds
{
	// Midpoint of the visible ink in a rendered A8 line, in device pixels.
	// Cache with the texture so padding and uneven letter bearings don't move labels.
	struct LabelCenter
	{
		float x = 0, y = 0;

		static LabelCenter from(const rnds::Bitmap& b)
		{
			int left = b.w, top = b.h, right = 0, bottom = 0;
			if (b.alpha)
				for (int row = 0; row < b.h; ++row)
					for (int col = 0; col < b.w; ++col)
						if (b.px[row * b.w + col] >= 64)
						{
							left = std::min(left, col);
							right = std::max(right, col + 1);
							top = std::min(top, row);
							bottom = std::max(bottom, row + 1);
						}
			return { (left + right) * 0.5f, (top + bottom) * 0.5f };
		}

		float left(float cx) const { return std::round(cx - x); }
		float top(float cy) const { return std::round(cy - y); }
	};
}
