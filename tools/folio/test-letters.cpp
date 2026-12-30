#include "folio_letters.h"
#include <cassert>
#include <iostream>
#include <set>

using Lab=banana::folio::LetterLab;
using banana::folio::lexicon::meanings;

int main()
{
	std::set<std::string_view> words;
	for (auto data : {Lab::answers,Lab::extra}) {
		assert(data.size()%5==0);
		std::string_view last;
		for (size_t i=0;i<data.size();i+=5) {
			auto word=data.substr(i,5);
			assert(word>last && words.insert(word).second && Lab::accepts(word));
			for (char c : word) assert(c>='A' && c<='Z');
			last=word;
		}
	}
	assert(!Lab::accepts("FOUR") && !Lab::accepts("PLANET") && !Lab::accepts("QQQQQ"));
	assert(Lab::accepts("ABLER") && Lab::answers.find("ABLER")==std::string_view::npos);
	Lab lab;
	auto cue=[&](const char* action) {
		const char* name=lab.move(action);
		assert(name);
		return std::string_view(name);
	};
	auto field=[&](const char *name) {
		banana::EV v;
		assert(lab.read(name,v) && v.isStr);
		return v.s;
	};
	std::set<std::string_view> drawn;
	for (size_t i=0;i<std::size(meanings);i++) {
		lab.select(true);
		auto& r=lab.round;
		assert(drawn.insert(r.answer()).second && !r.done());
		assert(field("answer").empty() && field("meaning").empty() && field("part").empty());
		r.draft=r.answer();
		assert(cue("enter")=="confirm" && r.won() && r.done() && r.used==1);
		assert(field("answer")==r.answer() && field("meaning").size()>=8 && field("meaning").size()<=120);
		assert(!field("part").empty());
	}
	auto prior=lab.round.answer();
	assert(cue("open")=="continue" && lab.round.answer()!=prior && !lab.round.used);
	auto& r=lab.round;
	auto apple=Lab::answers.find("APPLE");
	assert(apple!=std::string_view::npos && apple%5==0);
	r.card=apple/5;
	assert(lab.move("open") && lab.move("right") && lab.move("open") && r.draft=="QW");
	assert(lab.move("help") && !lab.move("enter") && !lab.move("erase") && !lab.move("A"));
	assert(lab.move("back") && !lab.tutorial && r.draft=="QW");
	assert(lab.move("x") && lab.move("next") && !r.used && !r.notice.empty());
	r.draft="QQQQQ";
	assert(cue("enter")=="notify" && !r.used && !r.notice.empty());
	assert(!lab.move("open"));
	r.draft="ALLEY";
	assert(r.submit() && !r.done());
	assert((r.marks[0]==Lab::Marks{Lab::Exact,Lab::Elsewhere,Lab::Absent,Lab::Elsewhere,Lab::Absent}));
	assert(lab.move("y") && r.clue==1);
	r.draft="PAPAL";
	assert(r.submit() && (r.marks[1]==Lab::Marks{Lab::Elsewhere,Lab::Elsewhere,Lab::Exact,Lab::Absent,Lab::Elsewhere}));
	assert(r.feedback[0]==Lab::Exact && r.feedback['L'-'A']==Lab::Elsewhere && r.feedback['Y'-'A']==Lab::Absent);
	assert(lab.move("peek") && r.clue==1);
	for (int i=2;i<6;i++) {
		r.draft="CRANE";
		assert(cue("next")==(i==5 ? "collapse" : "up"));
	}
	assert(r.done() && !r.won() && field("answer")=="APPLE" && field("meaning").find("fruit")!=std::string::npos);
	assert(!lab.move("Z") && !r.submit());
	assert(lab.move("enter") && !r.used && r.clue==-1 && field("meaning").empty());
	for (auto key:r.feedback) assert(key==Lab::Blank);
	std::cout<<"PASS "<<words.size()<<" guesses, "<<drawn.size()<<" wins with meanings, loss, repeated letters, clue and controls\n";
}
