#include <regex>
#include <dirent.h>
#include <mutex>
#include <unordered_map>
#include <unordered_set>
#include "guis/GuiR36Page.h"
#include <fstream>
#include <string>
#include "FileData.h"

#include "utils/FileSystemUtil.h"
#include "utils/StringUtil.h"
#include "utils/TimeUtil.h"
#include "AudioManager.h"
#include "CollectionSystemManager.h"
#include "FileFilterIndex.h"
#include "FileSorts.h"
#include "Log.h"
#include "MameNames.h"
#include "platform.h"
#include "Scripting.h"
#include "SystemData.h"
#include "VolumeControl.h"
#include "Window.h"
#include "views/UIModeController.h"
#include <assert.h>
#include "Gamelist.h"
#include <algorithm>

FileData::FileData(FileType type, const std::string& path, SystemData* system)
	: mType(type), mSystem(system), mParent(NULL), mMetadata(type == GAME ? GAME_METADATA : FOLDER_METADATA) // metadata is REALLY set in the constructor!
{
	mPath = Utils::FileSystem::createRelativePath(path, getSystemEnvData()->mStartPath, false);
	
//	TRACE("FileData : " << mPath);

	// metadata needs at least a name field (since that's what getName() will return)
	if (mMetadata.get("name").empty())
		mMetadata.set("name", getDisplayName());
	
	mMetadata.resetChangedFlag();
}

const std::string FileData::getPath() const
{ 	
	if (mPath.empty())
		return getSystemEnvData()->mStartPath;

	return Utils::FileSystem::resolveRelativePath(mPath, getSystemEnvData()->mStartPath, true);	
}

inline SystemEnvironmentData* FileData::getSystemEnvData() const
{ 
	return mSystem->getSystemEnvData(); 
}

std::string FileData::getSystemName() const
{
	return mSystem->getName();
}

FileData::~FileData()
{
	if(mParent)
		mParent->removeChild(this);

	if(mType == GAME)
		mSystem->removeFromIndex(this);	
}

std::string FileData::getDisplayName() const
{
	std::string stem = Utils::FileSystem::getStem(getPath());
	if(mSystem && mSystem->hasPlatformId(PlatformIds::ARCADE) || mSystem->hasPlatformId(PlatformIds::NEOGEO))
		stem = MameNames::getInstance()->getRealName(stem);

	return stem;
}

std::string FileData::getCleanName() const
{
	return Utils::String::removeParenthesis(this->getDisplayName());
}

// R36S: asking the SD card for every possible picture name of every game took tens of thousands of lookups at start-up.
// Each picture folder is read once instead. Forgotten after a game or a scrape, so new pictures are still found.
static std::unordered_map<std::string, std::unordered_set<std::string>> sArtFolders;
static std::mutex sArtLock;
void FileData::forgetLocalArt() { std::unique_lock<std::mutex> l(sArtLock); sArtFolders.clear(); }

static bool localArtExists(const std::string& path)
{
	const size_t k = path.rfind('/');
	if (k == std::string::npos) return Utils::FileSystem::exists(path);
	const std::string dir = path.substr(0, k);
	if (dir.size() < 7 || dir.compare(dir.size() - 7, 7, "/images") != 0) return Utils::FileSystem::exists(path);
	std::unique_lock<std::mutex> l(sArtLock);
	auto it = sArtFolders.find(dir);
	if (it == sArtFolders.end())
	{
		it = sArtFolders.emplace(dir, std::unordered_set<std::string>()).first;
		if (DIR* d = opendir(dir.c_str())) { while (dirent* e = readdir(d)) it->second.insert(Utils::String::toLower(e->d_name)); closedir(d); }
	}
	return it->second.count(Utils::String::toLower(path.substr(k + 1))) > 0;      // the card doesn't care about capitals either
}

