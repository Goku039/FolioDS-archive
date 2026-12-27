#pragma once
#include "overlay.h"
#include "../complink.h"

namespace banana::nds
{
	std::unique_ptr<OverlayPage> makeGamePage(Overlay&, CompLink&, const std::string& path,
		const std::string& title, const std::string& data, const std::string& assets, const uint8_t* header);
}
