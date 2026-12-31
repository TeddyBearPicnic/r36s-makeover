#include "guis/GuiR36Page.h"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <thread>

#include "AudioManager.h"
#include "FileData.h"
#include "Log.h"
#include "Settings.h"
#include "VolumeControl.h"
#include "SystemData.h"
#include "ThemeData.h"
#include "Window.h"
#include "utils/FileSystemUtil.h"
#include "utils/StringUtil.h"
#include "views/ViewController.h"

#define PX(v) ((v) * Renderer::getScreenHeight() / 480.0f)

static std::vector<std::string> splitBar(const std::string& s, char sep)
{
	std::vector<std::string> out; std::string cur;
	for (char c : s) { if (c == sep) { out.push_back(cur); cur.clear(); } else cur += c; }
	out.push_back(cur);
	return out;
}

static bool inGrid(const std::string& t) { return t == "TILE" || t == "DUEL" || t == "PIC"; }
static float gridH(const std::string& t) { return t == "TILE" ? PX(92) : t == "PIC" ? PX(150) : PX(214); }

static std::string shq(const std::string& s)
{
	std::string o = "'";
	for (char c : s) { if (c == '\'') o += "'\\''"; else o += c; }
	return o + "'";
}

// one line of text whose box is exactly one line high (the default box is 1.5 lines, which sits too low)
static TextCache* line(const std::shared_ptr<Font>& font, const std::string& s, unsigned int color)
{
	return font->buildTextCache(s, Vector2f(0, 0), color, 0.0f, ALIGN_LEFT, 1.0f);
}

// ---------------------------------------------------------------- colours
unsigned int GuiR36Page::mix(unsigned int a, unsigned int b, float t)
{
	unsigned int r = 0;
	for (int sh = 24; sh >= 8; sh -= 8)
	{
		float ca = (a >> sh) & 0xFF, cb = (b >> sh) & 0xFF;
		r |= ((unsigned int)(ca + (cb - ca) * t + 0.5f) & 0xFF) << sh;
	}
	return r | 0xFF;
}

unsigned int GuiR36Page::alpha(unsigned int c, float a)
{
	return (c & 0xFFFFFF00) | (unsigned int)(255 * a);
}

unsigned int GuiR36Page::named(const std::string& n, unsigned int dflt)
{
	if (n == "red") return 0xF0596BFF;
	if (n == "orange") return 0xF28B3CFF;
	if (n == "yellow") return 0xE3AE1EFF;
	if (n == "green") return 0x35B56AFF;
	if (n == "teal") return 0x22AEB4FF;
	if (n == "blue") return 0x3F8CF5FF;
	if (n == "indigo") return 0x6A6CF0FF;
	if (n == "purple") return 0xA25DE6FF;
	if (n == "pink") return 0xE8589EFF;
	if (n == "gray") return 0x7A8496FF;
	return dflt;
}

// ---------------------------------------------------------------- opening
std::string GuiR36Page::enginePath(const std::string& nearScript)
{
	std::vector<std::string> dirs;
	if (!nearScript.empty())
	{
		std::string d = Utils::FileSystem::getParent(nearScript);
		dirs.push_back(d + "/.r36s");
		dirs.push_back(Utils::FileSystem::getParent(d) + "/.r36s");
	}
	const char* e = getenv("R36S_PAGES");
	if (e) dirs.push_back(e);
	dirs.push_back("/roms/tools/.r36s");
	dirs.push_back("/roms2/tools/.r36s");
	for (auto& d : dirs)
		if (Utils::FileSystem::exists(d + "/pages.py"))
			return d + "/pages.py";
	return "";
}

// shortcuts in Ports just start the real tool of the same name in tools/<group>/
static std::string toolPath(const std::string& engine, const std::string& script)
{
	const std::string tools = Utils::FileSystem::getParent(Utils::FileSystem::getParent(engine)), name = Utils::FileSystem::getFileName(script);
	for (auto d : { "", "/Looks and Modes", "/Play and Stats", "/Saves and Health" })
		if (Utils::FileSystem::exists(tools + d + "/" + name)) return tools + d + "/" + name;
	return script;
}

bool GuiR36Page::openTool(Window* window, const std::string& script)
{
	if (Utils::String::toLower(Utils::FileSystem::getExtension(script)) != ".sh")
		return false;
	std::string engine = enginePath(script);
	if (engine.empty())
		return false;
	// which of our tools open as a page: "File name.sh|page"
	std::ifstream f(Utils::FileSystem::getParent(engine) + "/pages.map");
	const std::string name = Utils::FileSystem::getFileName(script) + "|";
	std::string line, page;
	while (std::getline(f, line))
		if (line.compare(0, name.size(), name) == 0) { page = Utils::String::trim(line.substr(name.size())); break; }
	if (page.empty())
		return false;
	std::string args = page == "auto" ? "tool " + shq(toolPath(engine, script)) : page == "ask" ? "ask " + shq(toolPath(engine, script)) : page;
	window->pushGui(new GuiR36Page(window, engine, args));
	return true;
}

bool GuiR36Page::openPage(Window* window, const std::string& args)
{
	std::string engine = enginePath();
	if (engine.empty())
		return false;
	window->pushGui(new GuiR36Page(window, engine, args));
	return true;
}

GuiR36Page::GuiR36Page(Window* window, const std::string& engine, const std::string& args)
	: GuiComponent(window), mEngine(engine), mPatch(window), mPatchS(window), mPatchM(window)
{
	setSize((float)Renderer::getScreenWidth(), (float)Renderer::getScreenHeight());

	auto theme = ThemeData::getMenuTheme();
	const std::string body = theme->Text.font->getPath();
	const std::string head = theme->Title.font->getPath();
	const float s = Renderer::getScreenHeight() / 480.0f;
	mFTitle = Font::get((int)(34 * s), head);
	mFBig = Font::get((int)(46 * s), head);
	mFHead = Font::get((int)(13 * s), body);
	mFBody = Font::get((int)(17 * s), body);
	mFSub = Font::get((int)(13 * s), body);
	mFMini = Font::get((int)(11.5f * s), body);

	mBg = theme->Background.color | 0xFF;
	float lum = (0.3f * ((mBg >> 24) & 0xFF) + 0.59f * ((mBg >> 16) & 0xFF) + 0.11f * ((mBg >> 8) & 0xFF)) / 255.0f;
	mDark = lum < 0.5f;
	mAccent = theme->Text.selectorColor | 0xFF;
	mText = mDark ? mix(theme->Text.color, 0xFFFFFFFF, 0.55f) : mix(theme->Text.color, 0x000000FF, 0.35f);
	mDim = mix(mBg, mText, 0.62f);
	mCard = mix(mBg, mDark ? 0xFFFFFFFF : 0x000000FF, mDark ? 0.075f : 0.055f);
	mHeadCol = mix(mAccent, mText, mDark ? 0.30f : 0.25f);

	mPatch.setImagePath(":/r36s/round16.png"); mPatch.setCornerSize(16, 16);
	mPatchS.setImagePath(":/r36s/round5.png"); mPatchS.setCornerSize(5, 5);
	mPatchM.setImagePath(":/r36s/round8.png"); mPatchM.setCornerSize(8, 8);

	run(args, false);
}

