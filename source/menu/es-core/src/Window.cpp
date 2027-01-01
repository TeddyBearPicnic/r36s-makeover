#include "resources/ResourceManager.h"
#include "components/NinePatchComponent.h"
#include "utils/StringUtil.h"
#include "utils/FileSystemUtil.h"
#include <cmath>
#include <ctime>
#include <memory>
#include <SDL_timer.h>
#include "utils/FileSystemUtil.h"
#include "utils/StringUtil.h"
#include <string>
#include "Window.h"

#include "components/HelpComponent.h"
#include "components/ImageComponent.h"
#include "components/TextComponent.h"
#include "resources/Font.h"
#include "resources/TextureResource.h"
#include "InputManager.h"
#include "Log.h"
#include "Scripting.h"
#include <algorithm>
#include <iomanip>
#include <SDL_events.h>
#include "guis/GuiInfoPopup.h"
#include "components/AsyncNotificationComponent.h"
#include "components/ControllerActivityComponent.h"
#include "components/BatteryIndicatorComponent.h"
#include "guis/GuiMsgBox.h"
#include "AudioManager.h"
#include "components/VolumeInfoComponent.h"
#include "components/BrightnessInfoComponent.h"

Window::Window() : mNormalizeNextUpdate(false), mFrameTimeElapsed(0), mFrameCountElapsed(0), mAverageDeltaTime(10),
  mAllowSleep(true), mSleeping(false), mTimeSinceLastInput(0), mScreenSaver(NULL), mRenderScreenSaver(false), mInfoPopup(NULL), mClockElapsed(0),
  mIgnoreKeys(false)// batocera
{	
	mHelp = new HelpComponent(this);
	mBackgroundOverlay = new ImageComponent(this);	

	mSplash = NULL;	
}

Window::~Window()
{
	for (auto extra : mScreenExtras)
		delete extra;

	delete mBackgroundOverlay;

	// delete all our GUIs
	while(peekGui())
		delete peekGui();

	delete mHelp;
}

void Window::pushGui(GuiComponent* gui)
{
	if (mGuiStack.size() > 0)
	{
		auto& top = mGuiStack.back();
		top->topWindow(false);
	}
	mGuiStack.push_back(gui);
	gui->updateHelpPrompts();
}

void Window::removeGui(GuiComponent* gui)
{
	for(auto i = mGuiStack.cbegin(); i != mGuiStack.cend(); i++)
	{
		if(*i == gui)
		{
			i = mGuiStack.erase(i);

			if(i == mGuiStack.cend() && mGuiStack.size()) // we just popped the stack and the stack is not empty
			{
				mGuiStack.back()->updateHelpPrompts();
				mGuiStack.back()->topWindow(true);
			}

			return;
		}
	}
}

GuiComponent* Window::peekGui()
{
	if(mGuiStack.size() == 0)
		return NULL;

	return mGuiStack.back();
}

bool Window::init(bool initRenderer, bool initInputManager)
{
	LOG(LogInfo) << "Window::init";
	
	if (initRenderer)
	{
		if (!Renderer::init())
		{
			LOG(LogError) << "Renderer failed to initialize!";
			return false;
		}

		InputManager::getInstance()->init();
	}
	else
		Renderer::activateWindow();
		
	ResourceManager::getInstance()->reloadAll();

	//keep a reference to the default fonts, so they don't keep getting destroyed/recreated
	if(mDefaultFonts.empty())
	{
		mDefaultFonts.push_back(Font::get(FONT_SIZE_SMALL));
		mDefaultFonts.push_back(Font::get(FONT_SIZE_MEDIUM));
		mDefaultFonts.push_back(Font::get(FONT_SIZE_LARGE));
	}

	mBackgroundOverlay->setImage(":/scroll_gradient.png");
	mBackgroundOverlay->setResize((float)Renderer::getScreenWidth(), (float)Renderer::getScreenHeight());

	if (mClock == nullptr)
	{
		mClock = std::make_shared<TextComponent>(this);
		mClock->setFont(Font::get(FONT_SIZE_SMALL));
		mClock->setHorizontalAlignment(ALIGN_RIGHT);
		mClock->setVerticalAlignment(ALIGN_TOP);
		mClock->setPosition(Renderer::getScreenWidth()*0.94, Renderer::getScreenHeight()*0.9965 - Font::get(FONT_SIZE_SMALL)->getHeight());
		mClock->setSize(Renderer::getScreenWidth()*0.05, 0);
		mClock->setColor(0x777777FF);
	}

	if (Settings::getInstance()->getBool("VolumePopup") && (mVolumeInfo == nullptr))
		mVolumeInfo = std::make_shared<VolumeInfoComponent>(this);

	if (mBatteryIndicator == nullptr)
		mBatteryIndicator = std::make_shared<BatteryIndicatorComponent>(this);

	if (Settings::getInstance()->getBool("BrightnessPopup") && (mBrightnessInfo == nullptr))
		mBrightnessInfo = std::make_shared<BrightnessInfoComponent>(this);


	// update our help because font sizes probably changed
	if (peekGui())
		peekGui()->updateHelpPrompts();
	
	return true;
}

