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
		{"Beach Cave Pit","Keep your partner close before the fight.","Focus on one opponent at a time.","Recover the relic and go to Wigglytuff's Guild."}}},
	{"AZEE","AZEP",{
		{"Mercay | Find a sword","Follow Ciela to Oshus and speak to him.","Check the bridge and the blocked path north.","Return to Oshus and visit his storehouse."},
		{"Mercay | The shortcut","Count the palm trees on the beach.","Draw that number on the storehouse sign.","Take the sword and train with Oshus."}}},
	{"BKIE","BKIP",{
		{"Aboda | First train ride","Meet Alfonzo and board the train.","Follow the route to Castle Town.","Use the whistle to clear animals off the track."},
		{"Castle Town | Graduation","Stop at the station and walk to the castle.","Enter the ceremony and speak to Zelda.","Read her letter and mark the route on your map."}}},
	{"ADME","ADMP",{
		{"Town Hall | Moving in","Answer the questions during the taxi ride.","Talk to Pelly inside Town Hall.","Use the map to find and enter your house."},
		{"Tom Nook | First job","Leave your house and speak to Tom Nook.","Go to his shop and put on the work uniform.","Plant the saplings and flowers outside the shop."}}},
	{"YQUE","YQUP",{
		{"Truce | The fair","Go downstairs and talk to your mother.","Leave home and head north to Leene Square.","Go past the bell and check on the girl you hit."},
		{"Leene Square | Telepod","Return the pendant and invite Marle along.","Visit the candy stall before going north.","Try the left pod and watch Marle take her turn."}}},
	{"AGYE","AGYP",{
		{"The First Turnabout | Court","Check the defendant in the Court Record.","Read the autopsy report for the cause of death.","Listen to the witness without presenting yet."},
		{"Cross-examination | Time","Find the statement about the time of discovery.","Compare it with the time of death.","Present the autopsy report at the contradiction."}}},
	{"A5FE","A5FP",{
		{"Road to St. Mystere","Read the letter from Lady Dahlia.","Look for a village connected by one route.","Circle your choice on the map and submit it."},
		{"Drawbridge | Into town","Speak to Franco beside the bridge.","Compare the crank shapes with the socket.","Drag the matching crank into place."}}},
	{"A8TE","A8TP",{
		{"Story Mode | First board","Pick a character and enter Wiggler's Garden.","Check the map for the current Star.","Choose the shortest path at the next junction."},
		{"Wiggler | Win the board","Win minigames to build a supply of coins.","Reach the Star and buy it before a rival does.","Finish ahead on Stars to face Petey Piranha."}}},
	{"BWBE","BWBP",{
		{"Day | Defend the lawn","Plant a Peashooter on the left of the lane.","Tap falling sun to collect it.","Plant a second Peashooter as the wave grows."},
		{"Day | Build a sun supply","Plant a Sunflower near the house.","Watch which row the first zombie enters.","Place a Peashooter in that row and add more sun."}}},
	{"CLJE","CLJP",{
		{"Peach's Castle | First battle","Jump on Bowser as Mario.","Press A as Mario lands to deal more damage.","Jump over the flame when Bowser attacks."},
		{"Inside Bowser | Find Luigi","Follow the passage through the Trash Pit.","Use the jump blocks and collect mushrooms.","Look for Luigi and free him from the debris."}}},
	{"AKWE","AKWP",{
		{"World 1 | Prism Plains","Swallow an enemy with a special ability.","Float over the gaps and enter the doors.","Pick up a chest and keep its bubble in your belly."},
		{"Prism Plains | Treasure","Check above the main path for hidden doors.","Use a copied attack to break blocks.","Carry the treasure through the goal door."}}},
	{"AYWE","AYWP",{
		{"World 1 | Carry Baby Mario","Eat a small enemy and make an egg.","Aim at a winged cloud and throw the egg.","Use a flutter jump to cross the gap."},
		{"World 1 | Reach the goal","Collect stars to extend the rescue timer.","Touch the middle ring to save a checkpoint.","Pass through the goal ring with the baby."}}},
	{"ASPE","ASPP",{
		{"Ladida Plains | First steps","Move right and swing Perry at enemies.","Pick up an enemy and let Perry absorb it.","Use the stored energy to activate a vibe."},
		{"Ladida Plains | Find Toads","Use Joy to float up to higher platforms.","Try Gloom to water a growing plant.","Break the boxes holding Toads before the goal."}}}
};
inline const Route* lookup(const std::string& code)
{
	for (const auto& route : routes)
		if (code==route.us || code==route.eu) return &route;
	return nullptr;
}
}