GuiR36Page::~GuiR36Page()
{
	if (mPreviewed && Settings::getInstance()->getBool("audio.bgmusic"))
		AudioManager::getInstance()->playRandomMusic(false);
}

// ---------------------------------------------------------------- running the page script (in the background)
void GuiR36Page::run(const std::string& args, bool push)
{
	if (mJob) return;
	if (push) mHistory.push_back({ mArgs, mSel, mScrollTo, mHold ? mLastOut : std::string() });
	mJobKeep = !push && args.compare(0, 4, "KEEP") == 0;
	std::string a = mJobKeep ? args.substr(4) : args;
	if (!mJobKeep) mArgs = a;
	mWait = 0;
	auto job = std::make_shared<Job>();
	mJob = job;
	std::string cmd = "R36S_PAGE=1 python3 " + shq(mEngine) + " " + a + " 2>/tmp/r36s-page-err.txt";
	std::thread([job, cmd] {
		std::string out;
		FILE* p = popen(cmd.c_str(), "r");
		if (p)
		{
			char buf[4096]; size_t n;
			while ((n = fread(buf, 1, sizeof(buf), p)) > 0) out.append(buf, n);
			pclose(p);
		}
		std::unique_lock<std::mutex> l(job->lock);
		job->out = out; job->done = true;
	}).detach();
}

void GuiR36Page::parse(const std::string& out)
{
	int keepSel = mJobKeep ? mSel : mKeepSel;
	float keepScroll = mScrollTo;
	bool keep = mJobKeep || mKeepSel >= 0;
	std::string launch;
	mLastOut = out; mHold = false;
	const bool restored = mRestoring; mRestoring = false;
	std::vector<Item> items;
	std::string title, sub, badge, runScript, runNext; bool closing = false;

	for (auto& raw : splitBar(out, '\n'))
	{
		std::string line = raw;
		if (!line.empty() && line.back() == '\r') line.pop_back();
		if (line.empty()) continue;
		auto f = splitBar(line, '|');
		const std::string t = f[0];
		f.erase(f.begin());
		auto g = [&f](size_t i) { return i < f.size() ? f[i] : std::string(); };
		if (restored && (t == "TOAST" || t == "SET" || t == "MUSIC")) continue;
		if (t == "HOLD") mHold = true;
		else if (t == "TITLE") title = g(0);
		else if (t == "SUB") sub = g(0);
		else if (t == "BADGE") badge = g(0);
		else if (t == "TOAST") mToasts.push_back(g(0));
		else if (t == "LAUNCH") launch = g(0);
		else if (t == "RUN") { if (!restored) { runScript = g(0); runNext = g(1); } }     // play something, then show the next page
		else if (t == "CLOSE") closing = true;
		else if (t == "SET")          // a menu setting, changed right away
		{
			if (g(0) == "bool") Settings::getInstance()->setBool(g(1), g(2) == "true");
			else Settings::getInstance()->setString(g(1), g(2));
			Settings::getInstance()->saveFile();
		}
		else if (t == "MUSIC") { mPreviewed = false; if (Settings::getInstance()->getBool("audio.bgmusic")) AudioManager::getInstance()->playRandomMusic(false); }
		else
		{
			Item it; it.type = t; it.f = f; it.f.resize(8);
			if (t == "CARD") { it.action = g(5); it.alt = g(6); }       // icon|title|sub|value|progress|action|alt|color
			else if (t == "SWITCH") it.action = g(4);                    // icon|title|sub|0/1|action|color
			else if (t == "TILE") { it.action = g(4); }                  // icon|color|label|description|action
			else if (t == "PIC") { it.action = g(3); }                    // image|label|description|action|1 = chosen
			else if (t == "DUEL") { it.action = g(2); }                  // image|name|action
			it.selectable = !it.action.empty();
			items.push_back(it);
		}
	}
	if (closing || !launch.empty())
	{
		if (!launch.empty()) { launchPath(launch); return; }
		delete this; return;
	}
	if (!runScript.empty())
	{
		runClassic(runScript);
		mJobKeep = false;
		run(runNext, false);
		return;
	}
	if (title.empty() && items.empty())
	{
		title = "Something went wrong";
		Item it; it.type = "TEXT"; it.f = { "This page couldn't be opened. Press B to go back." }; it.f.resize(8);
		items.push_back(it);
		LOG(LogError) << "R36S page: no output for " << mArgs;
	}
	mTitle = title; mSub = sub; mBadge = badge; mItems = items;
	mSel = -1;
	layout();
	std::vector<int> sels;
	for (int i = 0; i < (int)mItems.size(); i++) if (mItems[i].selectable) sels.push_back(i);
	if (!sels.empty()) mSel = sels[0];
	if (keep && keepSel >= 0 && keepSel < (int)mItems.size() && !sels.empty())
	{
		mSel = sels.back();                         // the list may have grown or shrunk: the nearest item from there on
		for (int i : sels) if (i >= keepSel) { mSel = i; break; }
	}
	mScrollTo = mScroll = 0;
	if (keep) { mScrollTo = mScroll = Math::max(0.0f, Math::min(keepScroll, mContentH - (mSize.y() - PX(112)))); }
	mKeepSel = -1;
	mSelSnap = true;
	if (!mJobKeep) mIntro = 0;
	scrollToSelected();
	mScroll = mScrollTo;
	mHints = false;
	updateHelpPrompts();
}