void Window::reactivateGui()
{
	for (auto extra : mScreenExtras)
		extra->onShow();

	for (auto i = mGuiStack.cbegin(); i != mGuiStack.cend(); i++)
		(*i)->onShow();

	if (peekGui())
		peekGui()->updateHelpPrompts();
}

void Window::deinit(bool deinitRenderer)
{
	for (auto extra : mScreenExtras)
		extra->onHide();

	// Hide all GUI elements on uninitialisation - this disable
	for(auto i = mGuiStack.cbegin(); i != mGuiStack.cend(); i++)
		(*i)->onHide();

	if (deinitRenderer)
		InputManager::getInstance()->deinit();

	TextureResource::resetCache();

	ResourceManager::getInstance()->unloadAll();

	if (deinitRenderer)
		Renderer::deinit();
}

void Window::textInput(const char* text)
{
	if(peekGui())
		peekGui()->textInput(text);
}

void Window::input(InputConfig* config, Input input)
{
	// R36S: the small Fn button (number 16) works like the menu's own "system_hk" button
	if (config->isMappedTo("system_hk", input) || (input.type == TYPE_BUTTON && input.id == 16))
	{
		if (input.value != 0)
			mIgnoreKeys = true;
		else
			mIgnoreKeys = false;
	}

	if (mIgnoreKeys)
	{
		if (input.value != 0 && r36Shortcut)
			for (auto b : { "a", "y" })
				if (config->isMappedTo(b, input))
				{
					AudioManager::r36Input();
					mTimeSinceLastInput = 0;
					if (mSleeping) { cancelScreenSaver(); mSleeping = false; onWake(); return; }
					if (cancelScreenSaver()) return;
					r36Shortcut(b);
					return;
				}
		return;
	}

	AudioManager::r36Input();

	if (mScreenSaver) {
		if (mScreenSaver->isScreenSaverActive() && Settings::getInstance()->getBool("ScreenSaverControls") &&
			((Settings::getInstance()->getString("ScreenSaverBehavior") == "slideshow") || 			
			(Settings::getInstance()->getString("ScreenSaverBehavior") == "random video")))
		{
			if(mScreenSaver->getCurrentGame() != NULL && (config->isMappedLike("right", input) || config->isMappedTo("start", input) || config->isMappedTo("select", input)))
			{
				if(config->isMappedLike("right", input) || config->isMappedTo("select", input))
				{
					if (input.value != 0) // handle screensaver control
						mScreenSaver->nextVideo();
					
					return;
				}
				else if(config->isMappedTo("start", input) && input.value != 0)
				{
					// launch game!
					cancelScreenSaver();
					mScreenSaver->launchGame();
					// to force handling the wake up process
					mSleeping = true;
				}
			}
		}
	}

	if(mSleeping)
	{
		// wake up
		mTimeSinceLastInput = 0;
		cancelScreenSaver();
		mSleeping = false;
		onWake();
		return;
	}

	mTimeSinceLastInput = 0;
	if (cancelScreenSaver())
		return;

	if(config->getDeviceId() == DEVICE_KEYBOARD && input.value && input.id == SDLK_g && SDL_GetModState() & KMOD_LCTRL/* && Settings::getInstance()->getBool("Debug")*/)
	{
		// toggle debug grid with Ctrl-G
		Settings::getInstance()->setBool("DebugGrid", !Settings::getInstance()->getBool("DebugGrid"));
	}
	else if(config->getDeviceId() == DEVICE_KEYBOARD && input.value && input.id == SDLK_t && SDL_GetModState() & KMOD_LCTRL/* && Settings::getInstance()->getBool("Debug")*/)
	{
		// toggle TextComponent debug view with Ctrl-T
		Settings::getInstance()->setBool("DebugText", !Settings::getInstance()->getBool("DebugText"));
	}
	else if(config->getDeviceId() == DEVICE_KEYBOARD && input.value && input.id == SDLK_i && SDL_GetModState() & KMOD_LCTRL/* && Settings::getInstance()->getBool("Debug")*/)
	{
		// toggle TextComponent debug view with Ctrl-I
		Settings::getInstance()->setBool("DebugImage", !Settings::getInstance()->getBool("DebugImage"));
	}
	else
	{
		if (peekGui())
		{
			this->peekGui()->input(config, input); // this is where the majority of inputs will be consumed: the GuiComponent Stack
		}
	}
}

