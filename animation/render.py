"""CLI wrapper to render or preview NetStats ManimGL (3b1b/manim) scenes."""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import List

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ANIMATION_DIR = PROJECT_ROOT / "animation"
SCENES_FILE = ANIMATION_DIR / "scenes.py"
CONFIG_FILE = ANIMATION_DIR / "custom_config.yml"
VENV_MANIMGL = PROJECT_ROOT / ".venv" / "bin" / "manimgl"

AVAILABLE_SCENES = [
    "NetStatsFullExplainer",
    "IntroScene",
    "KernelHooksScene",
    "AtomicCountersScene",
    "SamplingTimerScene",
    "CharDeviceBridgeScene",
    "FullStackPipelineScene",
]


def resolve_manimgl() -> str:
    """Return the manimgl executable from .venv if present, otherwise PATH."""
    if VENV_MANIMGL.exists():
        return str(VENV_MANIMGL)
    return "manimgl"


def build_command(scene: str, quality: str, preview: bool, gif: bool) -> List[str]:
    """Build the manimgl invocation command."""
    cmd = [
        resolve_manimgl(),
        str(SCENES_FILE),
        scene,
        "--config_file",
        str(CONFIG_FILE),
    ]

    if quality == "low":
        cmd.append("-l")
    elif quality == "medium":
        cmd.append("-m")
    elif quality == "hd":
        cmd.append("--hd")

    if not preview:
        cmd.append("-w")
    if gif:
        cmd.append("-i")

    return cmd


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render or preview NetStats 3b1b/manim (ManimGL) explainer animations."
    )
    parser.add_argument(
        "scene",
        nargs="?",
        default="NetStatsFullExplainer",
        choices=AVAILABLE_SCENES,
        help="Scene class to render (default: NetStatsFullExplainer).",
    )
    parser.add_argument(
        "--quality",
        choices=["low", "medium", "hd"],
        default="medium",
        help="Output quality: low (480p), medium (720p), hd (1080p).",
    )
    parser.add_argument(
        "--preview",
        action="store_true",
        help="Launch interactive OpenGL preview window instead of writing a video file.",
    )
    parser.add_argument(
        "--gif",
        action="store_true",
        help="Also export as GIF.",
    )
    parser.add_argument(
        "--voice",
        default="en-US-AndrewMultilingualNeural",
        help="edge-tts neural voice name (default: en-US-AndrewMultilingualNeural).",
    )
    parser.add_argument(
        "--rate",
        default="+0%",
        help="Narration speaking rate adjustment, e.g. +10%% or -5%% (default: +0%%).",
    )
    parser.add_argument(
        "--no-voice",
        action="store_true",
        help="Disable AI voiceover and render a silent animation.",
    )
    args = parser.parse_args()

    env = os.environ.copy()
    existing_py_path = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{PROJECT_ROOT}:{existing_py_path}" if existing_py_path else str(PROJECT_ROOT)
    env["NETSTATS_VOICE_ENABLED"] = "0" if args.no_voice else "1"
    env["NETSTATS_VOICE"] = args.voice
    env["NETSTATS_VOICE_RATE"] = args.rate

    cmd = build_command(args.scene, args.quality, args.preview, args.gif)
    print(f"Running: {' '.join(cmd)}")
    completed = subprocess.run(cmd, cwd=str(PROJECT_ROOT), env=env, check=False)
    return completed.returncode


if __name__ == "__main__":
    sys.exit(main())
