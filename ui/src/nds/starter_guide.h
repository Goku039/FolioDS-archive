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
		{"Ladida Plains | Find Toads","Use Joy to float up to higher platforms.","Try Gloom to water a growing plant.","Break the boxes holding Toads before the goal."}}},
	{"ATRE","ATRP",{
		{"Standard / First lines","Choose Standard and start at level one.","Rotate the blocks to leave a flat surface.","Complete a horizontal row to clear it."},
		{"Standard / Four lines","Leave one edge column empty as you stack.","Hold the long piece until the gap is four deep.","Drop it vertically into the gap to clear four lines."}}},
	{"AZWE","AZWP",{
		{"Wario / First games","Choose Wario on the character screen.","Read the short command before each game.","Tap the target before the fuse runs out."},
		{"Wario / Boss stage","Watch the remaining chances between games.","Use small taps as the games speed up.","Beat the longer boss game to open more stages."}}},
	{"YLZE","YLZP",{
		{"Built to Scale / Practice","Listen to the count before the parts arrive.","Watch two blocks slide into line.","Tap in time to launch the rod through them."},
		{"Built to Scale / Keep the beat","Count the beats even when the view changes.","Use the same timing as the practice round.","Earn an OK or better to unlock the next game."}}},
	{"AOSE","AOSP",{
		{"Agents / First assignment","Pick the easiest difficulty and a mission.","Tap each numbered marker as its ring closes.","Follow the numbers to finish the phrase."},
		{"Agents / Moving targets","Hold the stylus on the start of a slider.","Trace the ball and follow any return arrows.","Spin around the centre when a spinner appears."}}},
	{"AWRE","AWRP",{
		{"Campaign / Jake's Trial","Start Campaign and select the first mission.","Check the enemy attack range before moving.","Attack from a city or wood for extra defence."},
		{"Jake's Trial / Finish","Use Jake's bonus to attack from plains.","Hit damaged units before they can counter.","Destroy the remaining enemy forces to win."}}},
	{"AMHE","AMHP",{
		{"Celestial Archives / Entry","Land the gunship at Celestial Archives.","Use the Scan Visor to read the door controls.","Switch to Combat Visor to deal with enemies."},
		{"Celestial Archives / Exploration","Scan the blue force field for its lock.","Look for switches in the surrounding rooms.","Use Morph Ball to enter narrow passages."}}},
	{"ATKE","ATKP",{
		{"Rainbow paths / Drawing","Start the main adventure and watch Kirby roll.","Draw a short rainbow ramp up to a ledge.","Lift the stylus to let your ink refill."},
		{"Rainbow paths / Enemies","Tap an enemy to stun it.","Tap Kirby to dash into the stunned enemy.","Draw a path through the rings toward the exit."}}},
	{"AMQE","AMQP",{
		{"Mushroom Mayhem / First minis","Start the first room and find the exit door.","Slide a Mini Mario to send it walking.","Use the pink blocks to bridge gaps."},
		{"Mushroom Mayhem / Group exit","Check the route before starting the next Mini.","Guide each Mini past the same gap.","Send them through the exit close together."}}},
	{"A3YE","A3YP",{
		{"Windmill Village / Set sail","Meet Marine and Tails at Windmill Village.","Complete the tutorial and board the Wave Cyclone.","Draw a sea route toward the marked island."},
		{"Plant Kingdom / Materials","Clear both acts and face the boss.","Collect the materials awarded at the finish.","Return to Tails to check the next vessel."}}},
	{"AWLE","AWLP",{
		{"Day 1 / Shibuya","Read the mission on Neku's phone.","Leave the Scramble Crossing for the statue.","Find Shiki and form a pact at Hachiko."},
		{"Day 1 / Noise","Follow the pin tutorials with Shiki.","Drag across empty ground to use fire.","Keep moving between attacks until the Noise fall."}}},
	{"BSLE","BSLP",{
		{"University / Learn to write","Follow the tutorial to open the notepad.","Type the requested object and confirm it.","Drag the object from the tray into the scene."},
		{"University / Reach the Starite","Look at the height of the Starite.","Create a ladder or wings to reach high places.","Move Maxwell to the Starite to finish."}}},
	{"A2GE","A2GP",{
		{"The Lost Turnabout / Court","Read Maggey Byrde's profile in the Court Record.","Check how the victim fell in the autopsy report.","Listen to Gumshoe explain the writing in the sand."},
		{"The writing / Contradiction","Look closely at the name in the crime photo.","Compare its spelling with the defendant's profile.","Present her profile at the claim about her name."}}},
	{"YG3E","YG3P",{
		{"Turnabout Memories / Mia","Study Phoenix's profile and the autopsy report.","Listen for what Phoenix says about Doug.","Press him on their meeting before the death."},
		{"Turnabout Memories / Evidence","Press the statement about pushing Doug.","Compare the fall with the cause of death.","Present the autopsy report on electrocution."}}},
	{"AGCE","AGCP",{
		{"Turnabout Trump / The club","Review the victim's profile and autopsy report.","Read the diagram of the poker room.","Listen to Phoenix describe the last hand."},
		{"Turnabout Trump / The cards","Examine the photo of the last hand.","Count the cards of each suit and value.","Compare both hands with the testimony."}}},
	{"C32E","C32P",{
		{"Turnabout Visitor / Office","Inspect the body in Edgeworth's office.","Examine the gun and the bullet hole.","Open Logic to review what you discovered."},
		{"Turnabout Visitor / Logic","Connect ideas that explain the weapon.","Recheck the scene after making a connection.","Compare the evidence with each new statement."}}},
	{"YLTE","YLTP",{
		{"London / The letter","Read Dr Schrader's letter and the enclosed map.","Follow the map puzzle to locate his flat.","Use the shoe icon to move to the next scene."},
		{"The flat / Investigation","Examine the door and solve its puzzle.","Search the room for clues to the professor's trip.","Inspect the ticket to learn which train to take."}}},
	{"C3JE","C3JP",{
		{"London / The invitation","Read the letter from the future Luke.","Follow the directions to the clock shop.","Talk to the people outside before entering."},
		{"Clock shop / The clock","Inspect the large clock inside the shop.","Solve the mechanism puzzle to set it moving.","Return outside and compare the street with before."}}},
	{"AWIE","AWIP",{
		{"Room 215 / Check in","Approach the front desk at Hotel Dusk.","Ring the bell and speak with Dunning.","Complete the registration and take the key."},
		{"Room 215 / Settle in","Use the map to find the stairs.","Go upstairs and find room 215.","Use the room key on the lock and inspect the room."}}},
	{"ACVE","ACVP",{
		{"The Lost Village / Arrival","Follow the opening fight with Celia's monsters.","Use the souls from the tutorial enemies.","Enter the castle grounds and find Yoko."},
		{"The Lost Village / Souls","Equip a red soul for a ranged attack.","Check the map for the nearest save room.","Explore the village paths to reach Flying Armor."}}},
	{"ACBE","ACBP",{
		{"The castle / Two heroes","Enter the castle with Jonathan and Charlotte.","Follow the Wind tutorials on working as a pair.","Switch characters to try weapons and spells."},
		{"City of Haze / First portrait","Find the painting leading to City of Haze.","Enter it and mark the nearest save room.","Use both characters to move heavy obstacles."}}},
	{"YR9E","YR9P",{
		{"Ecclesia / Glyph training","Follow Barlowe's lesson as Shanoa.","Hold Up near a glyph to absorb it.","Equip attack glyphs on both arms."},
		{"Monastery / First rooms","Alternate arm attacks as your magic recovers.","Absorb Magnes when you reach its glyph.","Use the magnetic anchors to cross high gaps."}}},
	{"ARGE","ARGP",{
		{"Fall City / First capture","Meet Spenser and listen to the Styler lesson.","Touch the target to begin a capture line.","Loop around it without touching its body."},
		{"Capture / Keeping a loop","Lift the stylus when the count reaches zero.","Let go early if an attack threatens your line.","Finish the lesson and follow Spenser to the base."}}},
	{"AKYE","AKYP",{
		{"Etria / The guild","Visit the Explorers Guild and register a guild.","Create adventurers and form a party of five.","Buy weapons and armour before entering the maze."},
		{"First stratum / Mapping","Accept the first mission at Radha Hall.","Mark the walls and paths on the lower screen.","Show the guard your map before reporting back."}}},
	{"YDQE","YDQP",{
		{"Angel Falls / First patrol","Defeat the monsters attacking the travellers.","Return to the Observatory with Aquila.","Offer the Benevolessence at Yggdrasil."},
		{"Angel Falls / Help the villagers","Return to the village and speak to the guardian.","Find the lost keepsake and give it back.","Clean the stable and check the village at night."}}}
};
inline const Route* lookup(const std::string& code)
{
	for (const auto& route : routes)
		if (code==route.us || code==route.eu) return &route;
	return nullptr;
}
}
