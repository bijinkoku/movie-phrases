#!/usr/bin/env python3
"""
movie-phrases Full HD（1920x1080）25分聞き流し動画レンダラー
- 入力:
  - data/<lang>/<slug>.json
  - output/<lang>/<slug>/<slug>_full_25min.mp3
  - output/<lang>/<slug>/<slug>_timeline.json
  - assets/covers/<lang>-<slug>.png
- 出力:
  - output/<lang>/<slug>/<slug>_full_25min.mp4
"""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FFMPEG = "/Users/arasuke/.gemini/antigravity/bin/ffmpeg"
REPO_ROOT = Path("/Users/arasuke/AntigravityProjects/01_プロジェクト/movie-phrases")
SYNC_ROOT = Path("/Users/arasuke/Sync/AntigravityProjects/movie-phrases")

FONT_JA_BOLD = "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc"
FONT_JA_REG = "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc"
FONT_EN_BOLD = "/System/Library/Fonts/Avenir Next.ttc"
FONT_KO_BOLD = "/System/Library/Fonts/AppleSDGothicNeo.ttc"
FONT_CJK_BOLD = "/System/Library/Fonts/STHeiti Medium.ttc"
FONT_HI_BOLD = "/System/Library/Fonts/Kohinoor.ttc"

W, H = 1920, 1080


def load_font(path: str, size: int, index: int = 0) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size=size, index=index)
    except Exception:
        return ImageFont.load_default()


def get_lang_font_and_wrap(lang: str) -> tuple[ImageFont.FreeTypeFont, int]:
    if lang == "ko":
        return load_font(FONT_KO_BOLD, 68, index=6), 20
    if lang in ("zh-hk", "zh-tw", "zh-cn"):
        return load_font(FONT_CJK_BOLD, 68, index=0), 18
    if lang == "hi":
        return load_font(FONT_HI_BOLD, 62, index=0), 26
    return load_font(FONT_EN_BOLD, 74, index=0), 34


def wrap_by_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int, max_lines: int = 3) -> list[str]:
    words = text.split(" ") if " " in text and len(text.split(" ")) > 1 else list(text)
    sep = " " if " " in text and len(text.split(" ")) > 1 else ""
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur}{sep}{w}" if cur else w
        bb = draw.textbbox((0, 0), cand, font=font)
        if (bb[2] - bb[0]) <= max_w:
            cur = cand
        else:
            if cur:
                lines.append(cur)
            cur = w
            if len(lines) >= max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    elif cur and len(lines) == max_lines and lines:
        lines[-1] = lines[-1][:-1] + "…"
    return lines


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def build_base_bg(lang: str, slug: str, bg_gradient: list[str]) -> Image.Image:
    cover = SYNC_ROOT / "assets" / "covers" / f"{lang}-{slug}.png"
    if cover.exists():
        im = Image.open(cover).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
        im = im.filter(ImageFilter.GaussianBlur(radius=6))
        dark = Image.new("RGBA", (W, H), (8, 12, 20, 175))
        return Image.alpha_composite(im.convert("RGBA"), dark).convert("RGB")
    r1, g1, b1 = hex_to_rgb(bg_gradient[0])
    return Image.new("RGB", (W, H), (r1, g1, b1))