void GuiR36Page::launchPath(const std::string& path)
{
	FileData* found = nullptr;
	for (auto sys : SystemData::sSystemVector)
	{
		if (sys->isCollection()) continue;
		for (auto file : sys->getRootFolder()->getFilesRecursive(GAME))
			if (file->getPath() == path) { found = file; break; }
		if (found) break;
	}
	Window* window = mWindow;
	if (!found)
	{
		window->displayNotificationMessage("Couldn't find that in the menu", 3500);
		if (mItems.empty()) { delete this; }
		return;
	}
	mPreviewed = false;
	while (window->peekGui() && window->peekGui() != ViewController::get())
	{
		GuiComponent* top = window->peekGui();
		if (top == this) break;
		window->removeGui(top); delete top;
	}
	window->removeGui(this);
	delete this;
	// close whatever menu opened us, so the game starts from the normal screen
	while (window->peekGui() && window->peekGui() != ViewController::get()) delete window->peekGui();
	ViewController::get()->launch(found);
}

// ---------------------------------------------------------------- layout
std::string GuiR36Page::fit(const std::shared_ptr<Font>& font, const std::string& s, float maxW)
{
	if (maxW <= 0 || font->sizeText(s).x() <= maxW) return s;
	std::string r = s;
	while (!r.empty())
	{
		do { char c = r.back(); r.pop_back(); if ((c & 0xC0) != 0x80) break; } while (!r.empty());
		while (!r.empty() && r.back() == ' ') r.pop_back();
		if (font->sizeText(r + "...").x() <= maxW) break;
	}
	return r + "...";
}

void GuiR36Page::addText(Item& it, const std::shared_ptr<Font>& font, const std::string& s, float x, float y, unsigned int color, float maxW, int align)
{
	if (s.empty()) return;
	std::string t = fit(font, s, maxW);
	float w = font->sizeText(t).x();
	if (align == 1) x -= w / 2; else if (align == 2) x -= w;
	it.txt.push_back(std::shared_ptr<TextCache>(line(font, t, color)));
	it.txtFont.push_back(font);
	it.txtPos.push_back(Vector2f(std::floor(x), std::floor(y)));
}