const std::string FileData::getThumbnailPath()
{
	std::string thumbnail = getMetadata().get("thumbnail");

	// no thumbnail, try image
	if(thumbnail.empty())
	{
		thumbnail = getMetadata().get("image");
		
		// no image, try to use local image
		if(thumbnail.empty() && Settings::getInstance()->getBool("LocalArt"))
		{
			const char* extList[2] = { ".png", ".jpg" };
			for(int i = 0; i < 2; i++)
			{
				if(thumbnail.empty())
				{
					std::string path = getSystemEnvData()->mStartPath + "/images/" + getDisplayName() + "-thumb" + extList[i];
					if (localArtExists(path))
					{
						setMetadata("thumbnail", path);
						thumbnail = path;
					}
				}
			}
		}

		if (thumbnail.empty())
			thumbnail = getMetadata().get("image");

		// no image, try to use local image
		if (thumbnail.empty() && Settings::getInstance()->getBool("LocalArt"))
		{
			const char* extList[2] = { ".png", ".jpg" };
			for (int i = 0; i < 2; i++)
			{
				if (thumbnail.empty())
				{
					std::string path = getSystemEnvData()->mStartPath + "/images/" + getDisplayName() + "-image" + extList[i];					
					if (!localArtExists(path))
						path = getSystemEnvData()->mStartPath + "/images/" + getDisplayName() + extList[i];

					if (localArtExists(path))
						thumbnail = path;
				}
			}
		}
	}

	return thumbnail;
}

const bool FileData::getFavorite()
{
	return getMetadata().get("favorite") == "true";
}

const bool FileData::getHidden()
{
	return getMetadata().get("hidden") == "true";
}

const bool FileData::getKidGame()
{
	return getMetadata().get("kidgame") != "false";
}

// R36S: the number in front of a name ("0827 ", "064.", "(12) "). Returns how many digits, and where the name itself starts.
static int r36Number(const std::string& n, size_t& start)
{
	size_t i = 0; bool open = !n.empty() && (n[0] == '(' || n[0] == '[');
	if (open) i++;
	size_t d = i;
	while (i < n.size() && n[i] >= '0' && n[i] <= '9') i++;
	int digits = (int)(i - d);
	if (digits < 2 || digits > 4) return 0;
	if (open) { if (i >= n.size() || (n[i] != ')' && n[i] != ']')) return 0; i++; }
	size_t sep = i;
	while (i < n.size() && (n[i] == ' ' || n[i] == '.' || n[i] == '-' || n[i] == '_')) i++;
	if ((i == sep && !open) || i >= n.size()) return 0;
	start = i;
	return digits;
}

std::string FileData::r36Shown(const std::string& name) const
{
	size_t start = 0;
	return mR36Digits != 0 && r36Number(name, start) == mR36Digits ? name.substr(start) : name;
}

// A folder counts as a numbered list when most of its games have a number of the same length. 1942 or 007 on their own stay.
void FileData::r36HideNumbers(FolderData* root)
{
	std::unordered_map<std::string, std::vector<FileData*>> folders;
	for (auto g : root->getFilesRecursive(GAME)) folders[Utils::FileSystem::getParent(g->getPath())].push_back(g);
	for (auto& f : folders)
	{
		int count[5] = { 0, 0, 0, 0, 0 }; size_t start;
		for (auto g : f.second) count[r36Number(g->getMetadata().get("name"), start)]++;
		for (int d = 2; d <= 4; d++)
			if (count[d] >= 8 && count[d] * 10 >= (int)f.second.size() * 6)
				for (auto g : f.second)
					if (r36Number(g->getMetadata().get("name"), start) == d) g->mR36Digits = (unsigned char)d;
	}
}

static std::shared_ptr<bool> showFilenames;

void FileData::resetSettings()
{
	showFilenames = nullptr;
}

const std::string FileData::getName()
{
	if (showFilenames == nullptr)
		showFilenames = std::make_shared<bool>(Settings::getInstance()->getBool("ShowFilenames"));

	// Faster than accessing map each time
	if (*showFilenames)
	{
		if (mSystem != nullptr && !mSystem->hasPlatformId(PlatformIds::ARCADE) && !mSystem->hasPlatformId(PlatformIds::NEOGEO))
			return r36Shown(Utils::FileSystem::getStem(getPath()));
		else
			return getDisplayName();
	}

	return mR36Digits ? r36Shown(getMetadata().getName()) : getMetadata().getName();
}

const std::string FileData::getGovernor() const
{
	return getMetadata().get("governor");
}

const std::string FileData::getCore() const
{
	return getMetadata().get("core");
}

const std::string FileData::getEmulator() const
{
	return getMetadata().get("emulator");
}

const std::string FileData::getVideoPath()
{
	std::string video = getMetadata().get("video");
	
	// no video, try to use local video
	if(video.empty() && Settings::getInstance()->getBool("LocalArt"))
	{
		std::string path = getSystemEnvData()->mStartPath + "/images/" + getDisplayName() + "-video.mp4";
		if (localArtExists(path))
		{
			setMetadata("video", path);
			video = path;
		}
	}
	
	return video;
}

