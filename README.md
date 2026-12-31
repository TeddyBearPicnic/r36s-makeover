# R36S Makeover

A nicer menu, two hand-drawn pixel themes and a pile of small tools for the R36S handheld on **ArkOS**.

| Cozy | Whiskers | Whiskers at night |
|---|---|---|
| ![Cozy](docs/cozy.png) | ![Whiskers](docs/whiskers.png) | ![Whiskers at night](docs/whiskers-night.png) |

## Playing on it

| SuperTuxKart | Flare | Otto Matic |
|---|---|---|
| ![SuperTuxKart](docs/play-supertuxkart.jpg) | ![Flare](docs/play-flare.jpg) | ![Otto Matic](docs/play-ottomatic.jpg) |

These are free games from [PortMaster](https://portmaster.games). They are not in this download.

## What you get

- **A smoother menu.** Gliding lists, scrolling that picks up speed while you hold a direction, long names that scroll, falling snow or leaves by season.
- **Themes that follow the day.** Light from 8am to 8pm, dark at night.
- **Menu music that behaves.** Each song loops without a gap, fades out after 3 minutes without a button, and comes back when you press one.
- **Volume buttons with even steps.** 16 steps that sound evenly spaced.
- **Controls like the original consoles**, console by console.
- **Tools:** save backups, undo last save, rewind, sleep timer, play stats, button tester, shelves, screen looks and more.
- **Sync Saves** (needs a Wi-Fi dongle and a Windows PC): keeps your own Steam saves the same on both, over your home Wi-Fi. Works with the PortMaster versions of Balatro, Undertale, Stardew Valley, Hollow Knight and Slay the Spire. Also shows your Steam achievements. It can't unlock them.

**No game files are included:** no games, ROMs, BIOS files, saves, cheat lists or box art.

## Before you start

- Made and used on **one** R36S: ArkOS 2.0 (AeUX, Ubuntu 19.10). Clones and other systems are untested.
- **Back up your card first.**
- The newest parts (volume steps, music fade, faster scrolling, Sync Saves) are tested on a computer and only just going onto a real R36S.

## Install

1. Download `R36S-Makeover.zip` from [Releases](../../releases) (or **Code > Download ZIP** on this page) and unzip it.
2. Put your games card in your PC. If Windows says "scan and fix", choose **Continue without scanning**. Never format it.
3. Copy the `tools` and `ports` folders from `card` onto the card, and let them merge.
4. Eject the card safely, put it back and start the R36S.
5. Open **Ports > R36S - Install Everything**.
6. For the new menu, also run **Options > Tools > R36S Menu Upgrade - Install**. It is tested first and falls back to the original menu if it can't start.

**Undo:** Options > Tools > R36S Makeover - Undo. If the menu won't start, put an empty file called `MENU-UPGRADE-OFF` in the card's `tools` folder.

### Sync Saves

1. On your PC you need Python from python.org.
2. With the card in the PC, run `pc/Set Up Sync Saves.bat`.
3. Open each game once on the PC, and save once in the R36S version.
4. On the R36S: **Ports > Sync Saves**.

The PC only reaches out to your own R36S, both check a shared key, and every save is backed up before it is replaced. The data is signed but not encrypted, so use it on your home Wi-Fi.

## Something wrong?

[Open an issue](../../issues) and say which R36S you have, your ArkOS version and what you pressed. A photo helps.

## Credits

- Menu: [EmulationStation-fcamod](https://github.com/christianhaitian/EmulationStation-fcamod) by christianhaitian, from EmulationStation by Alec Lofquist (MIT). The changed source is in `source/menu`.
- Icons: [Lucide](https://lucide.dev) (ISC). Fonts: Pixelify Sans, Silkscreen, VT323 (SIL OFL).
- Gameplay pictures, from their PortMaster pages: SuperTuxKart (SuperTuxKart Team, GPL and Creative Commons), Flare (Clint Bellanger and contributors, CC BY-SA 3.0), Otto Matic (Pangea Software, CC BY-NC-SA 4.0). They keep their own licences.
- Built with Claude.

Everything made for this project is under the MIT licence. Not connected to Valve, Nintendo or any other company named here.
