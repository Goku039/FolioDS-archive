// Called only by the explicit DS scan action. No libretro probe, cover
// downloads, gamelist rewrites or writes beside a game on either card.
static bool writeScanFile(const std::string& path, const std::string& bytes)
{
	std::string tmp = path + ".part";
	FILE* fp = fopen(tmp.c_str(), "wb");
	if (!fp) return false;
	bool ok = fwrite(bytes.data(), 1, bytes.size(), fp) == bytes.size()
		&& !fflush(fp) && !fsync(fileno(fp));
	if (fclose(fp) || !ok || rename(tmp.c_str(), path.c_str())) { unlink(tmp.c_str()); return false; }
	return true;
}

// Compiled into banana-scrape so the device never needs a metadata download.
static const char* launchBoxFront(const std::string& id)
{
	struct Front { char code[5], file[44]; };
	static constexpr Front fronts[] = {
#include "folio_fronts.inc"
	};
	auto it = std::lower_bound(std::begin(fronts), std::end(fronts), id,
		[](const Front& f, const std::string& k) { return f.code < k; });
	return it != std::end(fronts) && it->code == id ? it->file : nullptr;
}

// Keep the cache PNG-only for existing launchers. Convert JPEG fronts once.
static bool cardPng(std::string& body, bool allowJpeg = false)
{
	int w, h, components;
	auto bytes = reinterpret_cast<const unsigned char*>(body.data());
	bool jpeg = allowJpeg && body.size() >= 4 && bytes[0] == 0xff && bytes[1] == 0xd8
		&& bytes[body.size()-2] == 0xff && bytes[body.size()-1] == 0xd9;
	if (body.size() < 32 || body.size() > 4*1024*1024 || (!jpeg && (memcmp(bytes, "\211PNG\r\n\032\n", 8)
			|| memcmp(bytes + body.size() - 8, "IEND\256\102\140\202", 8)))
		|| !stbi_info_from_memory(bytes, body.size(), &w, &h, &components)
		|| w < 120 || h < 120 || w > 2048 || h > 2048 || w*100 < h*82 || w*100 > h*103) return false;
	auto pixels = stbi_load_from_memory(bytes, body.size(), &w, &h, &components, 4);
	if (!pixels) return false;
	bool ok = true;
	if (jpeg)
	{
		body.clear();
		ok = stbi_write_png_to_func([](void* out, void* data, int n) {
			static_cast<std::string*>(out)->append(static_cast<const char*>(data), n);
		}, &body, w, h, 4, pixels, w*4) && !body.empty() && body.size() <= 4*1024*1024;
	}
	stbi_image_free(pixels);
	return ok;
}

static std::string cardRegion(char suffix)
{
	switch (suffix)
	{
		case 'E': case 'O': return "US";
		case 'J': return "JA";
		case 'P': case 'X': case 'Y': return "EN";
		case 'D': return "DE";
		case 'F': return "FR";
		case 'I': return "IT";
		case 'S': return "ES";
		case 'K': return "KO";
		case 'U': return "AU";
		case 'H': return "NL";
		case 'C': return "ZH";
		default: return {};
	}
}

// The scanner can wait in the background without keeping the handheld
// awake. Never remove another job's sleep inhibitor.
static void scrapeAwake(bool active)
{
	const std::string path = RUN + "/awake.pid";
	int owner = 0;
	std::ifstream(path) >> owner;
	if (active) {
		if (owner > 0 && owner != getpid() && kill(owner, 0) == 0) return;
		std::ofstream(path) << getpid() << "\n";
	} else if (owner == getpid()) unlink(path.c_str());
}

using CardClock = std::chrono::steady_clock;
struct CardSource
{
	std::string name, base, cooldown, problem;
	int errors = 0, limits = 0;
	bool interrupted = false;
	CardClock::time_point next{}, resume{};

	CardSource(std::string label, std::string url) :
		name(label), base(url), cooldown(RUN + "/cards-" + label + ".until")
	{
		// /run is cleared on reboot. Reopening Settings or requesting a
		// single game must not bypass a cooldown received by a bulk scan.
		int64_t until = 0;
		if (std::ifstream(cooldown) >> until && until > 0 && until <= INT64_MAX / 1000000) {
			auto deadline = CardClock::time_point(std::chrono::milliseconds(until));
			if (deadline > CardClock::now()) {
				resume = deadline;
				problem = name + " rate limited";
			}
		}
	}