void Window::update(int deltaTime)
{	
	processPostedFunctions();
	r36Inbox(deltaTime);
	processNotificationMessages();

	if(mNormalizeNextUpdate)
	{
		mNormalizeNextUpdate = false;
		if(deltaTime > mAverageDeltaTime)
			deltaTime = mAverageDeltaTime;
	}

	if (Settings::getInstance()->getBool("VolumePopup") && mVolumeInfo)
		mVolumeInfo->update(deltaTime);

	if (Settings::getInstance()->getBool("BrightnessPopup") && mBrightnessInfo)
		mBrightnessInfo->update(deltaTime);

	mFrameTimeElapsed += deltaTime;
	mFrameCountElapsed++;
	if(mFrameTimeElapsed > 500)
	{
		mAverageDeltaTime = mFrameTimeElapsed / mFrameCountElapsed;

		if(Settings::getInstance()->getBool("DrawFramerate"))
		{
			std::stringstream ss;

			// fps
			ss << std::fixed << std::setprecision(1) << (1000.0f * (float)mFrameCountElapsed / (float)mFrameTimeElapsed) << "fps, ";
			ss << std::fixed << std::setprecision(2) << ((float)mFrameTimeElapsed / (float)mFrameCountElapsed) << "ms";

			// vram
			float textureVramUsageMb = TextureResource::getTotalMemUsage() / 1000.0f / 1000.0f;
			float textureTotalUsageMb = TextureResource::getTotalTextureSize() / 1000.0f / 1000.0f;
			float fontVramUsageMb = Font::getTotalMemUsage() / 1000.0f / 1000.0f;

			ss << "\nFont VRAM: " << fontVramUsageMb << " Tex VRAM: " << textureVramUsageMb <<
				  " Tex Max: " << textureTotalUsageMb;
			mFrameDataText = std::unique_ptr<TextCache>(mDefaultFonts.at(1)->buildTextCache(ss.str(), 50.f, 50.f, 0xFF00FFFF));
		}

		mFrameTimeElapsed = 0;
		mFrameCountElapsed = 0;
	}

	/* draw the clock */ // batocera
	if (Settings::getInstance()->getBool("DrawClock") && mClock) 
	{
		mClockElapsed -= deltaTime;
		if (mClockElapsed <= 0)
		{
			time_t     clockNow = time(0);
			struct tm  clockTstruct = *localtime(&clockNow);

			if (clockTstruct.tm_year > 100) 
			{ 
				// Display the clock only if year is more than 1900+100 ; rpi have no internal clock and out of the networks, the date time information has no value
				// Visit http://en.cppreference.com/w/cpp/chrono/c/strftime for more information about date/time format
				
				char       clockBuf[32];

#if WIN32
				std::string oldLocale = setlocale(LC_TIME, nullptr);
				setlocale(LC_TIME, "");

				char       ampm[32];
				strftime(ampm, sizeof(ampm), "%p", &clockTstruct);

				if (!std::string(&ampm[0]).empty())
					strftime(clockBuf, sizeof(clockBuf), "%I:%M %p", &clockTstruct);
				else
#endif

				if (Settings::getInstance()->getBool("ClockMode12"))
					strftime(clockBuf, sizeof(clockBuf), "%I:%M %p", &clockTstruct);
				else
					strftime(clockBuf, sizeof(clockBuf), "%H:%M", &clockTstruct);

#if WIN32
				setlocale(LC_TIME, oldLocale.c_str());
#endif

				mClock->setText(clockBuf);
			}

			mClockElapsed = 1000; // next update in 1000ms
		}
	}
	
	if(deltaTime < 5000)
	{
	  mTimeSinceLastInput += deltaTime;
	}
	else
	{
	  mTimeSinceLastInput = 0;
	}

	if(peekGui())
		peekGui()->update(deltaTime);

	// Update the screensaver
	if (mScreenSaver)
		mScreenSaver->update(deltaTime);

	if (mBatteryIndicator)
		mBatteryIndicator->update(deltaTime);
		
	AudioManager::update(deltaTime);
}

