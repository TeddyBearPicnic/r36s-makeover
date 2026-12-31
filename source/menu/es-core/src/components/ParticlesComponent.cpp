#include "components/ParticlesComponent.h"

#include "resources/TextureResource.h"
#include "utils/FileSystemUtil.h"
#include "ThemeData.h"
#include "math/Misc.h"
#include <cmath>

static const unsigned int CONFETTI[] = { 0xF5C04AFF, 0x5AB4F0FF, 0xEC5A78FF, 0x78D28CFF, 0xB48CFFFF };

ParticlesComponent::ParticlesComponent(Window* window) : GuiComponent(window),
	mType("snow"), mMotion(FALL), mCount(30), mSpeed(1.0f), mParticleSize(0.018f), mSway(0.015f), mSpin(false),
	mColor(0xFFFFFFDD), mColorEnd(0xFFFFFFDD), mClock(0.0f), mNeedsSpawn(true), mSeed(0x2545F491u)
{
	setSize((float)Renderer::getScreenWidth(), (float)Renderer::getScreenHeight());
}

float ParticlesComponent::rnd(float a, float b)
{
	// xorshift: deterministic, no global state
	mSeed ^= mSeed << 13; mSeed ^= mSeed >> 17; mSeed ^= mSeed << 5;
	return a + (b - a) * ((mSeed & 0xFFFFFF) / 16777215.0f);
}

void ParticlesComponent::configure()
{
	mSpin = false; mSway = 0.015f; mMotion = FALL;
	if (mType == "leaves")          { mSway = 0.035f; mSpin = true; }
	else if (mType == "petals")     { mSway = 0.03f;  mSpin = true; }
	else if (mType == "confetti")   { mSway = 0.012f; mSpin = true; }
	else if (mType == "hearts")     { mMotion = RISE; mSway = 0.02f; }
	else if (mType == "embers")     { mMotion = RISE; mSway = 0.012f; }
	else if (mType == "sparkles" || mType == "stars") { mMotion = TWINKLE; }
	else if (mType == "fireflies")  { mMotion = WANDER; }
}

void ParticlesComponent::spawn(Particle& p, bool anywhere)
{
	const float W = mSize.x(), H = mSize.y(), S = (float)Renderer::getScreenHeight();
	p.size = S * mParticleSize * rnd(0.6f, 1.25f);
	p.x = rnd(0.0f, W);
	p.phase = rnd(0.0f, 6.2831853f);
	p.rot = rnd(0.0f, 360.0f);
	p.vrot = mSpin ? rnd(-90.0f, 90.0f) : 0.0f;
	p.vx = 0.0f;

	const float base = (mType == "confetti" ? 0.11f : mType == "leaves" ? 0.06f : mType == "petals" ? 0.05f : mType == "embers" ? 0.06f : mType == "hearts" ? 0.045f : 0.07f);
	switch (mMotion)
	{
	case FALL:
		p.vy = S * base * mSpeed * rnd(0.6f, 1.4f) * (0.6f + 0.4f * (p.size / (S * mParticleSize)));  // bigger = nearer = faster
		p.y = anywhere ? rnd(-p.size, H) : -p.size - rnd(0.0f, H * 0.3f);
		break;
	case RISE:
		p.vy = -S * base * mSpeed * rnd(0.6f, 1.3f);
		p.y = anywhere ? rnd(0.0f, H + p.size) : H + p.size + rnd(0.0f, H * 0.3f);
		break;
	case TWINKLE:
		p.vy = 0.0f;
		p.y = rnd(0.0f, H);
		break;
	case WANDER:
		p.vx = S * 0.02f * mSpeed * rnd(-1.0f, 1.0f);
		p.vy = S * 0.02f * mSpeed * rnd(-1.0f, 1.0f);
		p.y = rnd(0.0f, H);
		break;
	}

	if (mType == "confetti")
		p.color = CONFETTI[(unsigned int)rnd(0.0f, 4.999f)];
	else
		p.color = rnd(0.0f, 1.0f) < 0.5f ? mColor : mColorEnd;
	p.alpha = 1.0f;
}