void GuiR36Page::layout()
{
	const float M = PX(24), W = mSize.x() - 2 * M;
	const float hTitle = mFTitle->getHeight(1.0f);
	mTitleTc.reset(line(mFTitle, fit(mFTitle, mTitle, W * (mBadge.empty() ? 1.0f : 0.72f)), mText));
	mSubTc.reset(mSub.empty() ? nullptr : line(mFSub, fit(mFSub, mSub, W), mDim));
	mBadgeTc.reset(mBadge.empty() ? nullptr : line(mFBody, mBadge, 0xFFFFFFFF));
	(void)hTitle;

	auto icon = [this](const std::string& name, float size) {
		auto im = std::make_shared<ImageComponent>(mWindow, true);
		std::string p = name.find('/') != std::string::npos ? name : ":/r36s/" + name + ".svg";
		if (!ResourceManager::getInstance()->fileExists(p)) p = ":/r36s/sparkles.svg";
		im->setMaxSize(size, size);
		im->setImage(p);
		im->setOrigin(0.5f, 0.5f);
		return im;
	};

	float y = PX(4); int col = 0, row = 0; const float gap = PX(8);
	mHasTiles = false;
	const float LH = mFSub->getHeight(1.15f);
	std::string prev;
	for (size_t i = 0; i < mItems.size(); i++)
	{
		Item& it = mItems[i];
		it.txt.clear(); it.txtFont.clear(); it.txtPos.clear(); it.img.clear();
		it.x = M; it.w = W;
		if (it.type != prev && inGrid(prev) && col > 0)
		{
			y += gridH(prev) + gap; col = 0; row++;
		}
		if (it.type == "TILE")
		{
			mHasTiles = true;
			const int N = 5; const float tw = W / N;
			it.x = M + col * tw; it.w = tw; it.y = y; it.h = PX(92); it.col = col; it.row = row;
			it.img.push_back(icon(it.f[0], PX(28)));
			it.img[0]->setPosition(it.w / 2, PX(33));
			// labels: up to two short lines
			std::string l1 = it.f[2], l2;
			if (mFMini->sizeText(l1).x() > tw - PX(8))
			{
				size_t best = std::string::npos;
				for (size_t k = 0; k < l1.size(); k++)
					if (l1[k] == ' ' && mFMini->sizeText(l1.substr(0, k)).x() <= tw - PX(6)) best = k;
				if (best != std::string::npos) { l2 = l1.substr(best + 1); l1 = l1.substr(0, best); }
			}
			addText(it, mFMini, l1, it.w / 2, PX(61), mText, tw - PX(4), 1);
			addText(it, mFMini, l2, it.w / 2, PX(61) + mFMini->getHeight(1.0f), mText, tw - PX(4), 1);
			if (++col == N) { col = 0; row++; y += PX(92) + gap; }
			prev = it.type; continue;
		}
		if (it.type == "PIC")
		{
			mHasTiles = true;
			const int N = 3; const float tw = (W - gap * (N - 1)) / N;
			it.x = M + col * (tw + gap); it.w = tw; it.y = y; it.h = PX(150); it.col = col; it.row = row;
			auto im = std::make_shared<ImageComponent>(mWindow, true);
			if (!it.f[0].empty() && Utils::FileSystem::exists(it.f[0])) { im->setMaxSize(tw - PX(14), PX(112)); im->setImage(it.f[0]); im->setOrigin(0.5f, 0.5f); }
			else im = icon("image", PX(44));
			im->setPosition(tw / 2, PX(63));
			it.img.push_back(im);
			if (it.f[4] == "1") { auto ok = icon("check", PX(14)); ok->setPosition(tw - PX(19), PX(19)); it.img.push_back(ok); }
			addText(it, mFSub, it.f[1], tw / 2, PX(124), mText, tw - PX(14), 1);
			if (++col == N) { col = 0; row++; y += PX(150) + gap; }
			prev = it.type; continue;
		}
		if (it.type == "DUEL")
		{
			const float dw = (W - gap * 2) / 2;
			it.x = M + col * (dw + gap * 2); it.w = dw; it.y = y; it.h = PX(214); it.col = col; it.row = row;
			auto im = std::make_shared<ImageComponent>(mWindow, true);
			if (!it.f[0].empty() && Utils::FileSystem::exists(it.f[0])) { im->setMaxSize(dw - PX(20), PX(146)); im->setImage(it.f[0]); im->setOrigin(0.5f, 0.5f); }
			else im = icon("gamepad-2", PX(60));
			im->setPosition(dw / 2, PX(84));
			it.img.push_back(im);
			addText(it, mFBody, it.f[1], dw / 2, PX(160), mText, dw - PX(20), 1);
			addText(it, mFSub, it.f[3], dw / 2, PX(160) + mFBody->getHeight(1.05f), mDim, dw - PX(20), 1);
			if (++col == 2) { col = 0; row++; y += PX(214) + gap; }
			prev = it.type; continue;
		}
		it.y = y; it.row = row; it.col = 0;
		if (it.type == "HEAD")
		{
			it.h = PX(26); addText(it, mFHead, Utils::String::toUpper(it.f[0]), PX(2), PX(8), mHeadCol, W);
			y += it.h + PX(6);
		}
		else if (it.type == "CARD" || it.type == "SWITCH")
		{
			const bool prog = it.type == "CARD" && !it.f[4].empty();
			const bool two = !it.f[2].empty() || prog;
			it.h = two ? PX(58) : PX(46);
			float tx = PX(14);
			if (!it.f[0].empty())
			{
				it.img.push_back(icon(it.f[0], PX(20)));
				it.img[0]->setPosition(PX(30), it.h / 2);
				tx = PX(60);
			}
			float vw = 0;
			if (it.type == "CARD" && !it.f[3].empty())
			{
				vw = Math::min(mFBody->sizeText(it.f[3]).x(), W * 0.4f) + PX(14);
				addText(it, mFBody, it.f[3], W - PX(14), (it.h - mFBody->getHeight(1.0f)) / 2, mDim, W * 0.4f, 2);
			}
			if (it.type == "SWITCH") vw = PX(66);
			const float bh = mFBody->getHeight(1.0f), sh = mFSub->getHeight(1.0f);
			if (two)
			{
				float ty = (it.h - bh - (prog && it.f[2].empty() ? PX(10) : sh)) / 2 - (prog && !it.f[2].empty() ? PX(3) : 0);
				addText(it, mFBody, it.f[1], tx, ty, mText, W - tx - vw - PX(8));
				addText(it, mFSub, it.f[2], tx, ty + bh, mDim, W - tx - vw - PX(8));
			}
			else addText(it, mFBody, it.f[1], tx, (it.h - bh) / 2, mText, W - tx - vw - PX(8));
			y += it.h + PX(6);
		}
		else if (it.type == "ROW")                                        // key|value
		{
			it.h = PX(27);
			float vw = Math::min(mFSub->sizeText(it.f[1]).x(), W * 0.6f);
			addText(it, mFSub, it.f[0], PX(8), (it.h - mFSub->getHeight(1.0f)) / 2, mDim, W - vw - PX(28));
			addText(it, mFSub, it.f[1], W - PX(8), (it.h - mFSub->getHeight(1.0f)) / 2, mText, W * 0.6f, 2);
			y += it.h;
		}
		else if (it.type == "TEXT" || it.type == "BANNER")                // text   |  good/bad/info|text
		{
			const bool ban = it.type == "BANNER";
			const std::string s = ban ? it.f[1] : it.f[0];
			const float pad = ban ? PX(14) : PX(2);
			std::string wrapped = mFBody->getSize() ? mFSub->wrapText(s, W - 2 * pad) : s;
			float ty = ban ? PX(11) : PX(2);
			for (auto& ln : splitBar(wrapped, '\n')) { addText(it, mFSub, ln, pad, ty, ban ? 0xFFFFFFFF : mText, W - 2 * pad + PX(4)); ty += LH; }
			it.h = ty + (ban ? PX(10) : PX(4));
			y += it.h + PX(4);
		}
		else if (it.type == "STATS")                                      // big1|label1|big2|label2|big3|label3
		{
			it.h = PX(74);
			int n = 0; while (n < 3 && !it.f[n * 2].empty()) n++;
			float cw = (W - gap * (n - 1)) / Math::max(1, n);
			for (int k = 0; k < n; k++)
			{
				float cx = k * (cw + gap) + cw / 2;
				addText(it, mFTitle, it.f[k * 2], cx, PX(7), mText, cw - PX(10), 1);
				addText(it, mFMini, it.f[k * 2 + 1], cx, PX(48), mDim, cw - PX(8), 1);
			}
			it.row = n; y += it.h + gap;
		}
		else if (it.type == "HERO")                                       // icon|big|line|progress 0-100
		{
			it.h = PX(104);
			it.img.push_back(icon(it.f[0], PX(38))); it.img[0]->setPosition(PX(54), it.h / 2);
			addText(it, mFTitle, it.f[1], PX(104), PX(13), 0xFFFFFFFF, W - PX(120));
			addText(it, mFSub, it.f[2], PX(104), PX(52), 0xFFFFFFE0, W - PX(120));
			y += it.h + gap;
		}
		else if (it.type == "BARS")                                       // label:value:text;...
		{
			auto parts = splitBar(it.f[0], ';'); int n = (int)parts.size();
			it.h = PX(128);
			float cw = W / Math::max(1, n);
			for (int k = 0; k < n; k++)
			{
				auto p = splitBar(parts[k], ':'); p.resize(3);
				addText(it, mFMini, p[0], cw * k + cw / 2, it.h - PX(19), mDim, cw, 1);
			}
			y += it.h + gap;
		}
		else if (it.type == "HEAT")                                       // one digit 0-4 (or - for empty) per day, columns of 7
		{
			it.h = PX(18) * 7 + PX(10);
			addText(it, mFMini, it.f[1], PX(4), PX(4), mDim, PX(60));
			y += it.h + gap;
		}
		else if (it.type == "STAMPS")                                     // label:1/0;...
		{
			auto parts = splitBar(it.f[0], ';'); const int N = 5; const float cw = W / N;
			for (size_t k = 0; k < parts.size(); k++)
			{
				auto p = splitBar(parts[k], ':'); p.resize(3); bool on = p[1] == "1";
				float cx = cw * (k % N) + cw / 2, cy = PX(62) * (k / N);
				addText(it, mFBody->sizeText(p[0]).x() < cw - PX(18) ? mFBody : mFMini, p[0], cx, cy + (mFBody->sizeText(p[0]).x() < cw - PX(18) ? PX(7) : PX(11)), on ? 0xFFFFFFFF : alpha(mDim, 0.6f), cw - PX(16), 1);
				addText(it, mFMini, p[2], cx, cy + PX(31), on ? 0xFFFFFFD0 : alpha(mDim, 0.5f), cw - PX(14), 1);
			}
			it.h = PX(62) * ((parts.size() + N - 1) / N);
			y += it.h + gap;
		}
		else if (it.type == "GAME")                                       // image|title|line|description
		{
			it.h = PX(206);
			auto im = std::make_shared<ImageComponent>(mWindow, true);
			if (!it.f[0].empty() && Utils::FileSystem::exists(it.f[0])) { im->setMaxSize(PX(218), PX(182)); im->setImage(it.f[0]); im->setOrigin(0.5f, 0.5f); }
			else im = icon("gamepad-2", PX(80));
			im->setPosition(PX(121), it.h / 2);
			it.img.push_back(im);
			const float tx = PX(246), tw = W - tx - PX(14);
			float ty = PX(14); int nl = 0;
			for (auto& ln : splitBar(mFBody->wrapText(it.f[1], tw), '\n')) { if (nl++ == 2) break; addText(it, mFBody, ln, tx, ty, mText, tw); ty += mFBody->getHeight(1.05f); }
			addText(it, mFSub, it.f[2], tx, ty, mHeadCol, tw); ty += LH + PX(4);
			for (auto& ln : splitBar(mFSub->wrapText(it.f[3], tw), '\n')) { if (ty + LH > it.h - PX(8)) break; addText(it, mFSub, ln, tx, ty, mDim, tw); ty += LH; }
			y += it.h + gap;
		}
		else if (it.type == "GAP") { it.h = PX(8); y += it.h; }
		prev = it.type;
	}
	if (col > 0) y += gridH(prev) + gap;
	mContentH = y + PX(6);
}

