#pragma once
#ifndef ES_APP_GUIS_GUI_R36_GUIDE_H
#define ES_APP_GUIS_GUI_R36_GUIDE_H

// R36S: Fn shortcuts in the menu. Fn + Y = which button does what on this console, Fn + A = go to today's pick.
#include "GuiComponent.h"
#include "components/ImageComponent.h"

class SystemData;

class GuiR36Guide : public GuiComponent
{
public:
	GuiR36Guide(Window* window, const std::string& picture);
	bool input(InputConfig* config, Input input) override;
	void update(int deltaTime) override;
	void render(const Transform4x4f& parentTrans) override;
	std::vector<HelpPrompt> getHelpPrompts() override;

	static bool shortcut(Window* window, const std::string& button);   // true = it was one of ours
	static std::string picture(const std::string& system);             // the page for this console in the current theme and mode
	static bool goToTodaysPick(Window* window);
	static std::string deviceName(SystemData* system);                 // "SNES", "Game Boy"...

private:
	ImageComponent mImage;
	float mFade = 0;
};

#endif