void Window::render()
{
	Transform4x4f transform = Transform4x4f::Identity();

	mRenderedHelpPrompts = false;

	// draw only bottom and top of GuiStack (if they are different)
	if(mGuiStack.size())
	{
		auto& bottom = mGuiStack.front();
		auto& top = mGuiStack.back();

		bottom->render(transform);
		if(bottom != top)
		{
			if (top->isKindOf<GuiMsgBox>() && mGuiStack.size() > 2)
			{
				auto& middle = mGuiStack.at(mGuiStack.size() - 2);
				if (middle != bottom)
					middle->render(transform);
			}

			mBackgroundOverlay->render(transform);
			top->render(transform);
		}
	}

	
	// GPI skip
	if (mGuiStack.size() < 2 || !Renderer::isSmallScreen())
		if(!mRenderedHelpPrompts)
			mHelp->render(transform);

	if(Settings::getInstance()->getBool("DrawFramerate") && mFrameDataText)
	{
		Renderer::setMatrix(Transform4x4f::Identity());
		mDefaultFonts.at(1)->renderTextCache(mFrameDataText.get());
	}


        // clock // batocera
	if (Settings::getInstance()->getBool("DrawClock") && mClock && (mGuiStack.size() < 2 || !Renderer::isSmallScreen()))
	{
		mClock->render(transform);
	//	Renderer::setMatrix(Transform4x4f::Identity());
		/*
		if (mClockFont == nullptr)
			mClockFont = mDefaultFonts.at(0);

		mClockFont->renderTextCache(mClockText.get());*/
	}

	if (mBatteryIndicator != nullptr && (mGuiStack.size() < 2 || !Renderer::isSmallScreen()))
		mBatteryIndicator->render(transform);

	// pads // batocera
	Renderer::setMatrix(Transform4x4f::Identity());

	unsigned int screensaverTime = (unsigned int)Settings::getInstance()->getInt("ScreenSaverTime");
	if(mTimeSinceLastInput >= screensaverTime && screensaverTime != 0)
		startScreenSaver();

	if(!mRenderScreenSaver && mInfoPopup)
		mInfoPopup->render(transform);

	renderRegisteredNotificationComponents(transform);
	

	// Always call the screensaver render function regardless of whether the screensaver is active
	// or not because it may perform a fade on transition
	renderScreenSaver();
	
	for (auto extra : mScreenExtras)
		extra->render(transform);

	if (mVolumeInfo)
		mVolumeInfo->render(transform);

	if (mBrightnessInfo)
		mBrightnessInfo->render(transform);

	if(mTimeSinceLastInput >= screensaverTime && screensaverTime != 0)
	{
		if (!isProcessing() && mAllowSleep && (!mScreenSaver || mScreenSaver->allowSleep()))
		{
			// go to sleep
			if (mSleeping == false) {
				mSleeping = true;
				onSleep();
			}
		}
	}
}

void Window::normalizeNextUpdate()
{
	mNormalizeNextUpdate = true;
}

bool Window::getAllowSleep()
{
	return mAllowSleep;
}

void Window::setAllowSleep(bool sleep)
{
	mAllowSleep = sleep;
}

void Window::endRenderLoadingScreen()
{
	mSplash = NULL;
	mCustomSplash = "";
}

// ------------------------------------------------------------------ R36S loading screen
// Same colours as the start-up film of each theme, so the film flows into the menu without a jump.
struct R36Look { const char* theme; unsigned int top, mid, bottom, accent; };
static const R36Look& r36Look()
{
	static const R36Look looks[] = {
		{ "Lumen", 0x0A0C1AFF, 0x151936FF, 0x0A0C1AFF, 0x8B7BFFFF }, { "Cozy", 0x2B2638FF, 0x332D44FF, 0x2B2638FF, 0xF5A45BFF }, { "Whiskers", 0x0F1130FF, 0x1C1A40FF, 0x2C2242FF, 0xF6C95CFF },
		{ "Folio", 0x141416FF, 0x1B1B1EFF, 0x0E0E10FF, 0xF2F2F2FF }, { "Noir", 0x0B0B0BFF, 0x202020FF, 0x0B0B0BFF, 0xE5323BFF }, { "Aeolus", 0x17244FFF, 0x2A4A86FF, 0xD9946CFF, 0x62C3EBFF },
		{ "", 0x0C0E16FF, 0x181C2AFF, 0x0C0E16FF, 0x7CA7FFFF } };
	const std::string t = Settings::getInstance()->getString("ThemeSet");
	for (auto& l : looks) if (t == l.theme) return l;
	return looks[sizeof(looks) / sizeof(looks[0]) - 1];
}

static void r36Background(const R36Look& l, float o, float time)
{
	const float W = Renderer::getScreenWidth(), H = Renderer::getScreenHeight(); const unsigned int a = (unsigned int)(255 * o);
	auto c = [a](unsigned int v) { return (v & 0xFFFFFF00) | a; };
	Renderer::drawRect(0.0f, 0.0f, W, H * 0.55f, c(l.top), c(l.mid), true);
	Renderer::drawRect(0.0f, H * 0.55f, W, H * 0.45f + 1, c(l.mid), c(l.bottom), true);
	// little pixels drifting up, each at its own pace
	for (int i = 0; i < 26; i++)
	{
		const float sp = 0.018f + (i * 37 % 17) * 0.0022f, ph = (i * 61 % 100) / 100.0f; float y = ph - time * sp; y -= std::floor(y);
		const float x = (i * 83 % 101) / 101.0f + 0.012f * std::sin(time * 0.7f + i), sz = 2.0f + (i % 3) * 2.0f * H / 480.0f;
		const float fade = std::sin(y * 3.14159f) * (0.10f + 0.10f * (i % 4) / 3.0f);
		Renderer::drawRect(std::floor(x * W), std::floor(y * H), sz, sz, (l.accent & 0xFFFFFF00) | (unsigned int)(255 * fade * o));
	}
}

static void r36Bar(Window* w, float x, float y, float width, float h, unsigned int color)
{
	if (width < h) width = h;
	NinePatchComponent p(w); p.setImagePath(":/r36s/round5.png"); p.setCornerSize(5, 5); p.setPosition(std::floor(x), std::floor(y)); p.setSize(std::floor(width), std::floor(h));
	p.setCenterColor(color); p.setEdgeColor(color); p.render(Transform4x4f::Identity());
}