def render_video(lang: str, slug: str) -> Path:
    data = json.loads((REPO_ROOT / "data" / lang / f"{slug}.json").read_text(encoding="utf-8"))
    movie = data["movie"]
    chapters = {c["id"]: c for c in data["chapters"]}
    out_dir = SYNC_ROOT / "output" / lang / slug
    mp3_path = out_dir / f"{slug}_full_25min.mp3"
    tl_path = out_dir / f"{slug}_timeline.json"
    mp4_path = out_dir / f"{slug}_full_25min.mp4"

    tl = json.loads(tl_path.read_text(encoding="utf-8"))
    total_dur = float(tl["duration"])
    segments = tl["segments"]

    base = build_base_bg(lang, slug, movie.get("bgGradient", ["#0b0d12", "#1e293b"]))
    accent = hex_to_rgb(movie.get("accentColor", "#f59e0b"))

    f_part = load_font(FONT_JA_BOLD, 30)
    f_ch = load_font(FONT_JA_BOLD, 34)
    f_en, _ = get_lang_font_and_wrap(lang)
    f_ja = load_font(FONT_JA_BOLD, 46)
    f_meta = load_font(FONT_JA_REG, 28)

    with tempfile.TemporaryDirectory(prefix=f"mp_vid_{slug}_") as tmp:
        tmp_dir = Path(tmp)
        concat_lines: list[str] = []
        n_seg = len(segments)

        for idx, seg in enumerate(segments):
            dur = max(0.5, float(seg["end"]) - float(seg["start"]))
            if idx == n_seg - 1:
                dur = max(dur, total_dur - float(seg["start"]))
            img = base.copy()
            draw = ImageDraw.Draw(img)

            part = seg["part"]
            part_label = "Part 1｜日英聞き流し" if part == 1 else "Part 2｜原語のみ復習・シャドーイング"
            ch = chapters.get(seg["chapter"], {})
            ch_title = ch.get("title", "")

            # 上部バー
            draw.rounded_rectangle([(84, 68), (540 if part == 1 else 680, 124)], radius=24, fill=accent)
            draw.text((110, 80), part_label, font=f_part, fill=(14, 16, 20))
            draw.text((84, 148), f'🎬 {movie["titleJa"]}  ／  {ch_title}', font=f_ch, fill=(220, 228, 240))

            # 中央カード
            draw.rounded_rectangle([(84, 240), (W - 84, 860)], radius=28, fill=(14, 19, 30), outline=(55, 68, 92), width=2)

            # メインテキスト（ピクセル幅ベースの折り返し）
            en_lines = wrap_by_width(draw, seg["text"], f_en, max_w=W - 260, max_lines=3)
            y = 350 if part == 1 else 440
            for line in en_lines[:3]:
                bb = draw.textbbox((0, 0), line, font=f_en)
                lw = bb[2] - bb[0]
                draw.text(((W - lw) // 2, y), line, font=f_en, fill=(255, 255, 255))
                y += 96

            # 日本語訳（Part 1は白・Part 2は控えめガイド）
            ja_lines = wrap_by_width(draw, seg["ja"], f_ja, max_w=W - 280, max_lines=2)
            jy = y + 48
            ja_col = (240, 232, 205) if part == 1 else (120, 134, 158)
            for line in ja_lines[:2]:
                bb = draw.textbbox((0, 0), line, font=f_ja)
                lw = bb[2] - bb[0]
                draw.text(((W - lw) // 2, jy), line, font=f_ja, fill=ja_col)
                jy += 64

            # 進捗バー
            progress = (idx + 1) / max(1, n_seg)
            draw.rounded_rectangle([(84, 940), (W - 84, 956)], radius=8, fill=(40, 50, 68))
            draw.rounded_rectangle([(84, 940), (84 + int((W - 168) * progress), 956)], radius=8, fill=accent)
            draw.text((84, 976), f'{movie["titleOriginal"]} ({movie["year"]})  •  {idx % 80 + 1} / 80', font=f_meta, fill=(165, 178, 198))

            frame_path = tmp_dir / f"seg_{idx:04d}.jpg"
            img.save(frame_path, "JPEG", quality=90)
            concat_lines.append(f"file '{frame_path}'")
            concat_lines.append(f"duration {dur:.3f}")

        # concat demuxer は末尾フレームをもう一度書く仕様
        concat_lines.append(f"file '{tmp_dir / f'seg_{n_seg - 1:04d}.jpg'}'")
        concat_txt = tmp_dir / "frames.txt"
        concat_txt.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

        subprocess.run(
            [
                FFMPEG, "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_txt),
                "-i", str(mp3_path),
                "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage",
                "-r", "2", "-pix_fmt", "yuv420p", "-crf", "23",
                "-c:a", "aac", "-b:a", "192k",
                "-movflags", "+faststart", "-shortest",
                str(mp4_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    mb = mp4_path.stat().st_size / (1024 * 1024)
    print(f"[VIDEO] Saved: {mp4_path} ({mb:.1f} MB)", flush=True)
    return mp4_path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="en")
    ap.add_argument("--slug", required=True)
    args = ap.parse_args()
    render_video(args.lang, args.slug)


if __name__ == "__main__":
    main()
