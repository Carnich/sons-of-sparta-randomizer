# God of War: Sons of Sparta Randomizer

Shuffles chests, tools, shops, quests and other checks. A new game starts after the story, in Sparta, with the whole map open.

A tracker opens in your browser, follows the game by itself and shows on the map what you can reach right now. It never says what a place holds.

Archipelago multiworld is planned, but not in here yet.

## Download

Get the zip from [Releases](../../releases). You need:

- Windows 10 or 11, 64 bit
- **Your own copy of the game:** the USA version (CUSA57767) with update 1.01. Other versions do not work. The game is not included, and we cannot help you get it.

## Start

1. Unzip everything into a new folder, for example `D:\SoS-Randomizer`. Not over a normal copy of the port.
2. Open `sons_of_sparta.exe`. Windows may warn you, because the program is not signed.
3. Install your game in the launcher, with the update.
4. Open **Mods** in the launcher and turn on **Randomizer & Archipelago**. You can disable the tracker opening here if you don't want it. Type a seed.
5. Press **Play**. A small text window makes the seed and then runs the tracker. Choose **New Game**.

Your normal saves are not touched: the randomizer has its own. `READ ME FIRST.txt` in the zip tells you more.

## Something is wrong?

Press **Report a problem** at the bottom of the tracker, right after it happens. It makes one file with your text, the game's logs, your seed and your saves. Then open an [issue](../../issues/new/choose) here and attach that file.

**Please do not report problems of this version to the author of the port.** They are ours.

## Source

- `mod`: the mod itself (C++), and the script that makes the zip
- `randomizer`: the seeds, the logic and the tracker (Python)
- `research`: what cuts the tracker's icons from your game, and the data of its map
- `port-changes`: our changes to the port, as a patch on the commit in `base-commit.txt`

The tracker's map pictures and the libraries are only in the zip.

## AI disclosure

AI tools were used for code analysis, writing code, debugging and documentation. Changes were directed, tested and reviewed by the maintainer.

## Thanks and licence

It runs on [saulob's unofficial PC port](https://github.com/saulob/god-of-war-sons-of-sparta-pc), with changes of ours.

The program is under GPL-2.0-or-later, like the port.

This is a fan project. It has nothing to do with Sony Interactive Entertainment or Santa Monica Studio. God of War and its art belong to their owners.