static void r36Text(const std::shared_ptr<Font>& f, const std::string& s, float cx, float y, unsigned int color)
{
	std::unique_ptr<TextCache> c(f->buildTextCache(s, Vector2f(0, 0), color, 0.0f, ALIGN_LEFT, 1.0f));
	Transform4x4f t = Transform4x4f::Identity(); t.translate(Vector3f(std::floor(cx - c->metrics.size.x() / 2), std::floor(y), 0)); Renderer::setMatrix(t); f->renderTextCache(c.get());
}

static std::string r36FirstLine(const std::string& path)
{
	if (!Utils::FileSystem::exists(path)) return "";
	std::string s = Utils::FileSystem::readAllText(path); return Utils::String::trim(s.substr(0, s.find('\n')));
}

void Window::renderLoadingScreen(std::string text, float percent, unsigned char opacity)
{
	static const Uint32 t0 = SDL_GetTicks(); static float shown = 0; static Uint32 last = SDL_GetTicks();
	static const char* tips[] = { "Press SELECT on a game for cheats, twists and more", "START opens My R36S: score attack, boss rush, mixtapes", "Too blurry? Try My R36S > Clear picture", "Stuck on a boss? Moments lets you practise it in slow motion",
		"Every save has a picture in My R36S > Moments", "Want a surprise? Spin picks a game and a twist", "Two players, one R36S: try Pass the pad", "Options > Menu music has 18 songs to choose from" };
	static const int tip = (int)(time(NULL) / 60 % (sizeof(tips) / sizeof(tips[0])));
	static const std::string name = r36FirstLine("/roms/tools/your-name.txt").substr(0, 20);

	if (mSplash == NULL)
		mSplash = TextureResource::get(":/splash.svg", false, true, false, false);

	const R36Look& look = r36Look(); const Uint32 now = SDL_GetTicks(); const float sec = (now - t0) / 1000.0f, W = Renderer::getScreenWidth(), H = Renderer::getScreenHeight(), o = opacity / 255.0f, in = Math::min(1.0f, sec / 0.35f);
	const float dt = Math::min(0.1f, (now - last) / 1000.0f); last = now;
	if (percent >= 0) shown += (Math::max(shown, percent) - shown) * (1 - std::exp(-dt * 7.0f));

	Transform4x4f id = Transform4x4f::Identity(); Renderer::setMatrix(id);
	auto big = Font::get((int)(H * 0.040f)), small = Font::get((int)(H * 0.028f));
	auto alpha = [o](unsigned int c, float a) { return (c & 0xFFFFFF00) | (unsigned int)(255 * a * o); };
	const std::string hello = name.empty() ? std::string("Getting your games ready") : "Welcome back, " + name;

	// the same picture the start-up film ends on, so there is no jump: just the bar appears
	static const bool haveBoot = Utils::FileSystem::exists(ResourceManager::getInstance()->getResourcePath(":/r36s-boot.jpg"));
	static std::shared_ptr<TextureResource> boot = haveBoot ? TextureResource::get(":/r36s-boot.jpg", false, true, false, false) : nullptr;
	float bw = W * 0.46f, bh = Math::max(10.0f, H * 0.0125f), bx = (W - bw) / 2, by = H * 0.775f;
	if (boot != nullptr)
	{
		ImageComponent pic(this, true); pic.setResize(W, H); pic.setImage(boot); pic.setPosition(0, 0); pic.setOpacity((unsigned char)(255 * o)); pic.render(id);
		Renderer::setMatrix(id);
		Renderer::drawRect(0.0f, H * 0.80f, W, H * 0.20f + 1, 0x00000000, 0x00000000 | (unsigned int)(150 * o * in), true);
		bw = W * 0.40f; bh = Math::max(6.0f, H * 0.0125f); bx = (W - bw) / 2; by = H * 0.905f;
		const std::string line = sec < 2.2f ? hello : std::string(tips[tip]); const float f = sec < 2.2f ? in : Math::min(1.0f, (sec - 2.2f) / 0.4f);
		r36Text(small, line, W / 2, H * 0.930f, alpha(0xFFFFFF00, 0.86f * f));
	}
	else
	{
		r36Background(look, o, sec);
		ImageComponent splash(this, true);
		splash.setMaxSize(W * 0.44f, H * 0.40f); splash.setImage(mSplash != NULL ? mSplash : TextureResource::get(":/splash.svg", false, true, false, false));
		splash.setOrigin(0.5f, 0.5f); splash.setPosition(W / 2, H * 0.40f + 3.0f * std::sin(sec * 1.8f)); splash.setOpacity((unsigned char)(255 * o * in)); splash.render(id);
		r36Text(big, hello, W / 2, H * 0.690f, alpha(0xFFFFFF00, 0.92f * in));
		r36Text(small, tips[tip], W / 2, H * 0.905f, alpha(0xFFFFFF00, 0.6f * in));
	}
	r36Bar(this, bx, by, bw, bh, alpha(0xFFFFFF00, 0.22f * in));
	if (percent >= 0) r36Bar(this, bx, by, bw * Math::min(1.0f, shown), bh, alpha(look.accent, in));
	else { const float p = 0.5f + 0.5f * std::sin(sec * 3.0f); r36Bar(this, bx + bw * 0.72f * p, by, bw * 0.28f, bh, alpha(look.accent, in)); }

	Renderer::swapBuffers();
}

