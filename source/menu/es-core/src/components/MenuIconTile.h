#pragma once
#ifndef ES_CORE_COMPONENTS_MENU_ICON_TILE_H
#define ES_CORE_COMPONENTS_MENU_ICON_TILE_H

// R36S: a white icon on a small coloured rounded square, used at the start of menu rows.
#include "GuiComponent.h"
#include "components/ComponentList.h"
#include "components/ImageComponent.h"
#include "components/NinePatchComponent.h"
#include "ThemeData.h"
#include "resources/ResourceManager.h"

class MenuIconTile : public GuiComponent
{
public:
	MenuIconTile(Window* window, const std::string& path, unsigned int color, float size)
		: GuiComponent(window), mPatch(window), mIcon(window, true)
	{
		mPatch.setImagePath(":/r36s/round8.png"); mPatch.setCornerSize(8, 8);
		mPatch.setSize(size, size); mPatch.setEdgeColor(color); mPatch.setCenterColor(color);
		mIcon.setMaxSize(size * 0.62f, size * 0.62f); mIcon.setImage(path);
		mIcon.setOrigin(0.5f, 0.5f); mIcon.setPosition(size / 2, size / 2);
		setSize(size, size);
	}
	void setColor(unsigned int) override { }        // keeps its own colours when the row is highlighted
	void render(const Transform4x4f& parentTrans) override
	{
		Transform4x4f t = parentTrans * getTransform();
		mPatch.render(t); mIcon.render(t);
	}

	// adds the tile (or, without our icon files, the theme's plain icon) + a gap to a menu row
	static void addTo(Window* window, ComponentListRow& row, const std::string& iconName)
	{
		if (iconName.empty()) return;
		static const struct { const char* name; const char* file; unsigned int color; } map[] = {
			{ "iconR36", "sparkles", 0xA25DE6FF }, { "iconUI", "palette", 0xE8589EFF }, { "iconControllers", "gamepad-2", 0x6A6CF0FF },
			{ "iconSound", "volume-2", 0xF28B3CFF }, { "iconGames", "library", 0x22AEB4FF }, { "iconSystem", "cpu", 0x5B78D6FF },
			{ "iconScraper", "image-down", 0x35B56AFF }, { "iconOptions", "layout-grid", 0x3F8CF5FF }, { "iconAdvanced", "sliders-horizontal", 0x7A8496FF },
			{ "iconQuit", "power", 0xF0596BFF }, { "iconNetwork", "wifi", 0x3F8CF5FF }, { "iconUpdates", "download", 0x35B56AFF },
			{ "iconKodi", "tv", 0x3F8CF5FF }, { "iconBrightnessctl", "sun", 0xE3AE1EFF } };
		auto theme = ThemeData::getMenuTheme();
		const float h = theme->Text.font->getLetterHeight() * 2.1f;
		std::shared_ptr<GuiComponent> comp;
		for (auto& m : map)
			if (iconName == m.name && ResourceManager::getInstance()->fileExists(std::string(":/r36s/") + m.file + ".svg"))
				comp = std::make_shared<MenuIconTile>(window, std::string(":/r36s/") + m.file + ".svg", m.color, h);
		if (!comp)
		{
			std::string p = theme->getMenuIcon(iconName);
			if (p.empty()) return;
			auto icon = std::make_shared<ImageComponent>(window);
			icon->setImage(p); icon->setColorShift(theme->Text.color); icon->setResize(0, theme->Text.font->getLetterHeight() * 1.25f);
			comp = icon;
		}
		row.addElement(comp, false);
		auto spacer = std::make_shared<GuiComponent>(window); spacer->setSize(12, 0);
		row.addElement(spacer, false);
	}

private:
	NinePatchComponent mPatch;
	ImageComponent mIcon;
};
#endif
