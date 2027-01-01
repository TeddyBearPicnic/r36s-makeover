#include <random>
#include <algorithm>
#include <cstring>
#include <vector>
#include <string>
#include "AudioManager.h"

#include "Log.h"
#include "Settings.h"
#include "Sound.h"
#include <SDL.h>
#include <time.h>
#include "utils/FileSystemUtil.h"
#include "utils/StringUtil.h"

#ifdef WIN32
#include <time.h>
#else
#include <unistd.h>
#endif

std::vector<std::shared_ptr<Sound>> AudioManager::sSoundVector;
std::shared_ptr<AudioManager> AudioManager::sInstance;

#if defined(__x86_64__)      // test rig: a shorter wait
static const unsigned int R36_IDLE_MS = getenv("R36S_IDLE_MS") ? atoi(getenv("R36S_IDLE_MS")) : 180000;
#else
static const unsigned int R36_IDLE_MS = 180000;
#endif

AudioManager::AudioManager() : mCurrentMusic(NULL), mInitialized(false), mMusicVolume(MIX_MAX_VOLUME), mVideoPlaying(false)
{	
	init();
}

AudioManager::~AudioManager()
{
	deinit();
}

std::shared_ptr<AudioManager> & AudioManager::getInstance()
{
	if (sInstance == nullptr)
		sInstance = std::shared_ptr<AudioManager>(new AudioManager);
	
	return sInstance;
}

bool AudioManager::isInitialized()
{
	if (sInstance == nullptr)
		return false;

	return sInstance->mInitialized;
}

void AudioManager::init()
{
	if (mInitialized)
		return;

	mRunningFromPlaylist = false;

	if (SDL_InitSubSystem(SDL_INIT_AUDIO) != 0)
	{
		LOG(LogError) << "Error initializing SDL audio!\n" << SDL_GetError();
		return;
	}

	//Open the audio device and pause
	if (Mix_OpenAudio(44100, MIX_DEFAULT_FORMAT, 2, 4096) < 0)
		LOG(LogError) << "MUSIC Error - Unable to open SDLMixer audio: " << SDL_GetError() << std::endl;
	else
	{
		mInitialized = true;
		LOG(LogInfo) << "SDL AUDIO Initialized";

		// Reload sounds
		for (unsigned int i = 0; i < sSoundVector.size(); i++)
			sSoundVector[i]->init();
	}
}

void AudioManager::deinit()
{
	if (!mInitialized)
		return;

	mInitialized = false;

	//stop all playback
	stop();
	stopMusic();

	// Stop playing all Sounds & reload them 
	for (unsigned int i = 0; i < sSoundVector.size(); i++)
		sSoundVector[i]->deinit();

	Mix_HookMusicFinished(nullptr);
	Mix_HaltMusic();

	//completely tear down SDL audio. else SDL hogs audio resources and emulators might fail to start...
	Mix_CloseAudio();
	SDL_QuitSubSystem(SDL_INIT_AUDIO);
}

void AudioManager::registerSound(std::shared_ptr<Sound> & sound)
{
	getInstance();
	sSoundVector.push_back(sound);
}

void AudioManager::unregisterSound(std::shared_ptr<Sound> & sound)
{
	getInstance();
	for (unsigned int i = 0; i < sSoundVector.size(); i++)
	{
		if (sSoundVector.at(i) == sound)
		{
			sSoundVector[i]->stop();
			sSoundVector.erase(sSoundVector.cbegin() + i);
			return;
		}
	}
	LOG(LogError) << "AudioManager Error - tried to unregister a sound that wasn't registered!";
}

void AudioManager::play()
{
	getInstance();
}

void AudioManager::stop()
{
	// Stop playing all Sounds
	for (unsigned int i = 0; i < sSoundVector.size(); i++)
		if (sSoundVector.at(i)->isPlaying())
			sSoundVector[i]->stop();
}

void AudioManager::findMusic(const std::string &path, std::vector<std::string>& all_matching_files) 
{
	if (!Utils::FileSystem::isDirectory(path))
		return;
	
	bool anySystem = !Settings::getInstance()->getBool("audio.persystem");

	auto dirContent = Utils::FileSystem::getDirContent(path);
	for (auto it = dirContent.cbegin(); it != dirContent.cend(); ++it) 
	{
		if (Utils::FileSystem::isDirectory(*it)) 
		{
			if (*it == "." || *it == "..")
				continue;

			if (anySystem || mSystemName == Utils::FileSystem::getFileName(*it))
				findMusic(*it, all_matching_files);
		}
		else 
		{
			std::string extension = Utils::String::toLower(Utils::FileSystem::getExtension(*it));
			if (extension == ".mp3" || extension == ".ogg")
				all_matching_files.push_back(*it);			
		}		
	}
}

