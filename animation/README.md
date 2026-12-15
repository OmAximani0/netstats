# NetStats Explainer Animation (`3b1b/manim` / ManimGL)

Animated technical walkthrough of how **NetStats** works — starting deep inside the Linux kernel module (`netstats.ko`) and expanding out to the CLI, Python backend, and live web dashboard.

Built with [3b1b/manim (ManimGL)](https://github.com/3b1b/manim) using Pango `Text` + OpenGL vector shapes (no LaTeX installation required).

## Available Scenes

| Scene | Focus |
|---|---|
| `NetStatsFullExplainer` | Complete 6-chapter end-to-end video (default) |
| `IntroScene` | Chapter 1: User Space vs. Kernel Space |
| `KernelHooksScene` | Chapter 2: `netstats_main.c` & `netstats_netfilter.c` (`LOCAL_IN` / `LOCAL_OUT`) |
| `AtomicCountersScene` | Chapter 3: `netstats_stats.c` (`atomic64_t` multi-core counters) |
| `SamplingTimerScene` | Chapter 4: `netstats_timer.c` (`timer_list`, PPS/BPS math, wait queue) |
| `CharDeviceBridgeScene` | Chapter 5: `netstats_device.c` & `netstats_uapi.h` (`/dev/netstats`, IOCTLs) |
| `FullStackPipelineScene` | Chapter 6: `tools/`, `backend/`, and `dashboard/` end-to-end flow |

## Setup (Virtual Environment)

System libraries required on Ubuntu/Debian for `manimpango`:

```bash
sudo apt-get install -y libpango1.0-dev libcairo2-dev pkg-config ffmpeg
```

Install Python dependencies into the project `.venv`:

```bash
.venv/bin/pip install -r animation/requirements.txt
```

## Rendering & Previewing

Render the full explainer video with free AI voiceover (720p):

```bash
.venv/bin/python animation/render.py
```

Choose a different neural voice, adjust speaking speed, or render silently:

```bash
.venv/bin/python animation/render.py --voice en-US-ChristopherNeural --rate +5%
.venv/bin/python animation/render.py --voice en-GB-RyanNeural
.venv/bin/python animation/render.py --no-voice
```

Render at 1080p HD or render a single chapter:

```bash
.venv/bin/python animation/render.py NetStatsFullExplainer --quality hd
.venv/bin/python animation/render.py KernelHooksScene --quality low
```

Launch interactive OpenGL preview window:

```bash
.venv/bin/python animation/render.py KernelHooksScene --preview
```

Rendered `.mp4` files are written to `animation/videos/` and cached `.mp3` clips to `animation/sounds/`.