const std::string FileData::getMarqueePath()
{
	std::string marquee = getMetadata().get("marquee");

	// no marquee, try to use local marquee
	if (marquee.empty() && Settings::getInstance()->getBool("LocalArt"))
	{
		const char* extList[2] = { ".png", ".jpg" };
		for(int i = 0; i < 2; i++)
		{
			if(marquee.empty())
			{
				std::string path = getSystemEnvData()->mStartPath + "/images/" + getDisplayName() + "-marquee" + extList[i];
				if(localArtExists(path))
				{
					setMetadata("marquee", path);
					marquee = path;
				}
			}
		}
	}

	return marquee;
}

const std::string FileData::getImagePath()
{
	std::string image = getMetadata().get("image");

	// no image, try to use local image
	if(image.empty())
	{
		auto romExt = Utils::String::toLower(Utils::FileSystem::getExtension(getPath()));
		if (romExt == ".png" || (getSystemName() == "pico8" && romExt == ".p8"))
			return getPath();
			
		const char* extList[2] = { ".png", ".jpg" };
		for(int i = 0; i < 2; i++)
		{
			if(image.empty())
			{
				std::string path = getSystemEnvData()->mStartPath + "/images/" + getDisplayName() + "-image" + extList[i];
				if(localArtExists(path))
				{
						setMetadata("image", path);
						image = path;
				}
			}
		}
	}

	return image;
}

std::string FileData::getKey() {
	return getFileName();
}

const bool FileData::isArcadeAsset()
{
	if (mSystem && (mSystem->hasPlatformId(PlatformIds::ARCADE) || mSystem->hasPlatformId(PlatformIds::NEOGEO)))
	{	
		const std::string stem = Utils::FileSystem::getStem(getPath());
		return MameNames::getInstance()->isBios(stem) || MameNames::getInstance()->isDevice(stem);		
	}

	return false;
}

FileData* FileData::getSourceFileData()
{
	return this;
}

