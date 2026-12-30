#pragma once
#include "expr.h"
#include "folio_words.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <numeric>
#include <vector>
#include <iterator>
#include <random>
#include <string_view>

namespace banana::folio {

struct LetterLab
{
	enum Mark { Blank, Absent, Elsewhere, Exact };
	static constexpr int tries=6;
	static constexpr std::string_view keys="QWERTYUIOPASDFGHJKLZXCVBNM";
	static constexpr int length=5;
	using Marks = std::array<Mark,length>;
	static constexpr std::string_view answers=lexicon::answers;
	static constexpr std::string_view extra=lexicon::extra;
	static_assert(answers.size()==length*std::size(lexicon::meanings));
	static bool accepts(std::string_view word)
	{
		if (word.size()!=length) return false;
		for (auto data : {answers,extra}) {
			int lo=0, hi=(int)data.size()/length;
			while (lo<hi) {
				int mid=lo+(hi-lo)/2;
				int cmp=data.substr(mid*length,length).compare(word);
				if (!cmp) return true;
				if (cmp<0) lo=mid+1;
				else hi=mid;
			}
		}
		return false;
	}

	// Count exact matches first. A spare copy can only be used once.
	static Marks grade(std::string_view answer, std::string_view guess)
	{
		Marks result{};
		int left[26]{};
		for (size_t i=0;i<answer.size();i++) {
			if (answer[i]==guess[i]) result[i]=Exact;
			else ++left[answer[i]-'A'];
		}
		for (size_t i=0;i<answer.size();i++) if (result[i]!=Exact) {
			int& remaining=left[guess[i]-'A'];
			result[i]=remaining ? Elsewhere : Absent;
			if (remaining) --remaining;
		}
		return result;
	}

	struct Round {
		std::string draft, notice;
		int card=-1;
		std::string_view answer() const { return card<0 ? std::string_view{} : answers.substr(card*length,length); }
		std::array<std::string,tries> words;
		std::array<Marks,tries> marks{};
		std::array<Mark,26> feedback{};
		int used=0, clue=-1;
		bool won() const { return used && words[used-1]==answer(); }
		bool done() const { return won() || used==tries; }
		bool submit()
		{
			if (done() || answer().empty()) return false;
			if (draft.size()!=length) notice="Enter five letters.";
			else if (!accepts(draft)) notice="Word not in the list. Try another.";
			else {
				auto& row=marks[used];
				row=grade(answer(),draft);
				for (size_t i=0;i<draft.size();i++) {
					auto& key=feedback[draft[i]-'A'];
					key=std::max(key,row[i]);
				}
				words[used++]=draft;
				draft.clear();
				notice.clear();
			}
			return true;
		}
		void peek()
		{
			if (clue>=0) return;
			for (int c=0;c<length;c++) {
				bool solved=false;
				for (int r=0;r<used;r++) if (marks[r][c]==Exact) solved=true;
				if (!solved) { clue=c; break; }
			}
			if (clue<0) notice="All positions have a green letter.";
		}
		std::string status() const
		{
			if (won()) return "Solved in "+std::to_string(used)+(used==1?" guess!":" guesses!");
			if (done()) return "The word was";
			if (!notice.empty()) return notice;
			if (clue>=0) return "Clue   "+std::string(1,answer()[clue])+" is letter "+std::to_string(clue+1)+".";
			return "Guess the five-letter word.";
		}
	};
	// A deck lasts for the launcher session. Keep the same card on re-entry.
	Round round;
	std::vector<int> deck;
	int focus=0;
	bool tutorial=false;
	void select(bool again=false)
	{
		if (round.card>=0 && !again) return;
		if (deck.empty()) {
			deck.resize(std::size(lexicon::meanings));
			std::iota(deck.begin(),deck.end(),0);
			static std::mt19937 rng((unsigned)std::chrono::high_resolution_clock::now().time_since_epoch().count());
			std::shuffle(deck.begin(),deck.end(),rng);
			if (deck.back()==round.card) std::swap(deck.front(),deck.back());
		}
		round=Round{};
		round.card=deck.back();
		deck.pop_back();
		focus=0;
	}
	// Return the theme cue for the action actually taken, or null for ignored input.
	const char* move(const std::string& arg)
	{
		if (arg=="prev" || arg=="help" || (tutorial && arg=="back")) {
			tutorial=!tutorial;
			return tutorial ? "group" : "back";
		}
		if (tutorial) return nullptr;
		if (round.done()) {
			if (arg!="next" && arg!="enter" && arg!="open") return nullptr;
			select(true);
			return "continue";
		}
		if (arg=="next" || arg=="enter") {
			const int before=round.used;
			if (!round.submit()) return nullptr;
			if (round.used==before) return "notify";
			if (round.won()) return "confirm";
			return round.done() ? "collapse" : "up";
		}
		if (arg=="left" || arg=="right" || arg=="up" || arg=="down") {
			constexpr int start[]={0,10,19,26};
			int row=focus<10 ? 0 : focus<19 ? 1 : 2;
			int col=focus-start[row], count=start[row+1]-start[row];
			if (arg=="left" || arg=="right")
				focus=start[row]+(col+(arg=="left"?count-1:1))%count;
			else {
				int next=(row+(arg=="up"?2:1))%3;
				int width=start[next+1]-start[next];
				focus=start[next]+std::clamp(col+(width-count)/2,0,width-1);
			}
			return "scroll";
		}
		round.notice.clear();
		if (arg=="x" || arg=="erase") {
			if (round.draft.empty()) return nullptr;
			round.draft.pop_back();
			return "down";
		}
		if (arg=="y" || arg=="peek") {
			round.peek();
			return round.clue>=0 ? "fav" : "notify";
		}
		if (arg.size()==1 && arg[0]>='A' && arg[0]<='Z') focus=(int)keys.find(arg[0]);
		else if (arg!="open") return nullptr;
		if ((int)round.draft.size()==length) return nullptr;
		round.draft+=keys[focus];
		return "key";
	}
	bool read(const std::string& field, EV& out) const
	{
		const auto& r=round;
		if (field=="help") out=EV(tutorial);
		else if (field=="answer") out=EV(r.done() ? std::string(r.answer()) : "");
		else if (field=="part") out=EV(r.done() ? lexicon::meanings[r.card].part : "");
		else if (field=="meaning") out=EV(r.done() ? lexicon::meanings[r.card].definition : "");
		else if (field=="focus") out=EV(focus);
		else if (field=="used") out=EV(r.used);
		else if (field=="done") out=EV(r.done());
		else if (field=="won") out=EV(r.won());
		else if (field=="clue") out=EV(r.clue>=0);
		else if (field=="status") out=EV(r.status());
		else if (field=="draft") out=EV(r.draft);
		else if (field.size()==2 && field[0]=='k' && field[1]>='A' && field[1]<='Z')
			out=EV(r.feedback[field[1]-'A']);
		else if (field.size()==3 && field[1]>='0' && field[1]<'0'+tries && field[2]>='0' && field[2]<'0'+length) {
			int row=field[1]-'0', col=field[2]-'0';
			if (field[0]=='m') out=EV(r.marks[row][col]);
			else if (field[0]=='c') {
				const auto& letters=row==r.used ? r.draft : r.words[row];
				out=EV(col<(int)letters.size() ? letters.substr(col,1) : "");
			} else return false;
		} else return false;
		return true;
	}
};
}