void AudioManager::playRandomMusic(bool continueIfPlaying) 
{
	if (!mInitialized)
		return;

	// R36S: your own playlist plays through in a new shuffled order each time, every song once
	std::string own = r36Playlist();
	if (!own.empty())
	{
		if (mCurrentMusic != NULL && mR36Shuffling && continueIfPlaying) return;
		mR36Shuffling = true;
		r36PlayNext();
		if (mCurrentMusic != NULL) { mRunningFromPlaylist = true; return; }
	}
	mR36Shuffling = false;

	std::vector<std::string> musics;

	// check in Theme music directory
	if (!mCurrentThemeMusicDirectory.empty())
		findMusic(mCurrentThemeMusicDirectory, musics);

	// check in User music directory
	if (musics.empty() && !Settings::getInstance()->getString("UserMusicDirectory").empty())
		findMusic(Settings::getInstance()->getString("MusicDirectory"), musics);

	// check in System music directory
	if (musics.empty() && !Settings::getInstance()->getString("MusicDirectory").empty())
		findMusic(Settings::getInstance()->getString("MusicDirectory"), musics);

	// check in .emulationstation/music directory
	if (musics.empty())
		findMusic(Utils::FileSystem::getHomePath() + "/.emulationstation/music", musics);
			
	if (musics.empty()) 
		return;
	
#if defined(WIN32)
	srand(time(NULL) % getpid());
#else
	srand(time(NULL) % getpid() + getppid());
#endif

	int randomIndex = rand() % musics.size();
	// R36S: never play the same song twice in a row when there is a choice
	for (int tries = 0; tries < 8 && musics.size() > 1 && musics.at(randomIndex) == mR36LastPath; tries++)
		randomIndex = rand() % musics.size();

	// continue playing ?
	if (mCurrentMusic != NULL && continueIfPlaying) 
		return;

	playMusic(musics.at(randomIndex));
	mRunningFromPlaylist = true;
}

// Your songs: a folder called "My Playlist" on the card
std::string AudioManager::r36Playlist()
{
	for (std::string root : { getenv("R36S_ROOT") ? getenv("R36S_ROOT") : "/roms", "/roms2" })
	{
		if (!Utils::FileSystem::exists(root + "/tools/.r36s/music-choice.txt")) continue;
		std::string c = Utils::String::trim(Utils::FileSystem::readAllText(root + "/tools/.r36s/music-choice.txt"));
		while (!c.empty() && (c.back() == '\n' || c.back() == '\r' || c.back() == ' ')) c.pop_back();      // trim() leaves a line end
		return c == "My playlist" && Utils::FileSystem::isDirectory(root + "/My Playlist") ? root + "/My Playlist" : "";
	}
	return "";
}

void AudioManager::r36PlayNext()
{
	const std::string last = mR36LastPath;
	for (int tries = 0; tries < 40; tries++)      // a broken file is skipped
	{
		if (mR36Queue.empty())
		{
			findMusic(r36Playlist(), mR36Queue);
			mR36Queue.erase(std::remove_if(mR36Queue.begin(), mR36Queue.end(), [](const std::string& f) { return Utils::FileSystem::getFileName(f)[0] == '.'; }), mR36Queue.end());      // a Mac leaves "._song" files
			if (mR36Queue.empty()) break;
			std::random_device rd; std::mt19937 g(rd() ^ (unsigned int)time(NULL));
			std::shuffle(mR36Queue.begin(), mR36Queue.end(), g);
			if (mR36Queue.size() > 1 && mR36Queue.back() == last) std::swap(mR36Queue.front(), mR36Queue.back());
		}
		std::string next = mR36Queue.back(); mR36Queue.pop_back();
		playMusic(next);
		if (mCurrentMusic != NULL) return;
	}
}

void AudioManager::playMusic(std::string path)
{
	if (!mInitialized)
		return;

	// free the previous music
	stopMusic();
		
	// load a new music
	mCurrentMusic = Mix_LoadMUS(path.c_str());
	if (mCurrentMusic == NULL)
	{
		LOG(LogError) << Mix_GetError() << " for " << path;
		return;
	}

	// R36S: every song loops until something changes it (the menu-music files are built to loop with no gap).
	// It used to play once and then wait for the next one, but the menu sleeps when no button is pressed, so it went silent.
	if (Mix_FadeInMusic(mCurrentMusic, mR36Shuffling ? 1 : -1, 1000) == -1) 
	{
		stopMusic();
		return;
	}

	Mix_HookMusicFinished(AudioManager::onMusicFinished);
	mCurrentMusicPath = path;
	mCurrentSong = Utils::FileSystem::getStem(path);
	mR36LastPath = path;
	mR36IdleFaded = false;
	mR36NextPending = false;
	r36Input();   // coming back from a long game must not count as 3 idle minutes
}

void AudioManager::onMusicFinished() 
{
	if (sInstance != nullptr)
		sInstance->mR36NextPending = true;   // handled in update(), on the main thread
}

// "Now playing" pop-up, through the R36S notification inbox the menu already shows
void AudioManager::r36Announce(const std::string& song)
{
	if (song.empty() || Utils::FileSystem::exists("/roms/tools/.r36s/music-quiet")) return;
	FILE* f = fopen("/tmp/r36s-notify.txt", "a");
	if (f == NULL) return;
	fprintf(f, "Now playing  -  %s\n", song.c_str());
	fclose(f);
}