// ---------------------------------------------------------------- moving around
void GuiR36Page::scrollToSelected()
{
	const float view = mSize.y() - PX(112) - (mHasTiles ? PX(26) : 0);
	const float maxS = Math::max(0.0f, mContentH - view);
	if (mSel >= 0)
	{
		Item& it = mItems[mSel];
		bool first = true; for (int i = 0; i < mSel; i++) if (mItems[i].selectable && mItems[i].row != it.row) first = false;
		if (!inGrid(it.type)) { first = true; for (int i = 0; i < mSel; i++) if (mItems[i].selectable) first = false; }
		if (first && it.y + it.h < view) mScrollTo = 0;
		else if (it.y - PX(34) < mScrollTo) mScrollTo = it.y - PX(34);
		else if (it.y + it.h + PX(12) > mScrollTo + view) mScrollTo = it.y + it.h + PX(12) - view;
		bool last = true; for (int i = mSel + 1; i < (int)mItems.size(); i++) if (mItems[i].selectable) last = false;
		if (last && maxS - it.y < 0 && it.y - maxS < view) mScrollTo = maxS;
	}
	mScrollTo = Math::max(0.0f, Math::min(mScrollTo, maxS));
}

void GuiR36Page::move(int dx, int dy)
{
	const float view = mSize.y() - PX(112);
	if (mSel < 0)      // nothing to pick: just scroll
	{
		mScrollTo = Math::max(0.0f, Math::min(mScrollTo + dy * PX(60), Math::max(0.0f, mContentH - view)));
		return;
	}
	Item& cur = mItems[mSel]; int best = -1; float bestD = 1e9f;
	const float cx = cur.x + cur.w / 2;
	for (int i = 0; i < (int)mItems.size(); i++)
	{
		Item& o = mItems[i];
		if (!o.selectable || i == mSel) continue;
		float ox = o.x + o.w / 2;
		float d;
		if (dx) { if (o.y != cur.y || (ox - cx) * dx <= 0) continue; d = std::fabs(ox - cx); }
		else { if ((o.y - cur.y) * dy <= 0) continue; d = std::fabs(o.y - cur.y) * 100 + std::fabs(ox - cx); }
		if (d < bestD) { bestD = d; best = i; }
	}
	if (best < 0 && dx && (cur.type == "TILE" || cur.type == "PIC"))      // run over the edge of a row of icons
	{
		for (int i = mSel + dx; i >= 0 && i < (int)mItems.size(); i += dx) if (mItems[i].selectable && mItems[i].type == cur.type) { best = i; break; }
	}
	if (best >= 0) mSel = best;
	else if (dy)         // no more to pick that way: show the rest of the page
	{
		mScrollTo = Math::max(0.0f, Math::min(mScrollTo + dy * PX(60), Math::max(0.0f, mContentH - view)));
		return;
	}
	scrollToSelected();
	updateHelpPrompts();
}

void GuiR36Page::choose(const std::string& act)
{
	const std::string action = act;      // the page (and its items) may be replaced while we work
	if (action.empty()) return;
	if (action.compare(0, 6, "!play:") == 0)
	{
		mPreviewed = true;
		AudioManager::getInstance()->r36Preview(action.substr(6));
		return;
	}
	if (action.compare(0, 8, "!launch:") == 0) { launchPath(action.substr(8)); return; }
	if (action.compare(0, 5, "!run:") == 0) { runClassic(action.substr(5)); return; }
	if (action == "!back") { goBack(); return; }
	if (action[0] == '=') run(action.substr(1), false);                 // replaces this page
	else if (action[0] == '<' && !mHistory.empty())                      // back to the page before, refreshed by this action
	{
		History h = mHistory.back(); mHistory.pop_back();
		mArgs = h.args; mSel = h.sel; mScrollTo = h.scroll;
		run("KEEP" + action.substr(1), false);
	}
	else if (action[0] == '~') run("KEEP" + action.substr(1), false);    // same page, refreshed in place
	else run(action, true);
}

// ArkOS's own settings screens still need the text screen: step aside, run it, come back to this page
void GuiR36Page::runClassic(const std::string& script)
{
	if (openTool(mWindow, script)) return;
	AudioManager::getInstance()->deinit();
	VolumeControl::getInstance()->deinit();
	mWindow->deinit(true);
	int r = system("sudo chmod 666 /dev/tty1 2>/dev/null");
	r = system(("/bin/bash " + shq(script) + " 2>&1 > /dev/tty1").c_str());
	r = system("setterm -clear all > /dev/tty1 2>/dev/null"); (void)r;
	mWindow->init(true);
	VolumeControl::getInstance()->init();
	AudioManager::getInstance()->init();
	if (Settings::getInstance()->getBool("audio.bgmusic")) AudioManager::getInstance()->playRandomMusic(false);
	mPreviewed = false;
	mHeldX = mHeldY = 0;
}

