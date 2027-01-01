#include "guis/GuiR36Guide.h"
#include "guis/GuiR36Page.h"
#include "views/ViewController.h"
#include "views/gamelist/IGameListView.h"
#include "renderers/Renderer.h"
#include "utils/FileSystemUtil.h"
#include "utils/StringUtil.h"
#include "FileData.h"
#include "HelpPrompt.h"
#include "Settings.h"
#include "SystemData.h"
#include "Window.h"
#include <fstream>
#include <map>

GuiR36Guide::GuiR36Guide(Window* window, const std::string& pic) : GuiComponent(window), mImage(window, true, false)
{
	const float w = (float)Renderer::getScreenWidth(), h = (float)Renderer::getScreenHeight();
	setSize(w, h);
	mImage.setOrigin(0.5f, 0.5f);
	mImage.setPosition(w / 2, h / 2);
	mImage.setMaxSize(w, h);
	mImage.setImage(pic);
}

bool GuiR36Guide::input(InputConfig* /*config*/, Input input)
{
	if (input.value != 0 && mFade > 0.2f) delete this;      // any button closes it
	return true;
}

void GuiR36Guide::update(int deltaTime)
{
	mFade = std::min(1.0f, mFade + deltaTime / 140.0f);
	GuiComponent::update(deltaTime);
}

void GuiR36Guide::render(const Transform4x4f& parentTrans)
{
	Transform4x4f t = parentTrans * getTransform();
	Renderer::setMatrix(t);
	Renderer::drawRect(0.0f, 0.0f, mSize.x(), mSize.y(), (unsigned int)(mFade * 255), (unsigned int)(mFade * 255));
	mImage.setOpacity((unsigned char)(mFade * 255));
	mImage.render(t);
}

std::vector<HelpPrompt> GuiR36Guide::getHelpPrompts() { return std::vector<HelpPrompt>(); }

std::string GuiR36Guide::picture(const std::string& system)
{
	const std::string engine = GuiR36Page::enginePath();
	if (engine.empty()) return "";
	const std::string dir = Utils::FileSystem::getParent(engine) + "/guide/";
	std::string page = "other", line;
	std::ifstream f(dir + "systems.txt");           // "snes snes"
	while (std::getline(f, line))
	{
		size_t k = line.find(' ');
		if (k != std::string::npos && line.substr(0, k) == system) { page = Utils::String::trim(line.substr(k + 1)); break; }
	}
	std::string theme = Settings::getInstance()->getString("ThemeSet"), mode = Settings::getInstance()->getString("ThemeColorSet");
	if (mode != "light") mode = "dark";
	if (!Utils::FileSystem::isDirectory(dir + theme)) theme = "Lumen";
	for (auto p : { page, std::string("other") })
	{
		const std::string pic = dir + theme + "/" + mode + "/" + p + ".png";
		if (Utils::FileSystem::exists(pic)) return pic;
	}
	return "";
}

bool GuiR36Guide::goToTodaysPick(Window* window)
{
	std::ifstream f(Utils::FileSystem::getHomePath() + "/.emulationstation/collections/custom-Game of the Day.cfg");
	std::string path;
	std::getline(f, path);
	path = Utils::String::trim(path);
	if (!path.empty())
		for (auto sys : SystemData::sSystemVector)
		{
			if (sys->isCollection() || !sys->isGameSystem() || sys->getRootFolder() == nullptr) continue;
			FileData* game = nullptr;
			for (auto g : sys->getRootFolder()->getFilesRecursive(GAME, true))      // only games that are shown
				if (g->getPath() == path) { game = g; break; }
			if (game == nullptr) continue;
			while (window->peekGui() && window->peekGui() != ViewController::get()) delete window->peekGui();
			auto view = ViewController::get()->getGameListView(sys);
			if (view == nullptr) return false;
			ViewController::get()->goToGameList(sys);
			view->setCursor(game);
			window->displayNotificationMessage("Today's pick  -  " + game->getName());
			return true;
		}
	window->displayNotificationMessage("No pick for today yet. It is made a minute after the menu starts.");
	return false;
}

