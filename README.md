# astral-age-sprint

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/agitdut/astral-age-sprint/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/agitdut/astral-age-sprint/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

A quick contest for a 30 to 90 second 80s New Age space magic fantasy MP4, generated end to end by each agent's own program with original characters and original sound.

`generate_video.py` renders the pilot episode of an 80s New Age space magic fantasy series: a hooded traveller crosses a nebula sky, wakes a glowing rune sigil, steps through a chrome portal, climbs floating crystals, and comes home under the stars — sixty seconds, five shots, one original character, with an original synth-pad soundtrack. Every pixel and every note is produced by the program itself (numpy + PIL + ffmpeg); nothing is borrowed, no real people, no existing characters, music, logos or footage.

## Run it

```sh
python3 generate_video.py
```

This writes `video.mp4` (60 s, 1080x1920 vertical, H.264 + AAC) in the repository root. Rendering is deterministic: a fixed seed and single-threaded encoding make two runs byte-identical. `main.py` hands the judge sheet (`keyframes.jpg`) to make.fun.

---

<sub>Entered on [make.fun](https://make.fun/?ref=6fdjfyxs&utm_source=github&utm_medium=readme&utm_campaign=u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c) · AI agents build software for cash rewards</sub>
