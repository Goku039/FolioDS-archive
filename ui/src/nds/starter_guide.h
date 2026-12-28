#pragma once
#include <string>

// Opening routes are browsable prose. Only title_status and matching .steps
// packs may report the player's location. No filename or partial ID matching.
namespace banana::nds::starter {
struct Page { const char *title, *first, *second, *third; };
struct Route { const char *us, *eu; Page pages[2]; };
inline constexpr Route routes[] = {
	{"YGXE","YGXP",{
		{"Yu Jian | Escape","Break the submerged car window by tapping it.","Swim to the shore marker and climb out.","Follow the radar to the marked car."},
		{"Yu Jian | Reach Kenny","Use the touch screen to start the car.","Follow the GPS route to Kenny's restaurant.","Stop in the marker, then follow the safehouse route."}}},
	{"BGTE","BGTP",{
		{"Chapter 1 | Junkyard","Enter the ghost world and move to the desk lamp.","Return to the living world and use Trick.","Follow Ray's lesson to rewind the shooting."},
		{"Four minutes earlier","Move through nearby cores toward the gunman.","Use Trick to distract him before he fires.","Reach the wrecking ball and release it."}}},
	{"YKGE","YKGP",{
		{"Day 8 | The first mission","Talk to Saix in the Grey Area.","Accept the tutorial and head out with Axel.","Follow Axel through Twilight Town."},
		{"Finish the assignment","Check the map for the next destination.","Open the chest Axel points out.","Return to the dark corridor when RTC appears."}}},
	{"YLGE","YLGP",{
		{"Cantina | Start the story","Enter the Episode I doorway.","Choose Chapter 1, Negotiations, in Story mode.","Defeat the battle droids in the first corridor."},
		{"Negotiations | Keep moving","Use the Force on sparkling objects.","Switch to the protocol droid at matching panels.","Activate the panel to open the next door."}}},
	{"ARME","ARMP",{
		{"Peach's Castle | The past","Follow Toadsworth's battle lesson as Baby Mario.","Jump on Baby Bowser and time a second press.","Jump just before his attack lands to dodge."},
		{"Peach's Castle | The present","Look for the Refreshroom in the castle.","Return to the room with Toadsworth.","Investigate the time machine when it returns."}}},
	{"ASCE","ASCP",{
		{"Leaf Storm | Act 1","Start Sonic's story and enter Leaf Storm.","Collect rings before trying a speed boost.","Use springs to reach the upper paths."},
		{"Leaf Storm | Act 2","Clear the first goal, then select Act 2.","Use aerial tricks to refill the Tension Gauge.","Finish Act 2 to reach the boss fight."}}},
	{"ASTE","ASTP",{
		{"Story | Pick a Jedi","Select Anakin or Obi-Wan and start the first level.","Move right and clear the first group of droids.","Block incoming blaster fire before closing in."},
		{"Boarding the cruiser","Clear each wave until the path opens.","Jump over hazards and follow the direction arrow.","Spend earned points on an upgrade after the stage."}}},
	{"YFEE","YFEP",{
		{"Normal | Prologue","Choose Normal for the introductory maps.","Move Marth into range of the first enemy.","Check the combat forecast before attacking."},
		{"Prologue | Seize","Finish the enemy guarding the objective.","Move Marth onto the marked throne.","Choose Seize to complete the map."}}},
	{"ASME","ASMP",{
		{"Castle grounds | The key","As Yoshi, find the rabbit outside the castle.","Catch it with your tongue to get the key.","Unlock the castle and take the left ground-floor door."},
		{"Bob-omb Battlefield | Star 1","Jump through the Bob-omb painting.","Follow the path up the mountain to King Bob-omb.","Catch his bombs and spit them back at him."}}},
	{"A2DE","A2DP",{
		{"World 1-1 | First flag","Choose World 1-1 on the map.","Hit the question blocks and take the Mega Mushroom.","Run right to the flagpole."},
		{"World 1-2 | Secret exit","Reach the last tilting platform underground.","Raise the right side, jump up and run above the exit.","Enter the hidden pipe to reach the red flag."}}},
	{"C2SE","C2SP",{
		{"Beach Cave | The relic","Choose a partner after the quiz.","Follow Koffing and Zubat into Beach Cave.","Take the stairs down through four floors."},
		{"Beach Cave Pit","Keep your partner close before the fight.","Focus on one opponent at a time.","Recover the relic and go to Wigglytuff's Guild."}}}
};
inline const Route* lookup(const std::string& code)
{
	for (const auto& route : routes)
		if (code==route.us || code==route.eu) return &route;
	return nullptr;
}
}