static bool sGameArt = false;
void Window::loadCustomImageLoadingScreen(std::string imagePath, std::string customText)
{
	if (!Utils::FileSystem::exists(imagePath))
	{
		endRenderLoadingScreen(); mCustomSplash = customText; sGameArt = false;      // no picture: the theme's logo and the name
		return;
	}
	sGameArt = true;

	if (mSplash != NULL)
		endRenderLoadingScreen();

	mSplash = TextureResource::get(imagePath, false, false, true, false, false, MaxSizeInfo(Renderer::getScreenWidth() * 0.60f, Renderer::getScreenHeight() * 0.60f));
	mCustomSplash = customText;
	
	std::shared_ptr<ResourceManager>& rm = ResourceManager::getInstance();
	rm->removeReloadable(mSplash);
}

void Window::renderGameLoadingScreen(float opacity, bool swapBuffers)
{
	static float phase = 0; phase += 0.016f;
	if (mSplash == NULL)
		mSplash = TextureResource::get(":/splash.svg", false, true, false, false);

	const R36Look& look = r36Look(); const float W = Renderer::getScreenWidth(), H = Renderer::getScreenHeight();
	Transform4x4f id = Transform4x4f::Identity(); Renderer::setMatrix(id);
	r36Background(look, opacity, phase);
	ImageComponent splash(this, true);
	splash.setMaxSize(W * 0.62f, H * 0.56f); splash.setImage(mSplash != NULL ? mSplash : TextureResource::get(":/splash.svg", false, true, false, false)); splash.setOrigin(0.5f, 0.5f); splash.setPosition(W / 2, H * 0.40f);
	if (sGameArt && !mCustomSplash.empty())
	{
		// a soft card behind the box art
		const float cw = splash.getSize().x() + 28, ch = splash.getSize().y() + 28; NinePatchComponent p(this); p.setImagePath(":/r36s/round16.png"); p.setCornerSize(16, 16);
		p.setPosition(std::floor((W - cw) / 2), std::floor(H * 0.40f - ch / 2)); p.setSize(std::floor(cw), std::floor(ch)); const unsigned int c = 0xFFFFFF00 | (unsigned int)(26 * opacity); p.setCenterColor(c); p.setEdgeColor(c); p.render(id);
	}
	splash.setOpacity((unsigned char)(opacity * 255)); splash.render(id);

	auto big = Font::get((int)(H * 0.052f)), small = Font::get((int)(H * 0.030f)); big->reload(); small->reload();
	std::string t = mCustomSplash.empty() ? _("Loading...") : mCustomSplash;
	if (big->sizeText(t).x() > W * 0.9f) { while (t.size() > 4 && big->sizeText(t + "...").x() > W * 0.9f) t.pop_back(); while (!t.empty() && ((t.back() & 0xC0) == 0x80 || (t.back() & 0x80))) t.pop_back(); t += "..."; }
	r36Text(big, t, W / 2, H * 0.755f, 0xFFFFFF00 | (unsigned int)(opacity * 240));
	if (!mCustomSplash.empty())
	{
		r36Text(small, "Starting", W / 2, H * 0.835f, 0xFFFFFF00 | (unsigned int)(opacity * 140));
		for (int i = 0; i < 3; i++) r36Bar(this, W / 2 + (i - 1) * 20 - 5, H * 0.905f, 10, 10, (look.accent & 0xFFFFFF00) | (unsigned int)(255 * opacity * (0.35f + 0.65f * (i + 1) / 3.0f)));
	}

	if (swapBuffers)
		Renderer::swapBuffers();
}


void Window::renderHelpPromptsEarly()
{
	mHelp->render(Transform4x4f::Identity());
	mRenderedHelpPrompts = true;
}

