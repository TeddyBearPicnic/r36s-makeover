#pragma once
#ifndef ES_APP_VIEWS_GAME_LIST_RESUME_INFO_H
#define ES_APP_VIEWS_GAME_LIST_RESUME_INFO_H

// R36S: "where you left off" picture + play time for the selected game.
// The R36S tools write, next to the game file:
//    media/resume/<game>.png    screenshot of the latest save state
//    media/playtime/<game>.txt  one line, e.g. "Played 3h 20m · 12 sessions"
// Themes opt in with the elements  md_resume (image), md_resume_label (text), md_playtime (text).
// Without them nothing is shown, so stock themes look exactly as before.

#include "components/ImageComponent.h"
#include "components/TextComponent.h"
#include "utils/FileSystemUtil.h"
#include "utils/StringUtil.h"
#include "FileData.h"
#include "ThemeData.h"
#include "Log.h"

class ResumeInfo
{
public:
	ResumeInfo(Window* window, GuiComponent* parent) : mImage(window), mLabel(window), mPlaytime(window), mPosition(window),
		mHasImage(false), mHasLabel(false), mHasPlaytime(false), mHasPosition(false)
	{
		mImage.setVisible(false); mLabel.setVisible(false); mPlaytime.setVisible(false);
		mImage.setOrigin(0.5f, 0.5f);
		mImage.setDefaultZIndex(36); mLabel.setDefaultZIndex(37); mPlaytime.setDefaultZIndex(37);
		parent->addChild(&mImage); parent->addChild(&mLabel); parent->addChild(&mPlaytime);
		mPosition.setVisible(false); mPosition.setDefaultZIndex(37); parent->addChild(&mPosition);
	}

	void applyTheme(const std::shared_ptr<ThemeData>& theme, const std::string& view)
	{
		using namespace ThemeFlags;
		mHasImage = theme->getElement(view, "md_resume", "image") != nullptr;
		mHasLabel = theme->getElement(view, "md_resume_label", "text") != nullptr;
		mHasPlaytime = theme->getElement(view, "md_playtime", "text") != nullptr;
		if (mHasImage) mImage.applyTheme(theme, view, "md_resume", ALL ^ PATH);
		if (mHasLabel) mLabel.applyTheme(theme, view, "md_resume_label", ALL);
		if (mHasPlaytime) mPlaytime.applyTheme(theme, view, "md_playtime", ALL ^ TEXT);
		mHasPosition = theme->getElement(view, "md_position", "text") != nullptr;   // "23 / 412"
		if (mHasPosition) mPosition.applyTheme(theme, view, "md_position", ALL ^ TEXT);
		mPosition.setVisible(false);
		mImage.setVisible(false); mLabel.setVisible(false); mPlaytime.setVisible(false);
	}

	void update(FileData* file)
	{
		bool showImage = false, showTime = false;
		if (file != nullptr && file->getType() == GAME)
		{
			const std::string path = file->getPath();
			const std::string dir = Utils::FileSystem::getParent(path);
			const std::string stem = Utils::FileSystem::getStem(path);

			if (mHasImage)
			{
				const std::string png = dir + "/media/resume/" + stem + ".png";
				if (Utils::FileSystem::exists(png))
				{
					mImage.setImage(png, false, mImage.getMaxSizeInfo());
					showImage = true;
				}
			}
			if (mHasPlaytime)
			{
				const std::string txt = dir + "/media/playtime/" + stem + ".txt";
				if (Utils::FileSystem::exists(txt))
				{
					std::string t = Utils::String::trim(Utils::FileSystem::readAllText(txt));
					if (!t.empty()) { mPlaytime.setText(t); showTime = true; }
				}
			}
		}
		if (!showImage && mHasImage) mImage.setImage("");
		mImage.setVisible(showImage);
		mLabel.setVisible(showImage && mHasLabel);
		mPlaytime.setVisible(showTime);
	}

	void setPosition(int index, int total)
	{
		if (!mHasPosition) return;
		if (total <= 0) { mPosition.setVisible(false); return; }
		mPosition.setText(std::to_string(index) + " / " + std::to_string(total));
		mPosition.setVisible(true);
	}

private:
	TextComponent mPosition;
	bool mHasPosition;
	ImageComponent mImage;
	TextComponent mLabel;
	TextComponent mPlaytime;
	bool mHasImage, mHasLabel, mHasPlaytime;
};

#endif