void ParticlesComponent::update(int deltaTime)
{
	GuiComponent::update(deltaTime);

	if (mNeedsSpawn)
	{
		mParticles.resize((size_t)Math::max(0, mCount));
		for (auto& p : mParticles) spawn(p, true);
		mNeedsSpawn = false;
	}

	if (!GuiComponent::ALLOWANIMATIONS)
		return;

	// not on screen lately (another console's page): don't spend CPU moving invisible particles
	if (++mIdleFrames > 3)
		return;

	const float dt = Math::min((float)Math::max(deltaTime, 0), 50.0f) / 1000.0f;   // long pauses don't teleport
	mClock += dt;
	const float W = mSize.x(), H = mSize.y(), S = (float)Renderer::getScreenHeight();

	for (auto& p : mParticles)
	{
		p.rot += p.vrot * dt;
		switch (mMotion)
		{
		case FALL:
		case RISE:
			p.y += p.vy * dt;
			p.x += cosf(mClock * 0.9f + p.phase) * S * mSway * dt * 2.0f;
			if ((mMotion == FALL && p.y > H + p.size) || (mMotion == RISE && p.y < -p.size))
				spawn(p, false);
			if (p.x < -p.size) p.x += W + p.size * 2; else if (p.x > W + p.size) p.x -= W + p.size * 2;
			if (mType == "embers") p.alpha = 0.55f + 0.45f * sinf(mClock * 5.0f + p.phase);
			break;
		case TWINKLE:
			p.alpha = 0.15f + 0.85f * powf(0.5f + 0.5f * sinf(mClock * 1.6f + p.phase), 3.0f);
			break;
		case WANDER:
			p.vx += rnd(-1.0f, 1.0f) * S * 0.02f * dt; p.vy += rnd(-1.0f, 1.0f) * S * 0.02f * dt;
			p.vx = Math::clamp(p.vx, -S * 0.03f, S * 0.03f); p.vy = Math::clamp(p.vy, -S * 0.03f, S * 0.03f);
			p.x += p.vx * dt; p.y += p.vy * dt;
			if (p.x < 0 || p.x > W) p.vx = -p.vx;
			if (p.y < 0 || p.y > H) p.vy = -p.vy;
			p.alpha = 0.25f + 0.75f * (0.5f + 0.5f * sinf(mClock * 2.2f + p.phase));
			break;
		}
	}
}

void ParticlesComponent::render(const Transform4x4f& parentTrans)
{
	if (!mVisible || mOpacity == 0 || mParticles.empty())
		return;
	mIdleFrames = 0;

	Transform4x4f trans = parentTrans * getTransform();
	if (!Renderer::isVisibleOnScreen(trans.translation().x(), trans.translation().y(), mSize.x(), mSize.y()))
		return;

	Renderer::setMatrix(trans);
	if (mTexture == nullptr || !mTexture->bind())
		Renderer::bindTexture(0);

	const float opacity = mOpacity / 255.0f;
	Renderer::Vertex v[4];
	for (const auto& p : mParticles)
	{
		const float h = p.size * 0.5f;
		const float a = p.rot * 0.0174533f, c = cosf(a) * h, s = sinf(a) * h;
		const unsigned int alpha = (unsigned int)((p.color & 0xFF) * p.alpha * opacity);
		const unsigned int col = Renderer::convertColor((p.color & 0xFFFFFF00) | (alpha & 0xFF));
		v[0] = { { p.x - c + s, p.y - s - c }, { 0.0f, 1.0f }, col };
		v[1] = { { p.x - c - s, p.y - s + c }, { 0.0f, 0.0f }, col };
		v[2] = { { p.x + c + s, p.y + s - c }, { 1.0f, 1.0f }, col };
		v[3] = { { p.x + c - s, p.y + s + c }, { 1.0f, 0.0f }, col };
		Renderer::drawTriangleStrips(&v[0], 4);
	}
}

void ParticlesComponent::applyTheme(const std::shared_ptr<ThemeData>& theme, const std::string& view, const std::string& element, unsigned int properties)
{
	GuiComponent::applyTheme(theme, view, element, properties);

	const ThemeData::ThemeElement* elem = theme->getElement(view, element, "particles");
	if (!elem)
		return;

	if (elem->has("type"))         mType = elem->get<std::string>("type");
	if (elem->has("count"))        mCount = (int)Math::clamp(elem->get<float>("count"), 0.0f, 120.0f);
	if (elem->has("speed"))        mSpeed = Math::clamp(elem->get<float>("speed"), 0.05f, 5.0f);
	if (elem->has("particleSize")) mParticleSize = Math::clamp(elem->get<float>("particleSize"), 0.002f, 0.2f);
	if (elem->has("color"))        { mColor = elem->get<unsigned int>("color"); mColorEnd = mColor; }
	if (elem->has("colorEnd"))     mColorEnd = elem->get<unsigned int>("colorEnd");
	if (elem->has("visible"))      setVisible(elem->get<bool>("visible"));

	if (elem->has("path") && Utils::FileSystem::exists(elem->get<std::string>("path")))
		mTexture = TextureResource::get(elem->get<std::string>("path"), false, true, true, false, false);

	// different seed per element so two layers never move in lock-step
	for (char ch : element) mSeed = mSeed * 31u + (unsigned char)ch;
	if (mSeed == 0) mSeed = 1;

	configure();
	mNeedsSpawn = true;
}
