# R36S ArkOS Setup Guide + Makeover

**A step-by-step setup guide for the R36S retro handheld on ArkOS, with a free download that does most of it for you:** a smoother menu, two pixel-art themes, original menu music, fast forward and rewind on the shoulder buttons, save backups and more.

### [⬇ Download the latest version](../../releases/latest)

| Cozy | Whiskers | Whiskers at night |
|---|---|---|
| ![Cozy theme for ArkOS on the R36S](docs/cozy.png) | ![Whiskers theme, light](docs/whiskers.png) | ![Whiskers theme, dark](docs/whiskers-night.png) |

**Jump to:** [Set up a new R36S](#1-set-up-a-new-r36s) · [Install the makeover](#2-install-the-makeover) · [Every shortcut](#3-every-shortcut) · [Make it yours](#4-make-it-yours) · [Tidy your games](#5-tidy-your-games) · [Run games better](#6-run-games-better) · [Fixes](#7-fixes) · [What's in the download](#whats-in-the-download)

> **Made and used on one R36S** (ArkOS 2.0 AeUX, Ubuntu 19.10). Clones and other systems are untested. Version 1.4 is tested on a computer. On the real R36S, only fast forward with Fn + R1 is confirmed so far, so back up first.

---

## 1. Set up a new R36S

1. **Copy the card before you do anything else.** The cards that come in the box often fail. Copy everything on the games card (usually called EASYROMS) to a folder on your PC.
2. **Move to a good card** from a brand you know, when you can. Use a card-copying program to clone the system card. The games card can be copied as normal files.
3. **When Windows says "scan and fix" or "format this disk", say no.** Choose **Continue without scanning**. Some parts of the card are in a format Windows can't read, and formatting wipes them.
4. **Always eject safely** before you pull the card out.
5. **Put games in the folder for their console:** `snes`, `gba`, `psx` and so on. Then on the R36S press **Start > Game Settings > Update Games Lists**.
6. **Set the time zone** in **Options**. Light and dark follow the sun where you are, so this matters.
7. **Some consoles need a BIOS file** from your own console, such as PlayStation. It goes in the `bios` folder. *Tools > Saves and Health > BIOS Check* tells you what is missing.
8. **Want PC games?** Look at [PortMaster](https://portmaster.games). Lots of its games are free.

## 2. Install the makeover

1. Download `R36S-Makeover.zip` from [Releases](../../releases/latest) and unzip it.
2. Put your games card in your PC.
3. Open the `card` folder. Copy everything inside it onto the card, and let the folders merge.
4. Eject safely, put the card back and start the R36S.
5. Open **Ports > R36S - Install Everything**. It takes a minute or so.
6. For the new menu, open **Options > Tools > Looks and Modes > R36S Menu Upgrade - Install**. It tests itself first, and goes back to the normal menu if it can't start.

**Undo it all:** Options > Tools > R36S Makeover - Undo.
**Menu won't start?** Put an empty file called `MENU-UPGRADE-OFF` in the card's `tools` folder.

## 3. Every shortcut

Hold the small **Fn** button, then press:

| In a game | | In the menu | |
|---|---|---|---|
| **R1** | 2x faster | **Y** | The buttons for this console |
| **R2** | 4x faster | **A** | Go to today's pick |
| **L1** | 2x backwards | | |
| **L2** | 4x backwards | | |
| **Y** | Show the buttons for this game | | |
| **Up / Down** | Save here / load | | |
| **Left / Right** | Change save slot | | |
| **X** | RetroArch menu | | |
| **Start** (twice) | Quit | | |

Let go and the game is back at normal speed. A small square in the top right shows the speed (2x, 4x, -2x, -4x) in your theme's colour and font.

**DS, PSP and N64** run in other emulators, so they get a shorter list:

| Hold Fn and press | |
|---|---|
| **R1** or **R2** | As fast as the game can go |
| **Up / Down** | Save here / load |
| **Start** (once) | Quit. Save in the game first |
| **X** | DS: one screen or two |

On DS, **L2** on its own swaps the screens. Fn alone no longer does.

| The button page, Cozy | The button page, Whiskers |
|---|---|
| ![SNES controls on the R36S](docs/buttons-cozy.jpg) | ![SNES controls on the R36S, dark](docs/buttons-whiskers.jpg) |

- The first list is for games that run in RetroArch. Ports use their own buttons.
- Big games may not reach 4x. The R36S can only go so fast.
- Going backwards is for 8-bit and 16-bit consoles. Bigger ones would slow down too much.
- **If you used ArkOS before:** save and load moved from Fn + R1 / L1 to Fn + Up / Down. In PlayStation games the shortcuts use Fn now, not Select.

## 4. Make it yours

**Light and dark.** Light from sunrise to sunset, dark at night. It works this out from your time zone, with no internet. For an exact place, make a file called `my-place.txt` in the `tools` folder with your latitude and longitude, like `51.51, -0.13`.

**Hello and goodbye, with your name.** It says hi when you turn it on and bye when you turn it off. Put in any name up to 16 letters:

- on the R36S: **Options > Tools > Looks and Modes > Your Name**, or
- on your PC: type it in a text file called `your-name.txt` in the card's `tools` folder.

No name? Then it just says "Hi!" and "Bye!". The pictures follow your theme as soon as you change it.

| | |
|---|---|
| ![Start-up picture, Cozy](docs/hi-cozy.jpg) | ![Start-up picture, Whiskers](docs/hi-whiskers.jpg) |

**Starting a game.** A different message each time: have a good game, good luck, you've got this, and more.

| | |
|---|---|
| ![Have a good game, Cozy](docs/game-cozy.jpg) | ![Good luck, Whiskers](docs/game-whiskers.jpg) |

**Your own start-up video.** Put an MP4 called `start-video.mp4` in the card's `tools` folder (640x480, a few seconds long). It plays at every start, with every theme. Take it out to go back to the theme's own.

**Screensaver.** Your game art, with the name, maker and console in your theme's own font.

| | |
|---|---|
| ![Screensaver, Cozy](docs/saver-cozy.jpg) | ![Screensaver, Whiskers](docs/saver-whiskers.jpg) |

**Music.** 36 original songs: bossa nova, funk, surf rock, lo-fi, vaporwave, spooky waltz and more. Pick one style, a mix, or music for the time of day under **My R36S > Menu music**.

**Your own playlist.** Put MP3 or OGG files in the `My Playlist` folder on the card, then choose **My playlist**. It shuffles them and plays each song once before it repeats.

**No more 001, 002, 003.** If a folder's games are numbered, the menu hides the numbers. Your files and saves keep their names. Real names like *1942* stay.

## 5. Tidy your games

- **Duplicates:** *Tools > Saves and Health > Tidy Duplicates*. It has an undo.
- **Broken files:** *Game File Check* in the same folder lists damaged games.
- **Other languages:** keep an English copy when there is one, and keep games that only came out in Japan. Move files to your PC instead of deleting them, so you can change your mind.
- **Back up saves:** this happens by itself every day, and after each game. *Restore Saves* brings them back.

## 6. Run games better

- **Arcade game won't start?** It is nearly always the wrong set for that emulator. Try another arcade emulator under **Start > Game Settings**.
- **N64, DS and PSP** run at the edge of what the R36S can do. Lower the resolution and turn on frame skip in that emulator first.
- **Crackling sound:** try *Game Sound - Steady Pitch On or Off*.
- **Battery:** turn Wi-Fi off in games with *Wi-Fi Off During Games*.

### Sync Saves with Steam (needs a Wi-Fi dongle and a Windows PC)

Keeps your own Steam saves the same on both, over your home Wi-Fi. Works with the PortMaster versions of Balatro, Undertale, Stardew Valley, Hollow Knight and Slay the Spire. It also shows your Steam achievements. It can't unlock them.

1. Install Python from python.org on your PC.
2. With the card in the PC, run `pc/Set Up Sync Saves.bat`.
3. Open each game once on the PC, and save once in the R36S version.
4. On the R36S: **Ports > Sync Saves**.

Every save is backed up before it is replaced. The data is signed but not encrypted, so use it on your home Wi-Fi.

## 7. Fixes

| Problem | Try |
|---|---|
| Black screen at start | Take the card out, put it back firmly, hold the power button for 10 seconds, then start |
| Menu won't start after the upgrade | Put an empty file called `MENU-UPGRADE-OFF` in the card's `tools` folder |
| New games don't show | Start > Game Settings > Update Games Lists |
| A button does the wrong thing | Tools > Saves and Health > Button Tester, then R36S Control Fix - Install |
| Light and dark at the wrong time | Set the time and time zone in Options |
| Lost a save | Tools > Saves and Health > Undo Last Save, or Restore Saves |
| Fn shortcuts do nothing | Version 1.1 had a bug here. Get the newest files, run Ports > R36S - Install Everything again, then restart. Still nothing? `tools/keys-log.txt` on the card says why |

Still stuck? [Open an issue](../../issues) and say which R36S you have, your ArkOS version and what you pressed. A photo helps.

---

## What's in the download

| Folder | What it is |
|---|---|
| `card/tools` | All the tools, the two themes and the new menu |
| `card/ports` | The Install Everything button |
| `card/bgmusic` | The menu music |
| `card/My Playlist` | Where your own songs go |
| `pc` | Sync Saves for Windows |
| `source` | The code for the menu, and for making the music and pictures |

**No game files are included:** no games, ROMs, BIOS files, saves, cheat lists or box art.

### Playing on it

| SuperTuxKart | Flare | Otto Matic |
|---|---|---|
| ![SuperTuxKart](docs/play-supertuxkart.jpg) | ![Flare](docs/play-flare.jpg) | ![Otto Matic](docs/play-ottomatic.jpg) |

These are free games from [PortMaster](https://portmaster.games). They are not in this download.

## Credits

- Menu: [EmulationStation-fcamod](https://github.com/christianhaitian/EmulationStation-fcamod) by christianhaitian, from EmulationStation by Alec Lofquist (MIT). The changed source is in `source/menu`.
- Icons: [Lucide](https://lucide.dev) (ISC). Fonts: Pixelify Sans, Silkscreen, VT323 (SIL OFL).
- Gameplay pictures, from their PortMaster pages: SuperTuxKart (SuperTuxKart Team, GPL and Creative Commons), Flare (Clint Bellanger and contributors, CC BY-SA 3.0), Otto Matic (Pangea Software, CC BY-NC-SA 4.0). They keep their own licences. The two screensaver pictures use the first two.
- Built with Claude.

Everything made for this project is under the MIT licence. Not connected to Valve, Nintendo or any other company named here.
