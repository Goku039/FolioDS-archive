// Kirby Super Star Ultra. Plain-text guidance and session-only navigation.
// A sampled location can point at a step. It never proves a clear.
#pragma once
#include <string>
#include <iterator>
#include <cstdint>
#include <algorithm>
namespace banana::nds::kirby
{
inline bool matches(const std::string& code)
{
	return code=="YKWE" || code=="YKWP" || code=="YKWJ" || code=="YKWK";
}
struct Goal { const char *mode, *place, *next, *tip, *after; };
inline constexpr Goal goals[] = {
	{"Spring Breeze","Green Greens","Hold B to inhale. Swallow with Down.","Follow the doors to Whispy Woods.","Dodge apples and spit them at the tree."},
	{"Spring Breeze","Float Islands","Swim with A or Y. Use B underwater.","Ride the Warp Star to the boss room.","Watch both lanes for Lololo and Lalala."},
	{"Spring Breeze","Bubbly Clouds","Climb the clouds toward Kracko.","Inhale a Waddle Doo and spit it back.","Move away when the cloud sweeps low."},
	{"Spring Breeze","Mt. Dedede","Enter the castle and face King Dedede.","Jump clear when his hammer comes down.","Inhale the stars he leaves and fire back."},
	{"Dyna Blade","Peanut Plains","Clear Green Greens to open this mode.","Follow the route through the plains.","Clear the exit to reach Mallow Castle."},
	{"Dyna Blade","Mallow Castle","Climb the first ladder to the upper floor.","Go left and copy Mirror from Simirror.","Hit the Bomb Block and enter for Switch 1."},
	{"Dyna Blade","Cocoa Cave","Go back to the route after Trial Room 1.","Clear the cave and open Candy Mountain.","Take Fire if you want to light fuses."},
	{"Dyna Blade","Candy Mountain","Find the side path with the fuse cannon.","In the next room, go left to the door.","Press Switch 2 to open Trial Room 2."},
	{"Dyna Blade","Dyna Blade's Nest","Pick a power in either trial room.","Dodge the talons as Dyna Blade dives.","Aim at her head when she touches down."},
	{"Gourmet Race","Pumpkin Grand","Pick Grand Prix and double-tap to dash.","Win the race for a 30-point bonus.","One tomato is worth three regular foods."},
	{"Gourmet Race","Corn Hall","Stay ahead through the narrow passages.","Take food along the shortest route.","Save long detours for when you trail."},
	{"Gourmet Race","Onion Garden","Pick a power suited to vertical travel.","Fly up the shafts and race to the goal.","Beat Dedede on total points."},
	{"The Great Cave Offensive","Sub-Tree","Find the first save room and save there.","Use Chests to check the first 13 items.","Beat Fatty Whale and take the trolley."},
	{"The Great Cave Offensive","Crystal","Explore the branches from the hub.","Check for 16 treasures before leaving.","Wait for your turn against Computer Virus."},
	{"The Great Cave Offensive","Old Tower","Enter the tower for 16 optional chests.","Defeat Chameleo Arm on the upper route.","Leave through the hub to reach Garden."},
	{"The Great Cave Offensive","Garden","Check all 15 chests for a full clear.","Dodge the hand and hit it after it lands.","Beat Wham Bam Rock and return to daylight."},
	{"Revenge of Meta Knight","Halberd","Finish Dyna Blade and Gourmet Race.","Save inside the Great Cave to unlock this.","On board, keep moving before time runs out."},
	{"Revenge of Meta Knight","Heavy Lobster","Keep ahead of the machine in the chase.","In the arena, dodge the small robots.","Attack between jumps, then move on."},
	{"Revenge of Meta Knight","Reactor","Stand in front of the crystal.","Move when the laser locks onto you.","Make its beam strike the crystal."},
	{"Milky Way Wishes","Floria","Clear the first five adventures.","Enter doors to change seasons.","Check the rightmost trees for Cutter in summer."},
	{"Milky Way Wishes","Aquarius","Look for Beam, Parasol and Sword.","Use B to clear enemies in the water.","Beat Fatty Whale at the end."},
	{"Milky Way Wishes","Skyhigh","Look for Jet, Wheel and Wing.","Try Wing to cross the open sky.","Beat Kracko to light the fountain."},
	{"Milky Way Wishes","Hotbeat","Look for Fire and Suplex.","Use invincibility to cross hot sections.","Watch for Chameleo Arm as it fades in."},
	{"Milky Way Wishes","Cavius","Look for Bomb, Hammer and Stone.","Use Hammer on stakes blocking the path.","Attack Wham Bam Rock after each slam."},
	{"Milky Way Wishes","Mekkai","Look for Plasma and Yo-Yo.","Charge Plasma while keeping your distance.","Save a charge for Heavy Lobster."},
	{"Milky Way Wishes","Halfmoon","Collect Mirror and Ninja.","Face Computer Virus in the last room.","Check the map for any unlit fountains."},
	{"Milky Way Wishes","Galactic Nova","Fly through the passage and fire ahead.","Destroy each pillar around the nucleus.","Dodge Marx when he splits apart."},
	{"The Arena","Survival tips","Clear Milky Way Wishes to enter.","Keep the five Maxim Tomatoes for low HP.","Win 13 fights to unlock Helper to Hero."},
	{"Revenge of the King","Road to Masked Dedede","Clear Milky Way Wishes to unlock this.","Fight through the harder rematches.","Avoid the cage walls in the last fight."},
	{"Meta Knightmare Ultra","Meta Points","Clear Revenge of the King first.","Spend 8 for speed or 10 to heal.","Keep 30 for Mach Tornado in a hard fight."},
	{"Helper to Hero","Survival tips","Win 13 fights in The Arena to enter.","Try Bonkers for Hammer at close range.","Keep health after Wham Bam Rock."},
	{"The True Arena","Final challenge","Clear the other main modes first.","Select The True Arena from The Arena.","Keep healing items for the final four."}
};
inline constexpr int count = int(std::size(goals));
struct Power { const char *name, *helper, *where, *tip; };
inline constexpr Power powers[] = {
	{"Cutter","Sir Kibble","Floria","Enter the tree from the right in summer."},
	{"Fighter","Knuckle Joe","Floria","Break the ice over the pond in winter."},
	{"Ice","Chilly","Floria","Use the far left winter door."},
	{"Beam","Waddle Doo","Aquarius","Use the arc to hit above and ahead."},
	{"Parasol","Parasol Waddle Dee","Aquarius","Shield against falling objects."},
	{"Sword","Blade Knight","Aquarius","Cut ropes and attack underwater."},
	{"Jet","Capsule J2","Skyhigh","Charge, then release to cross a gap."},
	{"Wheel","Wheelie","Skyhigh","Turn long flat paths into shortcuts."},
	{"Wing","Birdon","Skyhigh","Flap to climb, then dive at a target."},
	{"Fire","Burning Leo","Hotbeat","Light a fuse, then race to the cannon."},
	{"Suplex","Bugzzy","Hotbeat","Grab small foes and throw them."},
	{"Bomb","Poppy Bros. Jr.","Cavius","Throw over a ledge to hit a switch."},
	{"Hammer","Bonkers","Cavius","Pound stakes to open passages."},
	{"Stone","Rocky","Cavius","Drop onto stakes or enemies below."},
	{"Plasma","Plasma Wisp","Mekkai","Move the D-pad to build a charge."},
	{"Yo-Yo","Gim","Mekkai","Strike up through a platform."},
	{"Mirror","Simirror","Halfmoon","Reflect Force reaches through walls."},
	{"Ninja","Bio Spark","Halfmoon","Cling to walls above a pit."},
	{"Copy","Tac","Hidden planet","Scan an enemy to copy its power."}
};
inline constexpr const char* treasures[] = {
	"Gold Medal","Gold Coin","Whip","Crystal Ball","Lucky Cat","Seiryu Sword","Screw Attack","Echigo Candy","Phanto Mask","Star Stone","Beast's Fang","Bandanna","Seasons Heart",
	"Dime","Glass Slipper","Goblet","Saucepan","Brass Knuckle","Amber Rose","Fish Fossil","Beast Fossil","Machine Parts","Bucket","Power Paintbrush","100-Dollar Coin","Ancient Gem","Falcon Helmet","Cell Phone","Truth Mirror",
	"Star Tiara","Koopa Shell","Falchion","Warrior Shield","Unicorn's Horn","Three-Star Cane","Broken Bowl","Tut's Mask","Mr. Saturn","Armor","Treasure Box","Mannequin","Gold Crown","King's Cape","Model Ship","Sun Ring",
	"Gold Watering Can","Katana","Charm","Xmas Tree","Kong's Barrel","Ramia's Scale","Shiny Bamboo","Tire","Spirit Charm","Pegasus Wing","Raccoon Doll","Shell Whistle","Orichalcum","Platinum Ring","Triforce"
};
static_assert(std::size(treasures)==60);
// Location and mode numbers from the Japanese practice map. Route order
// follows the game, not a count of completed missions. Unknown rooms stay unknown.
struct Live
{
	int goal=-1, powerIndex=-1, switches=-1, stage=-1, room=-1;
	bool hasChests=false;
	uint64_t chests=0;
	std::string ability;
};
inline int goalFor(unsigned mode,unsigned stage)
{
	switch(mode)
	{
		case 0: return stage<4 ? int(stage) : -1;
		case 1: return stage<5 ? 4+int(stage) : -1;
		case 2: return stage<3 ? 9+int(stage) : -1;
		case 3: return stage<4 ? 12+int(stage) : -1;
		case 4: return stage<8 ? 16 : -1; // mode guidance, not a boss claim
		case 5: return stage<7 ? 19+int(stage) : stage==8 ? 26 : -1;
		case 6: return stage<5 ? 28 : -1;
		case 7: return 27;
		case 8: return 29;
		case 9: return 30;
		case 10: return 31;
		default: return -1;
	}
}
inline void abilityOf(unsigned id,Live& live)
{
	static const char* const names[]={"","Normal","Cutter","Mirror","Beam","Fighter","Suplex",
		"Yo-Yo","Wheel","Bomb","Ice","Fire","Plasma","Ninja","Stone","Wing","Jet","Copy",
		"Sword","Hammer","Parasol","Paint","Mike","Crash","Cook","Sleep"};
	if (!id || id>=std::size(names)) return;
	live.ability=names[id];
	for (int i=0;i<int(std::size(powers));++i)
		if (live.ability==powers[i].name) live.powerIndex=i;
}
}