void GuiR36Page::goBack()
{
	if (mHistory.empty()) { delete this; return; }
	History h = mHistory.back(); mHistory.pop_back();
	mKeepSel = h.sel; mScrollTo = h.scroll;
	if (!h.out.empty()) { mArgs = h.args; mJobKeep = false; mRestoring = true; const std::string o = h.out; parse(o); return; }
	run(h.args, false);
}

bool GuiR36Page::input(InputConfig* config, Input input)
{
	const bool down = input.value != 0;
	if (config->isMappedLike("up", input)) { mHeldY = down ? -1 : 0; mHeldX = 0; mHeldMs = -260; if (down && !mJob) move(0, -1); return true; }
	if (config->isMappedLike("down", input)) { mHeldY = down ? 1 : 0; mHeldX = 0; mHeldMs = -260; if (down && !mJob) move(0, 1); return true; }
	if (config->isMappedLike("left", input)) { mHeldX = down ? -1 : 0; mHeldY = 0; mHeldMs = -260; if (down && !mJob) move(-1, 0); return true; }
	if (config->isMappedLike("right", input)) { mHeldX = down ? 1 : 0; mHeldY = 0; mHeldMs = -260; if (down && !mJob) move(1, 0); return true; }
	if (!down) return true;
	if (config->isMappedTo("pageup", input)) { if (!mJob) for (int i = 0; i < 4; i++) move(0, -1); return true; }
	if (config->isMappedTo("pagedown", input)) { if (!mJob) for (int i = 0; i < 4; i++) move(0, 1); return true; }
	if (config->isMappedTo(BUTTON_BACK, input))
	{
		if (mJob) { mJob = nullptr; if (mItems.empty()) { delete this; return true; } if (!mHistory.empty() && !mJobKeep) { mArgs = mHistory.back().args; mHistory.pop_back(); } return true; }
		goBack(); return true;
	}
	if (mJob) return true;
	if (config->isMappedTo("start", input)) { delete this; return true; }
	if (config->isMappedTo(BUTTON_OK, input) && mSel >= 0) { choose(mItems[mSel].action); return true; }
	if (config->isMappedTo("x", input) && mSel >= 0) { choose(mItems[mSel].alt); return true; }
	return true;
}

void GuiR36Page::update(int dt)
{
	if (mJob)
	{
		mWait += dt; mSpin += dt;
		bool done = false; std::string out;
		{ std::unique_lock<std::mutex> l(mJob->lock); done = mJob->done; if (done) out = mJob->out; }
		if (done) { mJob = nullptr; parse(out); return; }     // may delete this
	}
	if ((mHeldX || mHeldY) && !mJob)
	{
		mHeldMs += dt;
		if (mHeldMs >= 95) { mHeldMs = 0; move(mHeldX, mHeldY); }
	}
	const float k = 1.0f - std::exp(-dt / 60.0f);
	mScroll += (mScrollTo - mScroll) * k; if (std::fabs(mScroll - mScrollTo) < 0.5f) mScroll = mScrollTo;
	if (mSel >= 0)
	{
		Item& it = mItems[mSel];
		if (mSelSnap) { mSelX = it.x; mSelY = it.y; mSelW = it.w; mSelH = it.h; mSelSnap = false; }
		const float q = 1.0f - std::exp(-dt / 45.0f);
		mSelX += (it.x - mSelX) * q; mSelY += (it.y - mSelY) * q; mSelW += (it.w - mSelW) * q; mSelH += (it.h - mSelH) * q;
	}
	if (!mToasts.empty())
	{
		if (!mToastTc) { mToastTc.reset(line(mFSub, fit(mFSub, mToasts.front(), mSize.x() - PX(80)), 0xFFFFFFFF)); mToastMs = 0; }
		mToastMs += Math::min(dt, 60);
		if (mToastMs > (mToasts.size() > 1 ? 1900 : 2800)) { mToasts.erase(mToasts.begin()); mToastTc = nullptr; }
	}
	if (mIntro < 1) mIntro = Math::min(1.0f, mIntro + dt / 320.0f);
	GuiComponent::update(dt);
}

// ---------------------------------------------------------------- drawing
void GuiR36Page::round(const Transform4x4f& t, float x, float y, float w, float h, float r, unsigned int color)
{
	// three corner sizes; a small shape never gets corners bigger than itself
	float c = r >= 12 ? 16.0f : r >= 7 ? 8.0f : 5.0f;
	if (c > 8 && (w < 32 || h < 32)) c = 8;
	if (c > 5 && (w < 16 || h < 16)) c = 5;
	NinePatchComponent& p = c > 8 ? mPatch : c > 5 ? mPatchM : mPatchS;
	if (w < 1 || h < 1) return;
	if (w < 2 * c || h < 2 * c)      // too small for the corners: plain bar
	{
		Renderer::setMatrix(t); Renderer::drawRect(x, y, w, h, color); return;
	}
	p.setPosition(std::floor(x), std::floor(y)); p.setSize(std::floor(w), std::floor(h));
	p.setEdgeColor(color); p.setCenterColor(color);
	p.render(t);
}