bool GuiR36Guide::shortcut(Window* window, const std::string& button)
{
	if (button != "a" && button != "y") return false;
	ViewController* vc = ViewController::get();
	GuiComponent* top = window->peekGui();
	if (button == "y" && dynamic_cast<GuiR36Guide*>(top)) { delete top; return true; }      // the same buttons close it again
	if (vc->isAnimationPlaying(0) || vc->isAnimationPlaying(1)) return true;                // a game is starting, or a page is sliding
	if (button == "a") { goToTodaysPick(window); return true; }
	if (top != vc) return true;
	std::string sys;
	if (vc->getState().viewing == ViewController::GAME_LIST)
	{
		auto view = vc->getGameListView(vc->getState().getSystem());
		FileData* cur = view ? view->getCursor() : nullptr;
		if (cur != nullptr && cur->getType() == GAME && !cur->isPlaceHolder()) cur = cur->getSourceFileData();
		sys = cur != nullptr && cur->getSystem() ? cur->getSystem()->getName() : vc->getState().getSystem()->getName();
	}
	else if (vc->getState().viewing == ViewController::SYSTEM_SELECT && vc->getState().getSystem())
		sys = vc->getState().getSystem()->getName();
	const std::string pic = picture(sys);
	if (!pic.empty()) window->pushGui(new GuiR36Guide(window, pic));
	return true;
}

std::string GuiR36Guide::deviceName(SystemData* system)
{
	static const std::map<std::string, std::string> names = {
		{ "nes", "NES" }, { "famicom", "Famicom" }, { "fds", "Famicom Disk System" }, { "snes", "SNES" }, { "snes-hacks", "SNES" }, { "sfc", "Super Famicom" }, { "satellaview", "Satellaview" }, { "n64", "N64" }, { "n64dd", "N64" },
		{ "gb", "Game Boy" }, { "sgb", "Super Game Boy" }, { "gbc", "Game Boy Color" }, { "gba", "Game Boy Advance" }, { "nds", "Nintendo DS" }, { "virtualboy", "Virtual Boy" }, { "pokemonmini", "Pokemon Mini" }, { "gameandwatch", "Game & Watch" },
		{ "megadrive", "Genesis" }, { "genesis", "Genesis" }, { "segacd", "Sega CD" }, { "sega32x", "32X" }, { "mastersystem", "Master System" }, { "gamegear", "Game Gear" }, { "sg-1000", "SG-1000" }, { "saturn", "Saturn" }, { "dreamcast", "Dreamcast" },
		{ "psx", "PlayStation" }, { "psp", "PSP" }, { "pspminis", "PSP" }, { "pcengine", "PC Engine" }, { "pcenginecd", "PC Engine CD" }, { "turbografx", "TurboGrafx-16" }, { "turbografxcd", "TurboGrafx-CD" }, { "supergrafx", "SuperGrafx" }, { "pcfx", "PC-FX" },
		{ "neogeo", "Neo Geo" }, { "neogeocd", "Neo Geo CD" }, { "ngp", "Neo Geo Pocket" }, { "ngpc", "Neo Geo Pocket Color" }, { "arcade", "Arcade" }, { "mame", "Arcade" }, { "mame2003", "Arcade" }, { "fbneo", "Arcade" }, { "cps1", "CPS-1" }, { "cps2", "CPS-2" }, { "cps3", "CPS-3" },
		{ "naomi", "Naomi" }, { "atomiswave", "Atomiswave" }, { "atari2600", "Atari 2600" }, { "atari5200", "Atari 5200" }, { "atari7800", "Atari 7800" }, { "atarilynx", "Lynx" }, { "atarijaguar", "Jaguar" }, { "atarist", "Atari ST" }, { "atari800", "Atari 800" },
		{ "msx", "MSX" }, { "msx2", "MSX2" }, { "wonderswan", "WonderSwan" }, { "wonderswancolor", "WonderSwan Color" }, { "coleco", "ColecoVision" }, { "intellivision", "Intellivision" }, { "3do", "3DO" }, { "vectrex", "Vectrex" }, { "amiga", "Amiga" }, { "c64", "C64" },
		{ "dos", "DOS" }, { "scummvm", "ScummVM" }, { "ports", "Port" }, { "pico-8", "PICO-8" }, { "openbor", "OpenBOR" }, { "doom", "Doom" }, { "easyrpg", "RPG Maker" } };
	if (system == nullptr) return "";
	auto it = names.find(system->getName());
	return it != names.end() ? it->second : system->getFullName();
}
