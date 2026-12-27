#pragma once
#include <ctime>

namespace banana::folio {
struct HomeTick {
	std::time_t last=0;
	bool armed=false;

	// Consult the lid marker at most once per wall second, including on the charger.
	template<class Away>
	bool advance(std::time_t wall, bool visible, Away away) {
		if (!visible) { armed=false; last=0; return false; }
		if (wall==last) return false;
		bool consecutive=armed && wall==last+1;
		last=wall;
		armed=!away();
		return consecutive && armed;
	}
};
}