void FileData::launchGame(Window* window)
{
	LOG(LogInfo) << "Attempting to launch game...";

	AudioManager::getInstance()->deinit();
	VolumeControl::getInstance()->deinit();

	bool hideWindow = Settings::getInstance()->getBool("HideWindow");
	window->deinit(hideWindow);

	std::string command = getSystemEnvData()->mLaunchCommand;

	const std::string rom = Utils::FileSystem::getEscapedPath(getPath());
	const std::string basename = Utils::FileSystem::getStem(getPath());
	const std::string rom_raw = Utils::FileSystem::getPreferredPath(getPath());
	
	std::string emulator = getEmulator();
	if (emulator.length() == 0)
		emulator = getSystemEnvData()->getDefaultEmulator();

	std::string core = getCore();
	if (core.length() == 0)
		core = getSystemEnvData()->getDefaultCore(emulator);

	std::string governor = getGovernor();
	if (governor.length() == 0)
		governor = getSystemEnvData()->getDefaultGovernor(emulator);
		if (governor.length() == 0)
			governor = Settings::getInstance()->getString(getName() + ".governor");
			if (governor.length() == 0)
				governor = Settings::getInstance()->getString(getSystemName() + ".governor");
				if (governor.length() == 0)
					governor = getSystemEnvData()->getDefaultGovernor(getSystemEnvData()->getDefaultEmulator());
					if (governor.length() == 0)
						governor = getSystemEnvData()->defaultGovernor();

	std::string customCommandLine = getSystemEnvData()->getEmulatorCommandLine(emulator);
	if (customCommandLine.length() > 0)
		command = customCommandLine;
	


	command = Utils::String::replace(command, "%GOVERNOR%", governor);
	command = Utils::String::replace(command, "%EMULATOR%", emulator);
	command = Utils::String::replace(command, "%CORE%", core);

	command = Utils::String::replace(command, "%ROM%", rom);
	command = Utils::String::replace(command, "%BASENAME%", basename);
	command = Utils::String::replace(command, "%ROM_RAW%", rom_raw);		
	command = Utils::String::replace(command, "%SYSTEM%", getSystemName());
	command = Utils::String::replace(command, "%HOME%", Utils::FileSystem::getHomePath());

	if (Utils::FileSystem::exists("/usr/local/bin/quickmode.sh"))
	{
	    FileData* gameToUpdate = getSourceFileData();

    	int timesPlayed = gameToUpdate->getMetadata().getInt("playcount") + 1;
	    gameToUpdate->getMetadata().set("playcount", std::to_string(static_cast<long long>(timesPlayed)));

	    //update last played time
	    gameToUpdate->getMetadata().set("lastplayed", Utils::Time::DateTime(Utils::Time::now()));
	    CollectionSystemManager::get()->refreshCollectionSystems(gameToUpdate);

	    saveToGamelistRecovery(gameToUpdate);
    }

	Scripting::fireEvent("game-start", rom, basename);

	LOG(LogInfo) << "	" << command;

	// R36S: a game set to "always start it like this" goes through play.py (its own look, controls, start point...).
	// If that can't start it, it answers 3 and the normal command runs.
	{
		std::ifstream always(Utils::FileSystem::getHomePath() + "/.config/r36s-always.txt");
		std::string l; const std::string self = getSourceFileData()->getPath(), engine = GuiR36Page::enginePath();
		bool ours = false; while (!engine.empty() && !ours && std::getline(always, l)) ours = (l == self);
		// games made for a mouse or light gun: the stick becomes one (mousegames.txt: folders|kind|name)
		if (!engine.empty() && !ours)
		{
			std::ifstream mg(Utils::FileSystem::getParent(engine) + "/mousegames.txt"); const std::string stem = Utils::String::toLower(Utils::FileSystem::getStem(self)), dirs = Utils::String::toLower(self);
			while (!ours && std::getline(mg, l))
			{
				const size_t p = l.find('|'), q = p == std::string::npos ? p : l.find('|', p + 1); if (q == std::string::npos || l[0] == '#') continue;
				bool here = false; for (auto& d : Utils::String::split(l.substr(0, p), ',')) if (dirs.find("/" + d + "/") != std::string::npos) here = true;
				try { ours = here && std::regex_search(stem, std::regex(Utils::String::trim(l.substr(q + 1)))); } catch (std::regex_error&) {}
			}
		}
		if (ours)
			{
				std::string e = "'"; for (char ch : self) { if (ch == '\'') e += "'\\''"; else e += ch; } e += "'";
				command = "python3 " + Utils::FileSystem::getParent(engine) + "/play.py --always " + e + " 2>/tmp/r36s-always.log; if [ $? -eq 3 ]; then " + command + "; fi";
			}
	}

	forgetLocalArt();
	int exitCode = runSystemCommand(command, getDisplayName(), hideWindow ? NULL : window);
	if (exitCode != 0)
	{
		LOG(LogWarning) << "...launch terminated with nonzero exit code " << exitCode << "!";
	}

	Scripting::fireEvent("game-end");

	window->init(hideWindow);

	VolumeControl::getInstance()->init();
	AudioManager::getInstance()->init();	
	window->normalizeNextUpdate();

	//update number of times the game has been launched
	if ((exitCode == 0) && !(Utils::FileSystem::exists("/usr/local/bin/quickmode.sh")))
	{
		FileData* gameToUpdate = getSourceFileData();

		int timesPlayed = gameToUpdate->getMetadata().getInt("playcount") + 1;
		gameToUpdate->getMetadata().set("playcount", std::to_string(static_cast<long long>(timesPlayed)));

		//update last played time
		gameToUpdate->getMetadata().set("lastplayed", Utils::Time::DateTime(Utils::Time::now()));
		CollectionSystemManager::get()->refreshCollectionSystems(gameToUpdate);

		saveToGamelistRecovery(gameToUpdate);
	}

	// music
	if (Settings::getInstance()->getBool("audio.bgmusic"))
		AudioManager::getInstance()->playRandomMusic();
}

CollectionFileData::CollectionFileData(FileData* file, SystemData* system)
	: FileData(file->getSourceFileData()->getType(), "", system)
{
	mSourceFileData = file->getSourceFileData();
	mParent = NULL;
	// metadata = mSourceFileData->metadata;	
	mDirty = true;
}

SystemEnvironmentData* CollectionFileData::getSystemEnvData() const
{ 
	return mSourceFileData->getSystemEnvData();
}

const std::string CollectionFileData::getPath() const
{
	return mSourceFileData->getPath();
}

