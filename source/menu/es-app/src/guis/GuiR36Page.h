#pragma once
#ifndef ES_APP_GUIS_GUI_R36_PAGE_H
#define ES_APP_GUIS_GUI_R36_PAGE_H

// R36S pages: full-screen, themed pages described by a small script (tools/.r36s/pages.py) and drawn by the menu.
// The script prints one item per line ("CARD|icon|title|..."); choosing an item runs the script again with that
// item's action and shows the next page. Nothing ever drops out to a text screen.

#include <functional>
#include <memory>
#include <mutex>
#include <string>
#include <vector>

#include "GuiComponent.h"
#include "components/ImageComponent.h"
#include "components/NinePatchComponent.h"
#include "resources/Font.h"

class GuiR36Page : public GuiComponent
{
public:
	// opens "tool" as a page if it is one of ours (has a "# page:" line); false = start it the classic way
	static bool openTool(Window* window, const std::string& script);
	static bool openPage(Window* window, const std::string& args);
	static std::string enginePath(const std::string& nearScript = "");

	GuiR36Page(Window* window, const std::string& engine, const std::string& args);
	~GuiR36Page();

	bool input(InputConfig* config, Input input) override;
	void update(int deltaTime) override;
	void render(const Transform4x4f& parentTrans) override;
	std::vector<HelpPrompt> getHelpPrompts() override;

private:
	struct Job
	{
		std::mutex lock;
		bool done = false;
		std::string out;
	};

	struct Item
	{
		std::string type;
		std::vector<std::string> f;
		float x = 0, y = 0, w = 0, h = 0;
		bool selectable = false;
		std::string action;      // A
		std::string alt;         // X
		int row = 0, col = 0;
		std::vector<std::shared_ptr<ImageComponent>> img;
		std::vector<std::shared_ptr<TextCache>> txt;
		std::vector<std::shared_ptr<Font>> txtFont;
		std::vector<Vector2f> txtPos;
	};

	struct History { std::string args; int sel; float scroll; std::string out; };

	void run(const std::string& args, bool push);
	void parse(const std::string& out);
	void layout();
	void choose(const std::string& action);
	void move(int dx, int dy);
	void scrollToSelected();
	void goBack();
	void runClassic(const std::string& script);
	void launchPath(const std::string& path);

	void addText(Item& it, const std::shared_ptr<Font>& font, const std::string& s, float x, float y, unsigned int color, float maxW = 0, int align = 0);
	std::string fit(const std::shared_ptr<Font>& font, const std::string& s, float maxW);
	void round(const Transform4x4f& t, float x, float y, float w, float h, float r, unsigned int color);
	static unsigned int mix(unsigned int a, unsigned int b, float t);
	static unsigned int alpha(unsigned int c, float a);
	static unsigned int named(const std::string& name, unsigned int dflt);

	std::string mEngine, mArgs;
	std::vector<History> mHistory;
	std::vector<Item> mItems;
	std::string mTitle, mSub, mBadge;
	std::shared_ptr<TextCache> mTitleTc, mSubTc, mBadgeTc, mDescTc;
	std::string mDescShown;
	std::vector<std::string> mToasts; std::shared_ptr<TextCache> mToastTc; int mToastMs = 0;

	std::shared_ptr<Job> mJob;
	bool mJobKeep = false;       // same page refreshed: keep the cursor
	int mSpin = 0, mWait = 0;
	int mSel = -1;
	int mKeepSel = -1;
	float mScroll = 0, mScrollTo = 0, mContentH = 0;
	float mSelX = 0, mSelY = 0, mSelW = 0, mSelH = 0;
	bool mSelSnap = true;
	float mIntro = 0;
	int mHeldX = 0, mHeldY = 0, mHeldMs = 0;
	bool mPreviewed = false;
	std::string mLastOut; bool mHold = false, mRestoring = false;   // pages that must not run twice are shown again from memory
	bool mHasTiles = false;

	std::shared_ptr<Font> mFTitle, mFHead, mFBody, mFSub, mFMini, mFBig;
	unsigned int mBg, mCard, mText, mDim, mAccent, mHeadCol;
	bool mDark;
	NinePatchComponent mPatch, mPatchS, mPatchM;
	void buildHints();
	bool mHints = false; int mHintSel = -2;
	std::vector<std::pair<std::shared_ptr<TextCache>, std::shared_ptr<TextCache>>> mHintTc;
};

#endif
