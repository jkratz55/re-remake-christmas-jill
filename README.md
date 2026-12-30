# Christmas Jill

A holiday outfit for Jill Valentine's default **S.T.A.R.S.** slot in *Resident Evil HD Remaster* on Steam for Windows. Jill wears a cropped snowflake hoodie, a fur-trimmed tartan skirt with shorts underneath, a Santa hat, and fleece-lined boots.

**[Download the installer and source](https://github.com/jkratz55/re-remake-christmas-jill/archive/refs/heads/master.zip)** · [Installation](#installation) · [Restore](#restore) · [Build from source](BUILDING.md)

![Front and back Blender preview of the Christmas outfit](preview.png)

## Installation

You'll need a Windows copy of the game. The installer uses built-in Windows PowerShell and applies patches to your own Steam files. No mod manager, Blender, or Python is required to play.

1. Launch the game once, then close it. If you use another mod that replaces Jill's default outfit or movement, back it up and remove it first.
2. Download the ZIP above, choose **Extract All**, and open the extracted folder. Keep `setup` and `patches` next to **Jill Setup.cmd**.
3. Double-click **Jill Setup.cmd**. Choose **1** for custom movement or **3** for the same outfit with original movement.
4. Check the game folder shown. If needed, in Steam right-click the game and choose **Manage → Browse local files**. Paste the path to the folder containing `bhd.exe` and `nativePC`.
5. Confirm with **Y** and wait for setup to verify all 15 files. Launch through Steam and select Jill's default S.T.A.R.S. outfit. Check the result during gameplay. Menu art and prerecorded movies stay the same.

| Option | What it does |
| --- | --- |
| **1** | Installs the Christmas outfit with subtle movement during 109 armed and unarmed walking, running, and backward movement loops. |
| **2** | Checks the patches, local files, and existing backups without writing to the game. |
| **3** | Installs the same outfit and restores the original movement. |
| **4** | Restores the original uniform and movement from local backups. |
| **5** | Applies an optional windowed preset for a **3440 × 1440** display. |

Option 1 updates two character archives and 13 shared weapon archives. Other Jill costumes may inherit the movement. Choose option 3 to keep the standard movement. The custom movement uses animation tracks. It does not add a runtime physics engine.

## Restore

Close the game and run **Jill Setup.cmd → 4**. Keep the folder `nativePC\JillChristmasBackup` in place until you have restored the original files. The installer verifies each backup before replacing a game file and checks the finished files. It leaves game saves alone.

To restore manually, close the game and copy the backed-up files from `JillChristmasBackup\pl` into `nativePC\arc\pl` and those in `JillChristmasBackup\wep` into `nativePC\arc\wep`. Keep all other files in those folders.

## Troubleshooting

- **Windows blocks the script.** Review the scripts first. If you trust the download, right-click the downloaded ZIP, open **Properties**, select **Unblock** if shown, apply, and extract again. Keep Windows security policies in place.
- **Unrecognized file.** Setup checks against Steam app `304240`, build `24426527`. It stops on an unknown version, including a conflicting mod or a newer game file. Back up your other mods before repairing files through Steam. After a Steam repair, run option 2 to check compatibility.
- **Washed-out colors or a white screen.** Try turning **Full Screen off** at a resolution that fits your monitor. The issue also occurred with the original Jill files on the test PC.
- **3440 × 1440 only.** Option 5 sets windowed mode, 60 Hz, 60 FPS, VSync off, and moves the title bar above the screen. The game can still have side bars. It backs up the previous `config.ini` beside it under `%LOCALAPPDATA%\CAPCOM` in the game's HD REMASTER folder. To undo, close the game and copy the matching `config.ini.before-Jill-*.bak` over `config.ini`. Outfit changes leave display settings alone.

## Project files

The repository includes the patch data, installer, [Python and Blender source](src), and [installer tests](tests/test_installer.py). See [BUILDING.md](BUILDING.md) to generate editable Blender previews or rebuild the patches with your local game files.

Unofficial fan project. Resident Evil and its characters belong to Capcom. Format references include Albam's [MT Framework structures](https://github.com/Brachi/albam/blob/master/albam/engines/mtfw/structs/mod_21.py) and [mesh code](https://github.com/Brachi/albam/blob/master/albam/engines/mtfw/mesh.py).