std::string CollectionFileData::getSystemName() const
{
	return mSourceFileData->getSystem()->getName();
}

CollectionFileData::~CollectionFileData()
{
	// need to remove collection file data at the collection object destructor
	if(mParent)
		mParent->removeChild(this);
	mParent = NULL;
}

std::string CollectionFileData::getKey() {
	return getFullPath();
}

FileData* CollectionFileData::getSourceFileData()
{
	return mSourceFileData;
}

void CollectionFileData::refreshMetadata()
{
	// metadata = mSourceFileData->metadata;
	mDirty = true;
}

const std::string CollectionFileData::getName()
{
	if (mDirty) {
		mCollectionFileName = Utils::String::removeParenthesis(mSourceFileData->getShownName());
		mCollectionFileName += " [" + Utils::String::toUpper(mSourceFileData->getSystem()->getName()) + "]";
		mDirty = false;
	}

	if (Settings::getInstance()->getBool("CollectionShowSystemInfo"))
		return mCollectionFileName;
		
	return Utils::String::removeParenthesis(mSourceFileData->getShownName());
}

const std::vector<FileData*> FolderData::getChildrenListToDisplay() 
{
	std::vector<FileData*> ret;

	std::string showFoldersMode = Settings::getInstance()->getString("FolderViewMode");
	
	bool showHiddenFiles = Settings::getInstance()->getBool("ShowHiddenFiles");
	bool filterKidGame = false;

	if (!Settings::getInstance()->getBool("ForceDisableFilters")) 
	{
		if (UIModeController::getInstance()->isUIModeKiosk())
			showHiddenFiles = false;

		if (UIModeController::getInstance()->isUIModeKid())
			filterKidGame = true;
	}

	auto sys = CollectionSystemManager::get()->getSystemToView(mSystem);

	std::vector<std::string> hiddenExts;
	if (!mSystem->isGroupSystem() && !mSystem->isCollection())
		hiddenExts = Utils::String::split(Utils::String::toLower(Settings::getInstance()->getString(mSystem->getName() + ".HiddenExt")), ';');

	FileFilterIndex* idx = sys->getIndex(false);
	if (idx != nullptr && !idx->isFiltered())
		idx = nullptr;

	std::vector<FileData*>* items = &mChildren;

	std::vector<FileData*> flatGameList;
	if (showFoldersMode == "never")
	{
		flatGameList = getFlatGameList(false, sys);
		items = &flatGameList;
	}

	bool refactorUniqueGameFolders = (showFoldersMode == "having multiple games");

	for (auto it = items->cbegin(); it != items->cend(); it++)
	{
		if (idx != nullptr && !idx->showFile((*it)))
			continue;

		if (!showHiddenFiles && (*it)->getHidden())
			continue;

		if (filterKidGame && !(*it)->getKidGame())
			continue;

		if (hiddenExts.size() > 0 && (*it)->getType() == GAME)
		{
			std::string extlow = Utils::String::toLower(Utils::FileSystem::getExtension((*it)->getFileName(), false));
			if (std::find(hiddenExts.cbegin(), hiddenExts.cend(), extlow) != hiddenExts.cend())
				continue;
		}

		if ((*it)->getType() == FOLDER && refactorUniqueGameFolders)
		{
			FolderData* pFolder = (FolderData*)(*it);
			auto fd = pFolder->findUniqueGameForFolder();
			if (fd != nullptr)
			{
				if (idx != nullptr && !idx->showFile(fd))
					continue;

				if (!showHiddenFiles && fd->getHidden())
					continue;

				if (filterKidGame && !fd->getKidGame())
					continue;

				ret.push_back(fd);

				continue;
			}
		}

		ret.push_back(*it);
	}

	unsigned int currentSortId = sys->getSortId();
	if (currentSortId >= FileSorts::getSortTypes().size())
		currentSortId = 0;

	const FileSorts::SortType& sort = FileSorts::getSortTypes().at(currentSortId);
	std::sort(ret.begin(), ret.end(), sort.comparisonFunction);

	if (!sort.ascending)
		std::reverse(ret.begin(), ret.end());

	return ret;
}

FileData* FolderData::findUniqueGameForFolder()
{
	auto games = getFilesRecursive(GAME);
	if (games.size() == 1)
	{
		auto it = games.cbegin();
		if ((*it)->getType() == GAME)
			return (*it);
	}

	return nullptr;
}