void GuiR36Page::render(const Transform4x4f& parentTrans)
{
	Transform4x4f trans = parentTrans * getTransform();
	Renderer::setMatrix(trans);
	const float SW = mSize.x(), SH = mSize.y(), M = PX(24);
	Renderer::drawRect(0, 0, SW, SH, mBg);
	Renderer::drawRect(0, 0, SW, PX(150), alpha(mAccent, mDark ? 0.17f : 0.13f), alpha(mAccent, 0.0f), true);

	const float e = 1 - (1 - mIntro) * (1 - mIntro) * (1 - mIntro);

	// header
	Transform4x4f h = trans; h.translate(Vector3f(M, PX(10), 0));
	Renderer::setMatrix(h);
	if (mTitleTc) mFTitle->renderTextCache(mTitleTc.get());
	if (mSubTc) { Transform4x4f s = h; s.translate(Vector3f(PX(1), std::floor(mFTitle->getHeight(1.0f)) + PX(1), 0)); Renderer::setMatrix(s); mFSub->renderTextCache(mSubTc.get()); }
	if (mBadgeTc)
	{
		float bw = mBadgeTc->metrics.size.x() + PX(26);
		round(trans, SW - M - bw, PX(20), bw, PX(33), 16, mix(mAccent, 0x000000FF, 0.12f));
		Transform4x4f s = trans; s.translate(Vector3f(SW - M - bw + PX(13), PX(20) + (PX(33) - mFBody->getHeight(1.0f)) / 2, 0));
		Renderer::setMatrix(s); mFBody->renderTextCache(mBadgeTc.get());
	}

	// content
	const float top = PX(82), bottom = SH - PX(30) - (mHasTiles ? PX(26) : 0);
	Renderer::pushClipRect(Vector2i(0, (int)top), Vector2i((int)SW, (int)(bottom - top)));
	Transform4x4f c = trans; c.translate(Vector3f(0, std::floor(top - mScroll + (1 - e) * PX(26)), 0));

	auto drawBase = [&](Item& it) {
		if (it.type == "CARD" || it.type == "SWITCH" || it.type == "DUEL" || it.type == "PIC" || it.type == "GAME") round(c, it.x, it.y, it.w, it.h, 16, mCard);
	};
	const float vy0 = mScroll - PX(30), vy1 = mScroll + (bottom - top);
	for (auto& it : mItems) if (it.y + it.h >= vy0 && it.y <= vy1) drawBase(it);

	if (mSel >= 0)
	{
		const bool tile = mItems[mSel].type == "TILE";
		round(c, mSelX, mSelY, mSelW, mSelH, 16, tile ? alpha(mAccent, 0.32f) : mix(mBg, mAccent, mDark ? 0.42f : 0.24f));
	}

	for (int i = 0; i < (int)mItems.size(); i++)
	{
		Item& it = mItems[i];
		if (it.y + it.h < vy0 || it.y > vy1) continue;
		Transform4x4f t = c; t.translate(Vector3f(it.x, it.y, 0));
		if (it.type == "CARD" || it.type == "SWITCH")
		{
			unsigned int col = named(it.type == "CARD" ? it.f[7] : it.f[5], mAccent);
			if (!it.img.empty()) round(t, PX(12), it.h / 2 - PX(18), PX(36), PX(36), PX(9), col);
			if (it.type == "CARD" && !it.f[4].empty())
			{
				float p = Math::max(0.0f, Math::min(1.0f, (float)atof(it.f[4].c_str()) / 100.0f)) * e;
				float x = it.img.empty() ? PX(14) : PX(60), w = it.w - x - PX(14), yy = it.h - PX(9);
				Renderer::setMatrix(t);
				Renderer::drawRect(x, yy, w, PX(3), alpha(mText, 0.14f));
				Renderer::drawRect(x, yy, w * p, PX(3), col);
			}
			if (it.type == "SWITCH")
			{
				bool on = it.f[3] == "1"; float w = PX(48), hh = PX(26), x = it.w - w - PX(14), yy = (it.h - hh) / 2;
				round(t, x, yy, w, hh, 8, on ? named("green", 0) : alpha(mText, 0.22f));
				round(t, on ? x + w - hh + PX(3) : x + PX(3), yy + PX(3), hh - PX(6), hh - PX(6), 8, 0xFFFFFFFF);
			}
		}
		else if (it.type == "TILE") round(t, it.w / 2 - PX(25), PX(8), PX(50), PX(50), 16, named(it.f[1], mAccent));
		else if (it.type == "ROW") { Renderer::setMatrix(t); Renderer::drawRect(PX(8), it.h - 1, it.w - PX(16), 1.0f, alpha(mText, 0.09f)); }
		else if (it.type == "BANNER") round(t, 0, 0, it.w, it.h, 16, named(it.f[0] == "good" ? "green" : it.f[0] == "bad" ? "red" : "indigo", mAccent));
		else if (it.type == "HERO")
		{
			round(t, 0, 0, it.w, it.h, 16, mix(mAccent, 0x000000FF, 0.22f));
			round(t, PX(20), it.h / 2 - PX(34), PX(68), PX(68), 16, 0xFFFFFF2E);
			float p = Math::max(0.0f, Math::min(1.0f, (float)atof(it.f[3].c_str()) / 100.0f)) * e, w = it.w - PX(124);
			if (!it.f[3].empty())
			{
				round(t, PX(104), PX(78), w, PX(10), 5, 0xFFFFFF38);
				if (w * p >= PX(10)) round(t, PX(104), PX(78), w * p, PX(10), 5, 0xFFFFFFFF);
			}
		}
		else if (it.type == "STATS")
		{
			int n = Math::max(1, it.row); float g = PX(8), cw = (it.w - g * (n - 1)) / n;
			for (int k = 0; k < n; k++) round(t, k * (cw + g), 0, cw, it.h, 16, mCard);
		}
		else if (it.type == "BARS")
		{
			auto parts = splitBar(it.f[0], ';'); int n = (int)parts.size(); float mx = 1;
			for (auto& p : parts) { auto q = splitBar(p, ':'); if (q.size() > 1) mx = Math::max(mx, (float)atof(q[1].c_str())); }
			float cw = it.w / n, bw = Math::min(cw * 0.62f, PX(44)), H = it.h - PX(26);
			for (int k = 0; k < n; k++)
			{
				auto q = splitBar(parts[k], ':'); float v = q.size() > 1 ? (float)atof(q[1].c_str()) : 0;
				float bh = Math::max(PX(4), H * v / mx * e);
				round(t, cw * k + (cw - bw) / 2, H - bh, bw, bh, 5, v > 0 ? (v >= mx ? mAccent : mix(mBg, mAccent, 0.62f)) : alpha(mText, 0.12f));
			}
		}
		else if (it.type == "HEAT")
		{
			const std::string& d = it.f[0]; float cs = PX(18); int cols = ((int)d.size() + 6) / 7;
			float x0 = (it.w - cols * cs) / 2;
			Renderer::setMatrix(t);
			for (size_t k = 0; k < d.size(); k++)
			{
				if (d[k] == '-') continue;
				int lv = d[k] - '0';
				Renderer::drawRect(x0 + (k / 7) * cs, PX(4) + (k % 7) * cs, cs - PX(3), cs - PX(3), lv <= 0 ? alpha(mText, 0.09f) : mix(mBg, mAccent, 0.28f + 0.24f * Math::min(lv, 3)));
			}
		}
		else if (it.type == "STAMPS")
		{
			auto parts = splitBar(it.f[0], ';'); const int N = 5; const float cw = it.w / N;
			static const char* cols[] = { "indigo", "teal", "pink", "orange", "green", "blue", "purple", "red" };
			for (size_t k = 0; k < parts.size(); k++)
			{
				auto p = splitBar(parts[k], ':'); bool on = p.size() > 1 && p[1] == "1";
				round(t, cw * (k % N) + PX(4), PX(62) * (k / N), cw - PX(8), PX(55), 16, on ? mix(named(cols[k % 8], 0), 0x000000FF, 0.12f) : alpha(mText, 0.06f));
			}
		}
		for (size_t k = 0; k < it.img.size(); k++)
		{
			if (it.type == "PIC" && k == 1) round(t, it.w - PX(31), PX(7), PX(24), PX(24), 8, named("green", mAccent));
			it.img[k]->render(t);
		}
		for (size_t k = 0; k < it.txt.size(); k++)
		{
			Transform4x4f tt = t; tt.translate(Vector3f(it.txtPos[k].x(), it.txtPos[k].y(), 0));
			Renderer::setMatrix(tt); it.txtFont[k]->renderTextCache(it.txt[k].get());
		}
	}
	Renderer::popClipRect();

	// scroll hint
	const float view = bottom - top;
	if (mContentH > view + 2)
	{
		Renderer::setMatrix(trans);
		float bh = view * view / mContentH, by = top + (view - bh) * (mScroll / (mContentH - view));
		Renderer::drawRect(SW - PX(8), by, PX(3), bh, alpha(mText, 0.28f));
	}

	// what the highlighted icon does
	if (mHasTiles && mSel >= 0 && (mItems[mSel].type == "TILE" || mItems[mSel].type == "PIC"))
	{
		const std::string d = mItems[mSel].f[mItems[mSel].type == "PIC" ? 2 : 3];
		if (d != mDescShown || !mDescTc) { mDescShown = d; mDescTc.reset(line(mFSub, fit(mFSub, d, SW - 2 * M), mDim)); }
		Transform4x4f s = trans; s.translate(Vector3f(std::floor((SW - mDescTc->metrics.size.x()) / 2), bottom + PX(4), 0));
		Renderer::setMatrix(s); mFSub->renderTextCache(mDescTc.get());
	}

	// what the buttons do (the menu's own help bar is hidden behind full-screen pages on small screens)
	if (mWindow->peekGui() == this && !mToastTc)
	{
		if (!mHints || mHintSel != mSel) buildHints();
		float x = SW - M;
		for (int i = (int)mHintTc.size() - 1; i >= 0; i--)
		{
			const float y = SH - PX(25), ch = PX(18);
			x -= mHintTc[i].second->metrics.size.x();
			Transform4x4f s = trans; s.translate(Vector3f(std::floor(x), std::floor(y + (ch - mFMini->getHeight(1.0f)) / 2), 0));
			Renderer::setMatrix(s); mFMini->renderTextCache(mHintTc[i].second.get());
			x -= ch + PX(6);
			round(trans, x, y, ch, ch, 8, mix(mBg, mText, 0.22f));
			s = trans; s.translate(Vector3f(std::floor(x + (ch - mHintTc[i].first->metrics.size.x()) / 2), std::floor(y + (ch - mFMini->getHeight(1.0f)) / 2), 0));
			Renderer::setMatrix(s); mFMini->renderTextCache(mHintTc[i].first.get());
			x -= PX(16);
		}
	}

	// short message, sliding up from the bottom
	if (mToastTc)
	{
		float in = Math::min(1.0f, mToastMs / 180.0f); in = 1 - (1 - in) * (1 - in);
		const float w = mToastTc->metrics.size.x() + PX(34), hh = PX(28), x = (SW - w) / 2, y = SH - PX(31) + (1 - in) * PX(31);
		round(trans, x, y + PX(2), w, hh, 16, 0x00000055);
		round(trans, x, y, w, hh, 16, mix(mAccent, 0x000000FF, 0.35f));
		Transform4x4f s = trans; s.translate(Vector3f(std::floor(x + PX(17)), std::floor(y + (hh - mFSub->getHeight(1.0f)) / 2), 0));
		Renderer::setMatrix(s); mFSub->renderTextCache(mToastTc.get());
	}

	// working...
	if (mJob && (mItems.empty() || mWait > 250))
	{
		Renderer::setMatrix(trans);
		if (!mItems.empty()) Renderer::drawRect(0, top, SW, SH - top, alpha(mBg, 0.72f));
		for (int k = 0; k < 3; k++)
		{
			float ph = std::sin((mSpin / 1000.0f) * 5.0f - k * 0.7f); float sz = PX(12) + PX(3) * ph;
			round(trans, SW / 2 + (k - 1) * PX(26) - sz / 2, SH / 2 - sz / 2, sz, sz, 5, alpha(mAccent, 0.55f + 0.4f * (ph * 0.5f + 0.5f)));
		}
	}
}