void Window::setHelpPrompts(const std::vector<HelpPrompt>& prompts, const HelpStyle& style)
{
	// Keep a temporary reference to the previous grid.
	// It avoids unloading/reloading images if they are the same, and avoids flickerings
	auto oldGrid = mHelp->getGrid();

	mHelp->clearPrompts();
	mHelp->setStyle(style);
	
	mClockElapsed = -1;

	std::vector<HelpPrompt> addPrompts;

	std::map<std::string, bool> inputSeenMap;
	std::map<std::string, int> mappedToSeenMap;
	for(auto it = prompts.cbegin(); it != prompts.cend(); it++)
	{
		// only add it if the same icon hasn't already been added
		if(inputSeenMap.emplace(it->first, true).second)
		{
			// this symbol hasn't been seen yet, what about the action name?
			auto mappedTo = mappedToSeenMap.find(it->second);
			if(mappedTo != mappedToSeenMap.cend())
			{
				// yes, it has!

				// can we combine? (dpad only)
				if((it->first == "up/down" && addPrompts.at(mappedTo->second).first != "left/right") ||
					(it->first == "left/right" && addPrompts.at(mappedTo->second).first != "up/down"))
				{
					// yes!
					addPrompts.at(mappedTo->second).first = "up/down/left/right";
					// don't need to add this to addPrompts since we just merged
				}else{
					// no, we can't combine!
					addPrompts.push_back(*it);
				}
			}else{
				// no, it hasn't!
				mappedToSeenMap.emplace(it->second, (int)addPrompts.size());
				addPrompts.push_back(*it);
			}
		}
	}

	// sort prompts so it goes [dpad_all] [dpad_u/d] [dpad_l/r] [a/b/x/y/l/r] [start/select]
	std::sort(addPrompts.begin(), addPrompts.end(), [](const HelpPrompt& a, const HelpPrompt& b) -> bool {

		static const char* map[] = {
			"up/down/left/right",
			"up/down",
			"left/right",
			"a", "b", "x", "y", "l", "r",
			"start", "select",
			NULL
		};

		int i = 0;
		int aVal = 0;
		int bVal = 0;
		while(map[i] != NULL)
		{
			if(a.first == map[i])
				aVal = i;
			if(b.first == map[i])
				bVal = i;
			i++;
		}

		return aVal > bVal;
	});

	mHelp->setPrompts(addPrompts);
}


void Window::onSleep()
{
	Scripting::fireEvent("sleep");
}

void Window::onWake()
{
	Scripting::fireEvent("wake");
}

bool Window::isProcessing()
{
	return count_if(mGuiStack.cbegin(), mGuiStack.cend(), [](GuiComponent* c) { return c->isProcessing(); }) > 0;
}

void Window::startScreenSaver()
{
	if (mScreenSaver && !mRenderScreenSaver)
	{
		for (auto extra : mScreenExtras)
			extra->onScreenSaverActivate();

		// Tell the GUI components the screensaver is starting
		for(auto i = mGuiStack.cbegin(); i != mGuiStack.cend(); i++)
			(*i)->onScreenSaverActivate();

		mScreenSaver->startScreenSaver();
		mRenderScreenSaver = true;
	}
}

bool Window::cancelScreenSaver()
{
	if (mScreenSaver && mRenderScreenSaver)
	{		
		mScreenSaver->stopScreenSaver();
		mRenderScreenSaver = false;
		mScreenSaver->resetCounts();

		// Tell the GUI components the screensaver has stopped
		for(auto i = mGuiStack.cbegin(); i != mGuiStack.cend(); i++)
			(*i)->onScreenSaverDeactivate();

		for (auto extra : mScreenExtras)
			extra->onScreenSaverDeactivate();

		return true;
	}

	return false;
}

void Window::renderScreenSaver()
{
	if (mScreenSaver)
		mScreenSaver->renderScreenSaver();
}

static std::mutex mNotificationMessagesLock;

void Window::displayNotificationMessage(std::string message, int duration)
{
	std::unique_lock<std::mutex> lock(mNotificationMessagesLock);

	if (duration <= 0)
	{
		duration = Settings::getInstance()->getInt("audio.display_titles_time");
		if (duration <= 2 || duration > 120)
			duration = 10;

		duration *= 1000;
	}

	NotificationMessage msg;
	msg.first = message;
	msg.second = duration;
	mNotificationMessages.push_back(msg);
}

void Window::processNotificationMessages()
{
	std::unique_lock<std::mutex> lock(mNotificationMessagesLock);

	if (mNotificationMessages.empty())
		return;

	NotificationMessage msg = mNotificationMessages.back();
	mNotificationMessages.pop_back();

	LOG(LogDebug) << "Notification message :" << msg.first.c_str();

	if (mInfoPopup)
		delete mInfoPopup;

	mInfoPopup = new GuiInfoPopup(this, msg.first, msg.second);
}

