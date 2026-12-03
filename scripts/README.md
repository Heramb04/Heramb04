# How the profile images are made

Everything here draws plain SVG files into `assets/`. GitHub shows them as images and plays their CSS animations. Nothing runs JavaScript, and nothing depends on an outside stats service.

| File | What it draws | When it runs |
| --- | --- | --- |
| `build_hero.py` | `assets/hero.svg`: the spinning 3D ASCII thug-life glasses, the equalizer and the neofetch card | By hand, when you change the card text (`INFO` at the top) |
| `glasses3d.py` | Ray-marches the 3D pixel glasses into ASCII frames (numpy). Edit `PATTERN` to change the shape | Called by `build_hero.py` |
| `update_stats.py` | `assets/stats.svg`: contributions, streaks, languages, one bar per week | Daily, by `.github/workflows/profile.yml` |
| `theme.py` | Shared colours, the embedded font and the terminal window frame | Imported by the others |

## Change the card

```bash
pip install numpy
python scripts/build_hero.py
git add assets/hero.svg && git commit -m "Update hero card" && git push
```

## Refresh the stats now

Actions tab, then **Refresh profile stats**, then **Run workflow**. Without a token it counts public activity only. To count private contributions too, create a classic personal access token with `read:user` and `repo`, and save it as a repository secret named `PROFILE_TOKEN`.

## Font

JetBrains Mono (SIL Open Font License, `fonts/OFL.txt`), subset to the characters used and embedded in each SVG so the ASCII grid lines up in every browser.
