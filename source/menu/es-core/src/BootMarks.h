#pragma once
// R36S: notes how long each step of starting the menu takes, in /tmp/r36s-menu-times.txt (copied to the card for checking)
#include <chrono>
#include <cstdio>
inline void bootMark(const char* what)
{
	static auto t0 = std::chrono::steady_clock::now(); static bool first = true;
	FILE* f = fopen("/tmp/r36s-menu-times.txt", first ? "w" : "a"); first = false;
	if (!f) return;
	fprintf(f, "%6d ms  %s\n", (int)std::chrono::duration_cast<std::chrono::milliseconds>(std::chrono::steady_clock::now() - t0).count(), what);
	fclose(f);
}
