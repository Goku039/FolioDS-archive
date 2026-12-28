#pragma once
#include <ctime>
#include "overlay.h"
#include "../complink.h"

namespace banana::nds
{
	// The launcher already owns these counters for every library entry.
	struct GameHistory { int plays=0; long seconds=0; std::time_t last=0; };
	std::unique_ptr<OverlayPage> makeGamePage(Overlay&, CompLink&, const std::string& path,
		const std::string& title, const std::string& data, const std::string& assets, const uint8_t* header,
		GameHistory history={}, const std::string& firmware="/usr/share/banana");
}