void AudioManager::stopMusic() 
{
	if (mCurrentMusic == NULL)
		return;
	
	Mix_HookMusicFinished(nullptr);
	Mix_HaltMusic();
	Mix_FreeMusic(mCurrentMusic);
	
	mCurrentMusicPath = "";
	mCurrentMusic = NULL;	
}

void AudioManager::themeChanged(const std::shared_ptr<ThemeData>& theme, bool force)
{
	if (!force && mSystemName == theme->getSystemThemeFolder())
		return;

	mSystemName = theme->getSystemThemeFolder();
	mCurrentThemeMusicDirectory = "";

	if (!Settings::getInstance()->getBool("audio.bgmusic"))
		return;
	
	const ThemeData::ThemeElement* elem = theme->getElement("system", "directory", "sound");

	if (Settings::getInstance()->getBool("audio.thememusics"))
	{
		if (elem && elem->has("path"))
			mCurrentThemeMusicDirectory = elem->get<std::string>("path");

		std::string bgSound;

		elem = theme->getElement("system", "bgsound", "sound");
		if (elem && elem->has("path") && Utils::FileSystem::exists(elem->get<std::string>("path")))
		{
			bgSound = Utils::FileSystem::getCanonicalPath(elem->get<std::string>("path"));
			if (bgSound == mCurrentMusicPath)
				return;
		}

		// Found a music for the system
		if (!bgSound.empty())
		{
			mRunningFromPlaylist = false;
			mR36Shuffling = false;
			playMusic(bgSound);
			return;
		}
	}


	mSystemName = theme->getSystemThemeFolder();
	if (!mRunningFromPlaylist || Settings::getInstance()->getBool("audio.persystem"))
		playRandomMusic(false);	
}

void AudioManager::setVideoPlaying(bool state)
{
	if (sInstance == nullptr || !sInstance->mInitialized || !Settings::getInstance()->getBool("audio.bgmusic"))
		return;
	
	if (state && !Settings::getInstance()->getBool("VideoLowersMusic"))
		return;

	sInstance->mVideoPlaying = state;
}

void AudioManager::update(int deltaTime)
{
	if (sInstance == nullptr || !sInstance->mInitialized || !Settings::getInstance()->getBool("audio.bgmusic"))
		return;

	r36Idle();
	if (sInstance->mR36IdleFaded && SDL_GetTicks() - sR36LastInput < R36_IDLE_MS)
	{
		// a button was pressed: bring the music back (another song when there is a choice)
		sInstance->mR36IdleFaded = false;
		sInstance->mR36NextPending = false;
		sInstance->playRandomMusic(false);
		return;
	}

	float deltaVol = deltaTime / 8.0f;

	#define MINVOL 5

	if (sInstance->mVideoPlaying && sInstance->mMusicVolume > MINVOL)
	{		
		sInstance->mMusicVolume -= deltaVol;
		if (sInstance->mMusicVolume < MINVOL)
			sInstance->mMusicVolume = MINVOL;

		Mix_VolumeMusic((int) sInstance->mMusicVolume);
	}
	else if (!sInstance->mVideoPlaying && sInstance->mMusicVolume < MIX_MAX_VOLUME)
	{
		sInstance->mMusicVolume += deltaVol;
		if (sInstance->mMusicVolume > MIX_MAX_VOLUME)
			sInstance->mMusicVolume = MIX_MAX_VOLUME;

		Mix_VolumeMusic((int)sInstance->mMusicVolume);
	}
}

// ---- R36S: the music fades away after 3 minutes without a button, and comes back with the next press
unsigned int AudioManager::sR36LastInput = 0;

void AudioManager::r36Input()
{
	sR36LastInput = SDL_GetTicks();
}

void AudioManager::r36Idle()
{
	if (sInstance == nullptr || !sInstance->mInitialized || sInstance->mR36IdleFaded || sInstance->mCurrentMusic == NULL)
		return;
	if (SDL_GetTicks() - sR36LastInput < R36_IDLE_MS)
	{
		if (sInstance->mR36NextPending) { sInstance->mR36NextPending = false; unsigned int keep = sR36LastInput; sInstance->playRandomMusic(false); sR36LastInput = keep; }      // the next song of your playlist, also while the menu sleeps
		return;
	}
	sInstance->mR36IdleFaded = true;
	Mix_FadeOutMusic(6000);   // runs in the sound thread, so it finishes even while the menu sleeps
}

// how long the menu may sleep before r36Idle() is needed (-1 = as long as it likes)
int AudioManager::r36WaitMs()
{
	if (sInstance == nullptr || !sInstance->mInitialized || sInstance->mR36IdleFaded || sInstance->mCurrentMusic == NULL)
		return -1;
	unsigned int gone = SDL_GetTicks() - sR36LastInput;
	int wait = gone >= R36_IDLE_MS ? 1 : (int)(R36_IDLE_MS - gone) + 1;
	return sInstance->mR36Shuffling ? std::min(wait, 1000) : wait;      // a playlist song may end while the menu sleeps
}

void AudioManager::r36Preview(const std::string& path)
{
	if (!Utils::FileSystem::exists(path))
		return;
	stopMusic();
	mR36Shuffling = false;
	playMusic(path);
	mRunningFromPlaylist = true;
}
