#pragma once
#ifndef ES_CORE_COMPONENTS_PARTICLES_COMPONENT_H
#define ES_CORE_COMPONENTS_PARTICLES_COMPONENT_H

// R36S: light-weight particle layer for themes (snow, leaves, petals, hearts,
// confetti, embers, sparkles, stars, fireflies). One small textured quad per
// particle, so it costs almost nothing on the RK3326 GPU.
//
//   <particles name="snow" extra="true">
//      <pos>0 0</pos> <size>1 1</size>
//      <type>snow</type>            snow|leaves|petals|confetti|hearts|embers|sparkles|stars|fireflies
//      <path>./snowflake.png</path> optional white sprite, tinted by color
//      <count>36</count> <speed>1</speed> <particleSize>0.018</particleSize>
//      <color>FFFFFFDD</color> <colorEnd>CFE6FFAA</colorEnd>
//      <zIndex>4</zIndex>
//   </particles>

#include "GuiComponent.h"
#include "renderers/Renderer.h"
#include <memory>
#include <vector>
#include <string>

class TextureResource;

class ParticlesComponent : public GuiComponent
{
public:
	ParticlesComponent(Window* window);

	void update(int deltaTime) override;
	void render(const Transform4x4f& parentTrans) override;
	void applyTheme(const std::shared_ptr<ThemeData>& theme, const std::string& view, const std::string& element, unsigned int properties) override;
	void onSizeChanged() override { mNeedsSpawn = true; }

private:
	enum Motion { FALL, RISE, TWINKLE, WANDER };

	struct Particle
	{
		float x, y, vx, vy, size, rot, vrot, phase, alpha;
		unsigned int color;
	};

	void configure();
	void spawn(Particle& p, bool anywhere);
	float rnd(float a, float b);

	std::string mType;
	Motion mMotion;
	int mCount;
	float mSpeed;
	float mParticleSize;
	float mSway;
	bool mSpin;
	unsigned int mColor;
	unsigned int mColorEnd;
	float mClock;
	bool mNeedsSpawn;
	int mIdleFrames = 0;   // frames since we were last drawn: the menu updates every console's extras, only one is on screen
	unsigned int mSeed;

	std::vector<Particle> mParticles;
	std::shared_ptr<TextureResource> mTexture;
};

#endif // ES_CORE_COMPONENTS_PARTICLES_COMPONENT_H