// R36S: the R36S tools leave one message per line in /tmp/r36s-notify.txt ("You played Chrono Trigger for 42 min",
// "Battery 12% - time to charge"). They are shown one after another as the menu's own pop-up.
void Window::r36Inbox(int deltaTime)
{
	mR36InboxTimer += deltaTime;
	if (mR36InboxTimer < 700)
		return;
	mR36InboxTimer = 0;

	const unsigned int now = SDL_GetTicks();
	if (now < mR36NextPopupAt || mRenderScreenSaver || mSleeping)
		return;

	static const std::string inbox = "/tmp/r36s-notify.txt";
	if (!Utils::FileSystem::exists(inbox))
		return;

	std::string all = Utils::FileSystem::readAllText(inbox);
	std::vector<std::string> lines;
	for (auto& l : Utils::String::split(all, '\n'))
	{
		std::string t = Utils::String::trim(l);
		if (!t.empty()) lines.push_back(t);
	}
	if (lines.empty()) return;

	std::string first = lines.front();
	lines.erase(lines.begin());
	// rewrite rather than delete: the file may belong to root (written by the scheduler) and /tmp is sticky
	std::string rest;
	for (auto& l : lines) rest += l + "\n";
	Utils::FileSystem::writeAllText(inbox, rest);
	if (Utils::String::trim(Utils::FileSystem::readAllText(inbox)) == Utils::String::trim(all))
		return;   // could not change it: don't show the same message forever
	if (first.size() > 120) first = first.substr(0, 117) + "...";
	displayNotificationMessage(first, 4200);
	mR36NextPopupAt = now + 4600;
}

void Window::registerNotificationComponent(AsyncNotificationComponent* pc)
{
	std::unique_lock<std::mutex> lock(mNotificationMessagesLock);

	if (std::find(mAsyncNotificationComponent.cbegin(), mAsyncNotificationComponent.cend(), pc) != mAsyncNotificationComponent.cend())
		return;

	mAsyncNotificationComponent.push_back(pc);
}

void Window::unRegisterNotificationComponent(AsyncNotificationComponent* pc)
{
	std::unique_lock<std::mutex> lock(mNotificationMessagesLock);

	auto it = std::find(mAsyncNotificationComponent.cbegin(), mAsyncNotificationComponent.cend(), pc);
	if (it != mAsyncNotificationComponent.cend())
		mAsyncNotificationComponent.erase(it);
}

void Window::renderRegisteredNotificationComponents(const Transform4x4f& trans)
{
	std::unique_lock<std::mutex> lock(mNotificationMessagesLock);

#define PADDING_H  (Renderer::getScreenWidth()*0.01)

	float posY = Renderer::getScreenHeight() * 0.02f;

	for (auto child : mAsyncNotificationComponent)
	{
		float posX = Renderer::getScreenWidth()*0.99f - child->getSize().x();

		child->setPosition(posX, posY, 0);
		child->render(trans);

		posY += child->getSize().y() + PADDING_H;
	}
}

void Window::postToUiThread(const std::function<void(Window*)>& func)
{
	std::unique_lock<std::mutex> lock(mNotificationMessagesLock);

	mFunctions.push_back(func);
}

void Window::processPostedFunctions()
{
	std::unique_lock<std::mutex> lock(mNotificationMessagesLock);

	for (auto func : mFunctions)
		func(this);

	mFunctions.clear();
}

void Window::onThemeChanged(const std::shared_ptr<ThemeData>& theme)
{
	for (auto extra : mScreenExtras)
		delete extra;

	mScreenExtras.clear();
	mScreenExtras = ThemeData::makeExtras(theme, "screen", this);

	std::stable_sort(mScreenExtras.begin(), mScreenExtras.end(), [](GuiComponent* a, GuiComponent* b) { return b->getZIndex() > a->getZIndex(); });

	if (mBackgroundOverlay)
		mBackgroundOverlay->setImage(ThemeData::getMenuTheme()->Background.fadePath);

	if (mClock)
	{
		mClock->setFont(Font::get(FONT_SIZE_SMALL));
		mClock->setColor(0x777777FF);		
		mClock->setHorizontalAlignment(ALIGN_RIGHT);
		mClock->setVerticalAlignment(ALIGN_TOP);
		
		// if clock element does not exist in screen view -> <view name="screen"><text name="clock"> 
		// skin it from system.helpsystem -> <view name="system"><helpsystem name="help"> )
		if (!theme->getElement("screen", "clock", "text"))
		{
			auto elem = theme->getElement("system", "help", "helpsystem");
			if (elem && elem->has("textColor"))
				mClock->setColor(elem->get<unsigned int>("textColor"));

			if (elem && (elem->has("fontPath") || elem->has("fontSize")))
				mClock->setFont(Font::getFromTheme(elem, ThemeFlags::ALL, Font::get(FONT_SIZE_MEDIUM)));
		}
		
		mClock->setPosition(Renderer::getScreenWidth()*0.94, Renderer::getScreenHeight()*0.9965 - mClock->getFont()->getHeight());
		mClock->setSize(Renderer::getScreenWidth()*0.05, 0);

		mClock->applyTheme(theme, "screen", "clock", ThemeFlags::ALL ^ (ThemeFlags::TEXT));
	}

	if (Settings::getInstance()->getBool("VolumePopup"))
		mVolumeInfo = std::make_shared<VolumeInfoComponent>(this);

	if (Settings::getInstance()->getBool("BrightnessPopup"))
		mBrightnessInfo = std::make_shared<BrightnessInfoComponent>(this);

	if (mBatteryIndicator)
		mBatteryIndicator->applyTheme(theme, "screen", "batteryIndicator", ThemeFlags::ALL);
}
