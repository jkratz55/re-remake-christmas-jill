# Building the Christmas outfit

For ordinary installation use [Jill Setup.cmd](README.md#installation). These steps are for editing the mod or checking its output.

## Build and test

Use a clean checkout, Python 3.13 with NumPy 2.3.4, and unmodified Steam archives from the supported build. The packaged output was built with Python 3.13.13 and zlib 1.3.1. Other versions can produce different compressed files. Run these commands from the repository root. Replace the example path with the folder that contains `bhd.exe`, or point to a verified `nativePC\JillChristmasBackup` folder.

```powershell
python -m pip install numpy==2.3.4
python src/build.py "D:\SteamLibrary\steamapps\common\Resident Evil Biohazard HD REMASTER"
python src/verify.py
python src/pack.py
python tests/test_installer.py
```

1. The build checks all 15 input hashes in `src/inputs.json` before copying any local inputs. It writes originals to `src/Originals` and produces the animated and standard variants under `src/Package` and `src/StaticHoodie`. The Steam files are read-only inputs.
2. Verification checks the archive layout, geometry, bone weights, texture headers, and 109 movement tracks. Run it with Python assertions enabled.
3. Packing replaces the installer data in `patches/`. Review the changes before committing. Regenerate from the same original Steam build used to create the input list.
4. The Windows integration test runs setup against temporary copies of the originals. It exercises both variants, reinstallation, cancellation, restoration, conflicts, a late write failure, a damaged backup, and an isolated display configuration. To test an existing distribution without rebuilding, pass a folder containing original `pl` and `wep` directories to `tests/test_installer.py`.

## Editing and previews

| File | Purpose |
| --- | --- |
| `src/winter.py` | Hoodie, skirt, boots, fit and accessories. The hem adjustment is `HEM_RAISE_CM`. |
| `src/wintertex.py` | Knit motifs, tartan pattern and garment colors. |
| `src/santa.py` | Santa hat and fur details. |
| `src/gait.py` | Baked walking and running tracks. The `GAIN` table sets the angular ranges. |
| `src/build.py` | Geometry, texture and archive assembly. |

After building, run the following with Blender 5.3 available on your path. The first command checks garment clearance. The next two generate the outfit project and walk/run preview locally. Save personal edits under different names before repeating the exports.

```powershell
blender --background --factory-startup --python src/motion.py
blender --background --factory-startup --python src/studio.py -- pl01 export
blender --background "src/Jill - Christmas Hoodie.blend" --python src/gait_preview.py -- save
```

Open `src/Jill - Walk and Run.blend` and press Space to preview the two loops. The Blender files visualize the generated assets. Edit the Python sources to change the game package.

## Patch format

`src/pack.py` pairs archive resources by index and stores the difference between corresponding bytes. A gzip-compressed JDP1 file starts with a four-byte signature and the output size. Each record contains the source offset, byte count and that many differences modulo 256. All integers are unsigned 32-bit little-endian. The patch reader in `setup/Patch.cs` bounds each record before adding the differences to the source bytes.

The two outfit patches produce the standard-movement outfit. One additional movement patch applies to the resulting player archive and 13 apply to original weapon archives. The installer checks the original, intermediate and final SHA-256 hashes recorded in `patches/index.json` before committing replacements. Keep generated game archives, personal settings and Blender projects out of Git.
