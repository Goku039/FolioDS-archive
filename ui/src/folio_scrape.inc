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

// Back off independently. A provider that refuses requests is left alone
// for the rest of this job, including when the other one has no match.
struct CardSource
{
	std::string base;
	int errors = 0;
	bool interrupted = false;
	std::chrono::steady_clock::time_point next{};
	bool paused() const { return errors >= 3; }

	std::string fetch(const std::string& path, bool allowJpeg = false)
	{
		interrupted = false;
		if (paused()) return {};
		std::this_thread::sleep_until(next);
		next = std::chrono::steady_clock::now() + std::chrono::milliseconds(600);
		long code = 0;
		auto body = request(base + "/" + path, {}, nullptr, &code, true);
		interrupted = !code || code == 502 || code == 504;
		if (code == 429 || code == 403) errors = 3;
		else if (!code || code >= 500) ++errors;
		else errors = 0;
		if (code != 200 || !cardPng(body, allowJpeg)) return {};
		return body;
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
	CardSource tdb{envOr("BANANA_SCRAPE_GAMETDB", "https://art.gametdb.com/ds/cart")};
	CardSource lb{envOr("BANANA_SCRAPE_LAUNCHBOX_CARDS", "https://images.launchbox-app.com")};
	std::map<std::string, std::vector<std::string>> keys;
	std::vector<std::string> ids, missing;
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
		missing.push_back(id);
	}
	// Publish verified matches before waiting on Wi-Fi. Only missing or
	// corrupt fronts enter the network queue, even on an explicit retry.
	if (found && !missing.empty() && !save()) { status("error card cache"); return 1; }
	size_t checked = found, downloaded = 0;
	for (const auto& id : missing)
	{
		const auto progress = "running " + std::to_string(checked) + " " + std::to_string(games.size()) + " DS cards|";
		const auto path = cardRegion(id[3]) + "/" + id + ".png";
		const char* alt = launchBoxFront(id);
		if (!tdb.paused()) status(progress + "GameTDB");
		auto body = tdb.fetch(path);
		if (body.empty() && alt && !lb.paused())
		{
			status(progress + "LaunchBox");
			body = lb.fetch(alt, true);
		}
		// A dropped connection can recover. Retry that provider only once
		// after trying the alternative. Never retry refusal or rate limits.
		auto retry = [&](CardSource& source, const std::string& url, bool jpeg) {
			if (!body.empty() || !source.interrupted || source.paused()) return;
			status(progress + "Reconnecting");
			std::this_thread::sleep_for(std::chrono::seconds(1));
			body = source.fetch(url, jpeg);
		};
		retry(tdb, path, false);
		if (alt) retry(lb, alt, true);
		if (body.empty())
		{
			if (tdb.paused() || tdb.interrupted || (alt && (lb.paused() || lb.interrupted))) incomplete = true;
			else checked += keys.at(id).size();
			continue;
		}
		if (!writeScanFile(cache.dir + id + ".png", body)) { status("error card cache"); return 1; }
		record(id);
		checked += keys.at(id).size();
		// Checkpoint early matches immediately, then batch large libraries.
		if (++downloaded <= 2 || downloaded % 32 == 0)
		{
			if (!save()) { status("error card cache"); return 1; }
		}
	}
	if (!save()) { status("error card cache"); return 1; }
	if (incomplete && !found) { status("error DS cards paused"); return 1; }
	status("done " + std::to_string(found) + " " + std::to_string(games.size()) + (incomplete ? " cards paused" : " cards"));
	return 0;
}