	bool limited() const { return resume != CardClock::time_point{}; }
	bool paused() const { return limited() || errors >= 3; }
	bool canRetry() const {
		return limited() && limits <= 2 && resume <= CardClock::now() + std::chrono::minutes(15);
	}

	std::string fetch(const std::string& path, bool allowJpeg = false)
	{
		using namespace std::chrono;
		interrupted = false;
		if (paused()) return {};
		std::this_thread::sleep_until(next);
		next = CardClock::now() + milliseconds(600);
		long code = 0;
		int failure = 0;
		int64_t after = 0;
		auto body = request(base + "/" + path, {}, nullptr, &code, true, &failure, &after);
		problem.clear();
		if (code == 429) {
			++limits;
			if (after <= 0) after = limits == 1 ? 60 : 120;
			// Limit untrusted duration arithmetic. Very long delays pause
			// this scan and are remembered until their deadline or reboot.
			resume = CardClock::now() + seconds(std::min<int64_t>(after, INT32_MAX));
			writeScanFile(cooldown, std::to_string(ceil<milliseconds>(resume.time_since_epoch()).count()));
			problem = name + " rate limited";
			return {};
		}
		interrupted = !code || code == 502 || code == 504;
		if (code == 403) errors = 3;
		else if (!code || code >= 500) ++errors;
		else errors = 0;
		if (code == 200 && cardPng(body, allowJpeg)) return body;
		if (code == 403) problem = name + " denied access (403)";
		else if (!code) {
			if (failure == 28) problem = name + " timed out";
			else if (failure == 6) problem = name + " DNS lookup failed";
			else if (failure == 60) problem = name + " certificate error";
			else if (failure == 23) problem = name + " image too large";
			else problem = name + " connection failed";
		} else if (code == 200) problem = name + " invalid image";
		else if (code != 404) problem = name + " HTTP " + std::to_string(code);
		return {};
	}
};