std::vector<FileData*> FolderData::getFlatGameList(bool displayedOnly, SystemData* system) const
{
	std::vector<FileData*> ret = getFilesRecursive(GAME, displayedOnly, system);

	unsigned int currentSortId = system->getSortId();
	if (currentSortId < 0 || currentSortId >= FileSorts::getSortTypes().size())
		currentSortId = 0;

	auto sort = FileSorts::getSortTypes().at(currentSortId);

	std::stable_sort(ret.begin(), ret.end(), sort.comparisonFunction);

	if (!sort.ascending)
		std::reverse(ret.begin(), ret.end());

	return ret;
}

std::vector<FileData*> FolderData::getFilesRecursive(unsigned int typeMask, bool displayedOnly, SystemData* system) const
{
	std::vector<FileData*> out;

	SystemData* pSystem = (system != nullptr ? system : mSystem);

	std::vector<std::string> hiddenExts;
	if (!pSystem->isGroupSystem() && !pSystem->isCollection())
		for (auto ext : Utils::String::split(Settings::getInstance()->getString(pSystem->getName() + ".HiddenExt"), ';'))
			hiddenExts.push_back("." + Utils::String::toLower(ext));

	bool showHiddenFiles = Settings::getInstance()->getBool("ShowHiddenFiles") && !UIModeController::getInstance()->isUIModeKiosk();
	bool filterKidGame = UIModeController::getInstance()->isUIModeKid();

	//FileFilterIndex* idx = (system != nullptr ? system : mSystem)->getIndex(false);
	FileFilterIndex* idx = pSystem->getIndex(false);

	for (auto it : mChildren)
	{
		if (it->getType() & typeMask)
		{
			if (!displayedOnly || idx == nullptr || !idx->isFiltered() || idx->showFile(it))
			{
				if (displayedOnly)
				{
					if (!showHiddenFiles && it->getHidden())
						continue;

					if (filterKidGame && it->getKidGame())
						continue;

					if (hiddenExts.size() > 0 && it->getType() == GAME)
					{
						std::string extlow = Utils::String::toLower(Utils::FileSystem::getExtension(it->getFileName()));
						if (std::find(hiddenExts.cbegin(), hiddenExts.cend(), extlow) != hiddenExts.cend())
							continue;
					}
				}

				out.push_back(it);
			}
		}

		if (it->getType() != FOLDER)
			continue;

		FolderData* folder = (FolderData*) it;
		if (folder->getChildren().size() > 0)
		{
			std::vector<FileData*> subchildren = folder->getFilesRecursive(typeMask, displayedOnly, system);
			out.insert(out.cend(), subchildren.cbegin(), subchildren.cend());
		}
	}

	return out;
}

void FolderData::addChild(FileData* file, bool assignParent)
{
	assert(file->getParent() == nullptr || !assignParent);

	mChildren.push_back(file);

	if (assignParent)
		file->setParent(this);
}

void FolderData::removeChild(FileData* file)
{
	assert(mType == FOLDER);
	assert(file->getParent() == this);

	// search from the end: children are almost always removed from the back (e.g. trimming "Last played"),
	// which turns trimming a big collection from O(n^2) into O(n) and speeds up start-up
	for (auto it = mChildren.end(); it != mChildren.begin(); )
	{
		--it;
		if (*it == file)
		{
			file->setParent(NULL);
			mChildren.erase(it);
			return;
		}
	}

	// File somehow wasn't in our children.
	assert(false);

}

FileData* FolderData::FindByPath(const std::string& path)
{
	std::vector<FileData*> children = getChildren();

	for (std::vector<FileData*>::const_iterator it = children.cbegin(); it != children.cend(); ++it)
	{
		if ((*it)->getPath() == path)
			return (*it);

		if ((*it)->getType() != FOLDER)
			continue;
		
		auto item = ((FolderData*)(*it))->FindByPath(path);
		if (item != nullptr)
			return item;
	}

	return nullptr;
}

void FolderData::createChildrenByFilenameMap(std::unordered_map<std::string, FileData*>& map)
{
	std::vector<FileData*> children = getChildren();

	for (std::vector<FileData*>::const_iterator it = children.cbegin(); it != children.cend(); ++it)
	{
		if ((*it)->getType() == FOLDER)
			((FolderData*)(*it))->createChildrenByFilenameMap(map);			
		else 
			map[(*it)->getKey()] = (*it);
	}	
}