void GuiR36Page::buildHints()
{
	mHintTc.clear(); mHints = true; mHintSel = mSel;
	auto add = [this](std::string b, const std::string& t) {
		b = Utils::String::toUpper(b);
		mHintTc.push_back({ std::shared_ptr<TextCache>(line(mFMini, b, mText)), std::shared_ptr<TextCache>(line(mFMini, t, mDim)) });
	};
	if (mSel >= 0 && mSel < (int)mItems.size())
	{
		const std::string& a = mItems[mSel].action;
		if (!mItems[mSel].alt.empty()) add("x", "Listen");
		add(BUTTON_OK, a.compare(0, 8, "!launch:") == 0 ? "Play" : mItems[mSel].type == "SWITCH" ? "Switch" : "Select");
	}
	add(BUTTON_BACK, "Back");
}

std::vector<HelpPrompt> GuiR36Page::getHelpPrompts()
{
	std::vector<HelpPrompt> p;
	p.push_back(HelpPrompt(BUTTON_BACK, "BACK"));
	if (mSel >= 0 && mSel < (int)mItems.size())
	{
		if (!mItems[mSel].alt.empty()) p.push_back(HelpPrompt("x", "LISTEN"));
		p.push_back(HelpPrompt(BUTTON_OK, "SELECT"));
	}
	p.push_back(HelpPrompt("up/down", mSel >= 0 ? "CHOOSE" : "SCROLL"));
	return p;
}
