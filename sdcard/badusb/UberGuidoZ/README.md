# UberGuidoZ Bad USB picks (works on k0zer0 Unleashed32)

A hand-picked set of Bad USB scripts from **UberGuidoZ's Flipper repository**
(<https://github.com/UberGuidoZ/Flipper>, `BadUSB/`, snapshot `41fc08d`, 2026-07-27), one of the
best-known Flipper Zero collections. Huge thanks to **UberGuidoZ** and every author credited
below and in each file's `REM` header.

Copy this folder to `/badusb/UberGuidoZ/` on the SD card (it is already in place if you copy
the whole [`sdcard/`](../../) folder), then open **Bad USB** on the T-Embed and pick a script.
Every script here was checked against this port's Bad USB parser: all commands and keys are
supported.

## Folders

- **(this folder)** — UberGuidoZ's own scripts and a few he collected from others, all on
  Windows/macOS/Android.
- **`UNC0V3R3D/`** — harmless screen pranks from UNC0V3R3D's Bad USB Collection, which lives
  inside UberGuidoZ's repo.
- **`FLIZZ3R/`** — a keystroke-injection technique demo from FLIZZ3R's scripts, same repo.

## The scripts

| Script | Target | What it does | Author |
|---|---|---|---|
| `Char_Test.txt` | Windows | Opens Notepad and types every special character, to check your keyboard layout | UberGuidoZ |
| `Char_Test_ALTSTRING.txt` | Windows | Same test using `ALTSTRING` (Alt codes) | EJRicketts |
| `Hacker_Typer.txt` | Windows | Opens geektyper.com and "hacks" like in the movies | UberGuidoZ |
| `Hey_Everybody.txt` | Windows | Turns the volume up and says a line with text-to-speech | UberGuidoZ |
| `Power-Imperial.txt` | Windows | Plays the Imperial March on the PC beeper | 7h30th3r0n3 |
| `The_Matrix_Wake_Up.txt` | Windows | Recreates the "Wake up, Neo" scene in a green command prompt | UberGuidoZ |
| `UBGZ_Was_Here.txt` | Windows | Types "UberGuidoZ was here" ASCII art in Notepad | UberGuidoZ |
| `CYE_Was_Here.txt` | Windows | Types "Cyemotive was here" ASCII art in Notepad | UberGuidoZ repo |
| `Kuronons_FZ_Win.txt` | Windows | Draws Kuronons' Flipper ASCII art in Notepad | Kuronons |
| `RR_ASCII_Win.txt` | Windows | Rick Astley as ASCII art in Notepad | UberGuidoZ |
| `RickRoll (Basic).txt` | Windows | Opens Never Gonna Give You Up | OpenAI Assistant (per header) |
| `RickRoll Max Vol (Basic).txt` | Windows | Same, at full volume | OpenAI Assistant (per header) |
| `RickRoll_CMD_Win.txt` | Windows | Animated Rick Roll in the command prompt (ascii.live) | Nando Kools / NanKooDev |
| `Party_Parrot_Win.txt` | Windows | Animated party parrot in PowerShell (parrot.live) | Jeffrey Koopman / JKCTech |
| `Get-Connected-USBs.txt` | Windows | Saves a list of the USB devices connected to the PC to `USB-Connected.txt` | atomiczsec |
| `OSX_Rickroll.txt` | macOS | Rick Roll in YouTube, full screen and loud | Nils Streedain / spydamarkman |
| `RickRoll_YT_OSX.txt` | macOS | Rick Roll in the browser, no ads | Jeffrey Koopman / JKCTech |
| `RickRoll_Term_OSX.txt` | macOS | Animated Rick Roll in Terminal (ascii.live) | Jeffrey Koopman / JKCTech |
| `Party_Parrot_OSX.txt` | macOS | Animated party parrot in Terminal | Jeffrey Koopman / JKCTech |
| `Awesome_Flipper_OSX.txt` | macOS | Opens the Awesome Flipper Zero list on GitHub | xepexted (based on JKCTech) |
| `rickroll-android.txt` | Android | Rick Roll in the phone's browser | John Hickens |

### `UNC0V3R3D/` — screen pranks (nothing is damaged or downloaded as a program)

| Script | What it does |
|---|---|
| `Matrix_Rain_CMD.txt` | Writes a batch file that prints scrolling random digits (the "Matrix rain" look) and runs it in a green command prompt |
| `FakeUpdateWindows.txt` | Opens [fakeupdate.net](https://fakeupdate.net/win10ue/)'s fake Windows-update screen, full screen |
| `FakeVirus.txt` | Opens fakeupdate.net's fake "virus warning" screen, full screen |
| `FakeBluescreen.txt` | Opens fakeupdate.net's fake blue-screen image, full screen |
| `WordPrank.txt` | Opens Word and adds an AutoCorrect rule that turns "and" into "nad" (undo it the same way: Word Options → Proofing → AutoCorrect) |
| `ComputerTalks.txt` | Makes Windows say a line out loud with text-to-speech |

fakeupdate.net is a well-known prank site made for exactly this: it only shows a realistic-looking
page in the browser, it doesn't download, install or change anything.

### `FLIZZ3R/` — keystroke-injection technique demo

| Script | What it does |
|---|---|
| `FLIZAPPAUTO.txt` | Android: opens the app search and launches the Flipper app, to show how a Bad USB script can search for and open a specific app by typing |

This one had its `GOODUSB` marker line removed: that line isn't a command this port's Bad USB
parser understands (an unknown line stops the script with an error), and it wasn't doing
anything, just tagging the script as non-malicious in the source collection.

## What was left out, and why

The full UberGuidoZ collection has thousands of scripts, including whole sub-collections from
other authors. Only harmless ones that run on your own computer made it here. **Not included,**
even though they'd technically run: anything that sends data off the machine to a server, a
webhook or a cloud link (Wi-Fi/password/cookie/history/bookmark "stealers", keyloggers, screen or
webcam capture, Discord/Dropbox/pastebin grabbers, "C2" beacons); credential and password
dumpers/revealers (even ones that only show the result on the same screen — physical BadUSB
access to someone else's machine is the normal way these get misused); PIN or password brute
forcers; kiosk-lockdown bypass tools; reverse shells and backdoors; anything that downloads and
runs an `.exe`/script from the internet, even a "protective" one, since that's still unreviewed
code fetched at run time; anything that disables antivirus/firewall/Defender or adds an exclusion
for it; anything genuinely destructive (deleting files, a real BSOD, a factory reset/powerwash,
killing every running process, cutting off network adapters) or that locks/reboots/shuts down the
machine; and anything that hides its command with base64 or similar encoding. Folders that are
separate git submodules (e.g. Jakoby, Hak5 ports, FalsePhilosopher) weren't copied, since they
come from other authors and licenses we haven't reviewed.

## License

The UberGuidoZ Flipper repository (this folder's scripts) is distributed under the **GNU GPL
v3.0** (the same license as the Unleashed code in this project; full text in
[`LICENSE-GPL-3.0-Unleashed.txt`](../../../LICENSE-GPL-3.0-Unleashed.txt)).

The `UNC0V3R3D/` scripts come from a folder inside that same repository that is itself licensed
**CC BY-NC-SA 4.0** (Attribution–NonCommercial–ShareAlike): free to share and adapt with credit,
for non-commercial use, under the same license — which fits this project (free, open-source, no
paywall). The `FLIZZ3R/` script is credited to its own author per its header; UberGuidoZ's repo
doesn't state a separate license for it, so it's included here under the same GPL-3.0 terms as
the rest of the repository it was collected into.

Files are copied unchanged (one line removed from `FLIZZ3R/FLIZAPPAUTO.txt`, noted above), with
their original author headers kept.

## Use responsibly

Bad USB types keystrokes as a keyboard. Only run these scripts on computers you own or have
permission to use, and remember a "prank" on someone else's machine without consent can still be
illegal.
