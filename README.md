# FRONTLINE: ZERO (Stage 1)
## Run on Windows (Python 3.12 recommended)
    py -3.12 -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    python main.py
Controls: WASD move, mouse aim, wheel or +/- zoom, Esc menu.

## Hotspot multiplayer test (up to 4 players, bots fill the rest)
1. Connect all devices to one hotspot or Wi-Fi.
2. Host: press HOST ROOM. The IP is shown at the top (if it shows ?, check the device's network settings).
3. Others: type that IP, press JOIN ROOM.
4. Allow Python through Windows Firewall (UDP 50505). Android builds need the INTERNET permission.
Not included: room discovery, chat, names, teams choice, voting, ready/countdown.

## Done
Jeeps: stand next to one and press E (or the E button) to enter or leave. Bots do not drive.
Modes: Team Deathmatch, Domination (200 points), Capture the Flag (3), Survival (last 120 s with 20 team lives). Bot levels, night view.
4v4 Team Deathmatch with bots (30 kills or 5 minutes), shooting (left click), reload (R), health, respawn, HUD.
Menu, Persian/English switch (saved), movement, collision, follow camera, zoom,
mini-map, first map, walking sprite, left-half touch joystick (untested on Android).

## Unfinished
Weapon classes, bot difficulty, other game modes, 7 more maps, customization,
progression, audio, full settings, vehicles, Windows .exe, Android APK.

## Troubleshooting
- Kivy fails to install: use 64-bit Python 3.12.
- Tests: `python tests/test_core.py`; regenerate art: `python tools/make_assets.py` (needs Pillow).

Font: DejaVu Sans (free license, https://dejavu-fonts.github.io). Vazirmatn can replace it in main.py.

## Build the APK (GitHub, not yet tested)
1. Create a GitHub repository and upload the contents of this folder, including `.github`.
2. Open Actions > Build APK > Run workflow (the first build takes a long time).
3. Download the `apk` artifact, unzip it and install on the phone.