static int scrapeCards(const std::string& conf, const std::vector<std::string>& roots, const std::string& only)
{
	using namespace banana::scans;
	Index cache(DATA);
	mkdir((DATA + "/cache").c_str(), 0755);
	if (mkdir(cache.dir.c_str(), 0755) && errno != EEXIST) { status("error card cache"); return 1; }
	struct Entry { std::string file, rel; };
	std::vector<Entry> games;
	for (auto& sys : systems(conf))
	{
		if (sys.id != "nds" || sys.folder.empty()) continue;
		for (size_t i = 0; i < roots.size(); i++)
		{
			if (i && sys.folder[0] == '/') continue;
			std::string dir = sys.folder[0] == '/' ? sys.folder : roots[i] + "/" + sys.folder;
			std::vector<std::string> files;
			listRoms(dir, "", sys.exts, files, 0);
			for (const auto& file : files) {
				std::string rel=(i ? "@sd2/" : "") + file;
				if (only.empty() || only=="nds/"+rel) games.push_back({dir + "/" + file, rel});
			}
		}
	}
	CardSource tdb{"GameTDB", envOr("BANANA_SCRAPE_GAMETDB", "https://art.gametdb.com/ds/cart")};
	CardSource lb{"LaunchBox", envOr("BANANA_SCRAPE_LAUNCHBOX_CARDS", "https://images.launchbox-app.com")};
	std::map<std::string, std::vector<std::string>> keys;
	std::vector<std::string> ids;
	struct Task { std::string id; bool primary, backup; std::string problem; bool stalled; };
	std::vector<Task> missing;
	size_t found = 0;
	bool incomplete = false;
	auto save = [&]() {
		std::string out;
		for (const auto& pair : cache.codes) out += pair.second + "\t" + pair.first + "\n";
		return writeScanFile(cache.dir + "index.tsv", out);
	};
	// Rebuild the work list from the current cards. A saved front may be
	// shared by multiple games or recovered after an interrupted index write.
	status("running 0 0 DS cards|Checking");
	for (const auto& game : games)
	{
		auto k = key(game.file, game.rel);
		uint8_t header[512];
		if (k.empty() || !banana::nds::romHeader(game.file, header)) continue;
		std::string id((const char*)header + 12, 4);
		if (!valid(id) || id == "####" || id == "AAAA" || id == "PASS" || cardRegion(id[3]).empty()) continue;
		auto& group = keys[id];
		if (group.empty()) ids.push_back(id);
		group.push_back(k);
	}
	auto record = [&](const std::string& id) {
		for (const auto& k : keys.at(id)) cache.codes[k] = id;
		found += keys.at(id).size();
	};
	for (const auto& id : ids)
	{
		std::string file = cache.dir + id + ".png";
		struct stat st{};
		if (!stat(file.c_str(), &st) && S_ISREG(st.st_mode) && st.st_size > 0 && st.st_size <= 4*1024*1024)
		{
			std::ifstream in(file, std::ios::binary);
			std::string body((std::istreambuf_iterator<char>(in)), {});
			if (cardPng(body)) { record(id); continue; }
		}
		missing.push_back({id, true, launchBoxFront(id) != nullptr, {}, false});
	}
	// Publish verified matches before waiting on Wi-Fi. Only missing or
	// corrupt fronts enter the network queue, even on an explicit retry.
	if (found && !missing.empty() && !save()) { status("error card cache"); return 1; }
	size_t checked = found, downloaded = 0;
	std::string reason;
	while (!missing.empty())
	{
		std::vector<Task> deferred;
		CardSource* first = nullptr;
		for (const auto& task : missing)
		{
			const auto& id = task.id;
			const auto progress = "running " + std::to_string(checked) + " " + std::to_string(games.size()) + " DS cards|";
			const auto path = cardRegion(id[3]) + "/" + id + ".png";
			const char* alt = launchBoxFront(id);
			std::string body;
			if (task.primary && !tdb.paused()) {
				status(progress + "GameTDB");
				body = tdb.fetch(path);
			}
			if (body.empty() && task.backup && !lb.paused()) {
				status(progress + (task.primary && !tdb.problem.empty() ?
					tdb.problem + ". Trying LaunchBox." : "LaunchBox"));
				body = lb.fetch(alt, true);
			}
			auto reconnect = [&](CardSource& source, const std::string& url, bool jpeg) {
				if (!body.empty() || !source.interrupted || source.paused()) return;
				status(progress + source.problem + ". Trying again.");
				std::this_thread::sleep_for(std::chrono::seconds(1));
				body = source.fetch(url, jpeg);
			};
			if (task.primary) reconnect(tdb, path, false);
			if (task.backup) reconnect(lb, alt, true);
			if (body.empty())
			{
				// Only the sources that didn't finish this ID get another
				// chance. Never repeat 404s, refusals or successful matches.
				auto defer = [&](CardSource& source) {
					if (!source.canRetry()) return false;
					if (!first || source.resume < first->resume) first = &source;
					return true;
				};
				Task pending = task;
				auto update = [&](CardSource& source, bool& eligible) {
					if (!eligible || defer(source)) return;
					eligible = false;
					if (source.problem.empty()) return;
					bool stalled = source.paused() || source.interrupted;
					if (pending.problem.empty() || stalled) pending.problem = source.problem;
					pending.stalled |= stalled;
				};
				update(lb, pending.backup);
				update(tdb, pending.primary);
				if (pending.primary || pending.backup) {
					deferred.push_back(std::move(pending));
					continue;
				}
				if (reason.empty() || pending.stalled) reason = pending.problem;
				incomplete |= pending.stalled;
				checked += keys.at(id).size();
				continue;
			}
			if (!writeScanFile(cache.dir + id + ".png", body)) { status("error card cache"); return 1; }
			record(id);
			checked += keys.at(id).size();
			if ((++downloaded <= 2 || downloaded % 32 == 0) && !save()) { status("error card cache"); return 1; }
		}
		if (!first) break;
		if (!save()) { status("error card cache"); return 1; }
		scrapeAwake(false);
		for (;;) {
			using namespace std::chrono;
			auto left = ceil<seconds>(first->resume - CardClock::now()).count();
			if (left <= 0) break;
			status("running " + std::to_string(checked) + " " + std::to_string(games.size()) +
				" DS cards|" + first->problem + ". Retry in " + std::to_string(left) + "s.");
			std::this_thread::sleep_until(std::min(first->resume, CardClock::now() + seconds(left > 60 ? 10 : 1)));
		}
		scrapeAwake(true);
		for (CardSource* source : {&tdb, &lb})
			if (source->canRetry() && source->resume <= CardClock::now()) source->resume = {};
		missing.swap(deferred);
	}
	if (!save()) { status("error card cache"); return 1; }
	std::string detail = reason.empty() ? "" : "|" + reason + (incomplete ? ". Try later." : ".");
	if (incomplete && !found) { status("error DS cards paused" + detail); return 1; }
	status("done " + std::to_string(found) + " " + std::to_string(games.size()) +
		(incomplete ? " cards paused" : " cards") + detail);
	return 0;
}
