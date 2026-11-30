# UberGuidoZ Bad USB picks (works on k0zer0 Unleashed32)

A hand-picked set of Bad USB scripts from **UberGuidoZ's Flipper repository**
(<https://github.com/UberGuidoZ/Flipper>, `BadUSB/`, snapshot `41fc08d`, 2026-07-27), one of the
best-known Flipper Zero collections. Huge thanks to **UberGuidoZ** and every author credited
below and in each file's `REM` header.

Copy this folder to `/badusb/UberGuidoZ/` on the SD card (it is already in place if you copy
the whole [`sdcard/`](../../) folder), then open **Bad USB** on the T-Embed and pick a script.
Every script here was checked against this port's Bad USB parser: all commands and keys are
supported.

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

## What was left out, and why

The full UberGuidoZ collection has thousands of scripts. Only harmless ones that run on your own
computer made it here. Not included: anything that sends data off the machine (Wi-Fi/password/
cookie "stealers", Discord or webhook grabbers), credential harvesters, PIN brute forcers,
scripts that download and run executables, turn off antivirus, crash the PC (BSOD), shut it
down, or hide their command with encoding. Folders that are separate repositories (git
submodules, e.g. Jakoby, Hak5 ports, FalsePhilosopher) were not copied, since they come from
other authors and licenses.

## License

The UberGuidoZ Flipper repository is distributed under the **GNU GPL v3.0**
(the same license as the Unleashed code in this project; full text in
[`LICENSE-GPL-3.0-Unleashed.txt`](../../../LICENSE-GPL-3.0-Unleashed.txt)). Files are copied
unchanged, with their original author headers.

## Use responsibly

Bad USB types keystrokes as a keyboard. Only run these scripts on computers you own or have
permission to use, and remember a "prank" on someone else's machine without consent can still be
illegal.
