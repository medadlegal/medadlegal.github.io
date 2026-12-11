"""فحص ملف الفيديو نفسه: الأبعاد، الصوت، الكارت الختامي."""
import os
import subprocess

import pytest

from longform import config as config_mod, videogate

CFG = config_mod.load()


def make_clip(path, width, height, seconds=2.0, audio=True):
    args = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
            "-i", "color=c=0xFBF6EC:s=%dx%d:d=%.1f:r=30" % (width, height, seconds)]
    if audio:
        args += ["-f", "lavfi", "-i", "sine=frequency=440:duration=%.1f" % seconds,
                 "-c:a", "aac", "-b:a", "128k"]
    args += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-shortest", path]
    subprocess.run(args, check=True)
    return path


@pytest.fixture
def cfg():
    data = config_mod.load()
    data["gates"] = dict(data["gates"], min_size_mb=0.01, min_endcard_ssim=0.0)
    data["long"] = dict(data["long"], min_seconds=1, max_seconds=20)
    data["short"] = dict(data["short"], min_seconds=1, max_seconds=20)
    return data


def test_missing_file_is_reported(tmp_path, cfg):
    result = videogate.check_file(str(tmp_path / "nope.mp4"), "long", cfg)
    assert not result["ok"]
    assert any("مش موجود" in e for e in result["errors"])


def test_wrong_dimensions_are_reported(tmp_path, cfg):
    path = make_clip(str(tmp_path / "v.mp4"), 640, 360)
    result = videogate.check_file(path, "long", cfg)
    assert any("أبعاد" in e for e in result["errors"])


def test_silent_audio_is_reported(tmp_path, cfg):
    path = make_clip(str(tmp_path / "s.mp4"), 1920, 1080)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
                    "-i", "color=c=0xFBF6EC:s=1920x1080:d=2:r=30", "-f", "lavfi",
                    "-i", "anullsrc=r=48000:cl=stereo", "-t", "2", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", path], check=True)
    result = videogate.check_file(path, "long", cfg)
    assert any("واطي" in e or "صامت" in e for e in result["errors"])


def test_dims_and_duration_are_read(tmp_path, cfg):
    path = make_clip(str(tmp_path / "ok.mp4"), 1920, 1080, seconds=3.0)
    assert videogate.dims(path) == (1920, 1080)
    assert 2.5 < videogate.duration(path) < 3.5
    assert videogate.has_audio(path)
    checks = videogate.check_file(path, "long", cfg)["checks"]
    assert checks["dims"] == "1920x1080"
    assert checks["last_frame_rgb"] is not None
