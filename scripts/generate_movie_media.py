#!/usr/bin/env python3
"""
movie-phrases 1作品＝約25分（Part 1 日英聞き流し + Part 2 原語のみ復習）メディア一括生成エンジン

使い方:
  python3 scripts/generate_movie_media.py --lang en --slug the-shawshank-redemption --thumb-only
  python3 scripts/generate_movie_media.py --lang en --slug the-shawshank-redemption --audio-only
  python3 scripts/generate_movie_media.py --lang en --slug the-shawshank-redemption
"""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FFMPEG = "/Users/arasuke/.gemini/antigravity/bin/ffmpeg"
FFPROBE = "/Users/arasuke/.gemini/antigravity/bin/ffprobe"

REPO_ROOT = Path("/Users/arasuke/AntigravityProjects/01_プロジェクト/movie-phrases")
SYNC_ROOT = Path("/Users/arasuke/Sync/AntigravityProjects/movie-phrases")

VOICE_JA = "ja-JP-NanamiNeural"
LANG_VOICES: dict[str, dict[str, str]] = {
    "en": {"label": "🇺🇸 映画で覚えるリアル英語", "vf": "en-US-AvaMultilingualNeural", "vm": "en-US-AndrewMultilingualNeural"},
    "en-gb": {"label": "🇬🇧 イギリス映画で覚える英語", "vf": "en-GB-SoniaNeural", "vm": "en-GB-RyanNeural"},
    "ko": {"label": "🇰🇷 韓国映画で覚えるリアル韓国語", "vf": "ko-KR-SunHiNeural", "vm": "ko-KR-HyunsuMultilingualNeural"},
    "fr": {"label": "🇫🇷 フランス映画で覚えるリアル仏語", "vf": "fr-FR-DeniseNeural", "vm": "fr-FR-HenriNeural"},
    "zh-hk": {"label": "🇭🇰 香港映画で覚える広東語", "vf": "zh-HK-HiuMaanNeural", "vm": "zh-HK-WanLungNeural"},
    "hi": {"label": "🇮🇳 インド映画で覚えるヒンディー語", "vf": "hi-IN-SwaraNeural", "vm": "hi-IN-MadhurNeural"},
}

FONT_JA_BOLD = "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc"
FONT_JA_REG = "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc"
FONT_EN_BOLD = "/System/Library/Fonts/Avenir Next.ttc"

WIDTH = 1920
HEIGHT = 1080


def load_font(path: str, size: int, index: int = 0) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, size=size, index=index)
    except Exception:
        return ImageFont.load_default()


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def create_gradient_bg(size: tuple[int, int], c1: str, c2: str) -> Image.Image:
    w, h = size
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    img = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / max(1, h - 1)
        r = int(r1 + (r2 - r1) * t)
        g = int(g1 + (g2 - g1) * t)
        b = int(b1 + (b2 - b1) * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))
    return img


def render_thumbnail(data: dict, lang: str, slug: str, out_path: Path) -> None:
    movie = data["movie"]
    cover_candidate = SYNC_ROOT / "assets" / "covers" / f"{lang}-{slug}.png"
    if cover_candidate.exists():
        base = Image.open(cover_candidate).convert("RGB").resize((1280, 720), Image.Resampling.LANCZOS)
    else:
        c1, c2 = movie.get("bgGradient", ["#09111f", "#1e3a5f"])
        base = create_gradient_bg((1280, 720), c1, c2)

    # 左側ネガティブスペースに文字可読性用の暗幕グラデーションを重ねる
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    for x in range(820):
        alpha = int(215 * max(0.0, 1.0 - (x / 820.0) ** 1.3))
        odraw.line([(x, 0), (x, 720)], fill=(6, 9, 15, alpha))
    img = Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)

    accent = hex_to_rgb(movie.get("accentColor", "#f59e0b"))
    badge_text = LANG_VOICES.get(lang, LANG_VOICES["en"])["label"]

    f_badge = load_font(FONT_JA_BOLD, 28)
    f_title = load_font(FONT_JA_BOLD, 74)
    f_orig = load_font(FONT_EN_BOLD, 30, index=2)
    f_sub = load_font(FONT_JA_BOLD, 32)
    f_pill = load_font(FONT_JA_BOLD, 24)

    # 上段バッジ
    draw.rounded_rectangle([(56, 56), (480, 108)], radius=24, fill=accent)
    draw.text((80, 67), badge_text, fill=(14, 16, 20), font=f_badge)

    # メインタイトル（折り返し対応）
    title_lines = textwrap.wrap(movie["titleJa"], width=9)
    y = 152
    for line in title_lines:
        draw.text((56, y), line, fill=(255, 255, 255), font=f_title)
        y += 90

    # 原題＋年号
    draw.text((58, y + 8), f'{movie["titleOriginal"]} ({movie["year"]})', fill=(210, 220, 235), font=f_orig)

    # サブコピー
    draw.text((58, y + 66), "日常で使える厳選80フレーズ｜約25分聞き流し", fill=accent, font=f_sub)

    # 下段ピル
    draw.rounded_rectangle([(56, 610), (326, 662)], radius=14, fill=(25, 32, 48), outline=accent, width=2)
    draw.text((76, 623), "Part 1 日英聞き流し", fill=(255, 255, 255), font=f_pill)

    draw.rounded_rectangle([(344, 610), (632, 662)], radius=14, fill=(25, 32, 48), outline=(148, 163, 184), width=2)
    draw.text((364, 623), "Part 2 原語のみ復習", fill=(226, 232, 240), font=f_pill)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")
    print(f"[THUMB] Saved: {out_path}")


async def synth_tts(text: str, voice: str, out_mp3: Path, max_retries: int = 8) -> None:
    import edge_tts

    if out_mp3.exists() and out_mp3.stat().st_size > 500:
        return

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    last_err: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            communicate = edge_tts.Communicate(text=text, voice=voice)
            await asyncio.wait_for(communicate.save(str(out_mp3)), timeout=25.0)
            if out_mp3.exists() and out_mp3.stat().st_size > 500:
                await asyncio.sleep(0.25)
                return
        except Exception as err:
            last_err = err
            wait_sec = min(15.0, 2.0 * attempt)
            print(f"[TTS retry {attempt}/{max_retries}] {voice}: {type(err).__name__} -> wait {wait_sec:.1f}s", flush=True)
            out_mp3.unlink(missing_ok=True)
            await asyncio.sleep(wait_sec)
    raise RuntimeError(f"TTS failed after {max_retries} attempts for voice={voice}: {last_err}")


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def make_silence(duration_sec: float, out_wav: Path) -> None:
    subprocess.run(
        [
            FFMPEG, "-y", "-f", "lavfi",
            "-i", "anullsrc=r=44100:cl=stereo",
            "-t", f"{duration_sec:.3f}",
            "-c:a", "pcm_s16le",
            str(out_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def normalize_to_wav(src_mp3: Path, out_wav: Path, target_lufs: float) -> None:
    subprocess.run(
        [
            FFMPEG, "-y", "-i", str(src_mp3),
            "-af", f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11",
            "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le",
            str(out_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def format_timestamp(sec: float) -> str:
    s = max(0, int(round(sec)))
    m, s = divmod(s, 60)
    return f"{m:02d}:{s:02d}"


async def build_audio_and_timeline(data: dict, lang: str, slug: str, out_dir: Path) -> tuple[Path, Path, Path]:
    voices = LANG_VOICES.get(lang, LANG_VOICES["en"])
    phrases = data["phrases"]
    chapters = {c["id"]: c for c in data["chapters"]}

    out_dir.mkdir(parents=True, exist_ok=True)
    mp3_out = out_dir / f"{slug}_full_25min.mp3"
    timeline_out = out_dir / f"{slug}_timeline.json"
    chapters_out = out_dir / f"{slug}_chapters.txt"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        cache_dir = Path(tempfile.gettempdir()) / "movie-phrases-tts-cache" / lang / slug
        cache_dir.mkdir(parents=True, exist_ok=True)
        sil_045 = tmp_dir / "sil_045.wav"
        sil_065 = tmp_dir / "sil_065.wav"
        sil_120 = tmp_dir / "sil_120.wav"
        sil_150 = tmp_dir / "sil_150.wav"
        sil_200 = tmp_dir / "sil_200.wav"
        make_silence(0.45, sil_045)
        make_silence(0.65, sil_065)
        make_silence(1.20, sil_120)
        make_silence(1.50, sil_150)
        make_silence(2.00, sil_200)

        # TTS事前合成（一時キャッシュ活用＋直列・安定リトライ対応）
        clips: dict[str, dict[str, Path]] = {}
        for idx, p in enumerate(phrases, 1):
            pid = p["id"]
            p_a_mp3 = cache_dir / f"{pid}_a.mp3"
            p_b_mp3 = cache_dir / f"{pid}_b.mp3"
            p_j_mp3 = cache_dir / f"{pid}_j.mp3"
            await synth_tts(p["text"], voices["vf"], p_a_mp3)
            await synth_tts(p["text"], voices["vm"], p_b_mp3)
            await synth_tts(p["ja"], VOICE_JA, p_j_mp3)

            p_a_wav = tmp_dir / f"{pid}_a.wav"
            p_b_wav = tmp_dir / f"{pid}_b.wav"
            p_j_wav = tmp_dir / f"{pid}_j.wav"
            normalize_to_wav(p_a_mp3, p_a_wav, -15.0)
            normalize_to_wav(p_b_mp3, p_b_wav, -15.0)
            normalize_to_wav(p_j_mp3, p_j_wav, -21.0)
            clips[pid] = {"a": p_a_wav, "b": p_b_wav, "j": p_j_wav}
            if idx % 10 == 0 or idx == len(phrases):
                print(f"[TTS] Synthesized {idx}/{len(phrases)}", flush=True)

        concat_files: list[Path] = []
        timeline: list[dict] = []
        yt_chapters: list[str] = []
        cursor = 0.0
        seen_chapters: set[str] = set()

        def append_wav(w: Path) -> None:
            nonlocal cursor
            concat_files.append(w)
            cursor += probe_duration(w)

        # Part 1: 日英聞き流し (原語A -> 日本語 -> 原語B -> 原語A)
        for p in phrases:
            ch_id = p["chapter"]
            if ch_id not in seen_chapters:
                seen_chapters.add(ch_id)
                ch_idx = len(seen_chapters)
                ch_title = chapters[ch_id]["title"]
                yt_chapters.append(f"{format_timestamp(cursor)} Part 1｜Ch.{ch_idx} {ch_title}")

            start_t = cursor
            c = clips[p["id"]]
            append_wav(c["a"])
            append_wav(sil_045)
            append_wav(c["j"])
            append_wav(sil_045)
            append_wav(c["b"])
            append_wav(sil_065)
            append_wav(c["a"])
            append_wav(sil_120)
            timeline.append({
                "part": 1,
                "id": p["id"],
                "chapter": ch_id,
                "text": p["text"],
                "ja": p["ja"],
                "start": round(start_t, 3),
                "end": round(cursor, 3),
            })

        append_wav(sil_200)

        # Part 2: 原語のみ復習・シャドーイング (原語A -> 1.5s -> 原語B)
        yt_chapters.append(f"{format_timestamp(cursor)} Part 2｜原語のみ復習・シャドーイング（80選通し）")
        for p in phrases:
            start_t = cursor
            c = clips[p["id"]]
            append_wav(c["a"])
            append_wav(sil_150)
            append_wav(c["b"])
            append_wav(sil_120)
            timeline.append({
                "part": 2,
                "id": p["id"],
                "chapter": p["chapter"],
                "text": p["text"],
                "ja": p["ja"],
                "start": round(start_t, 3),
                "end": round(cursor, 3),
            })

        list_txt = tmp_dir / "concat.txt"
        list_txt.write_text("\n".join(f"file '{f}'" for f in concat_files), encoding="utf-8")

        subprocess.run(
            [
                FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", str(list_txt),
                "-c:a", "libmp3lame", "-b:a", "192k",
                str(mp3_out),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        # Web配信用（Cloudflare Pages 25MB上限内に収まる 96k MP3）もリポジトリに書き出し
        web_mp3_dir = REPO_ROOT / "audio" / lang
        web_mp3_dir.mkdir(parents=True, exist_ok=True)
        web_mp3_out = web_mp3_dir / f"{slug}_full.mp3"
        subprocess.run(
            [
                FFMPEG, "-y", "-i", str(mp3_out),
                "-c:a", "libmp3lame", "-b:a", "96k",
                str(web_mp3_out),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        print(f"[WEB AUDIO] Saved: {web_mp3_out} ({web_mp3_out.stat().st_size / (1024 * 1024):.1f} MB)", flush=True)

    timeline_out.write_text(json.dumps({"duration": round(cursor, 2), "segments": timeline}, ensure_ascii=False, indent=2), encoding="utf-8")
    chapters_out.write_text("\n".join(yt_chapters) + "\n", encoding="utf-8")
    print(f"[AUDIO] Saved: {mp3_out} ({format_timestamp(cursor)})")
    print(f"[CHAPTERS] Saved: {chapters_out}")
    return mp3_out, timeline_out, chapters_out


def main() -> None:
    parser = argparse.ArgumentParser(description="movie-phrases 25分2部構成メディア生成")
    parser.add_argument("--lang", default="en")
    parser.add_argument("--slug", required=True)
    parser.add_argument("--thumb-only", action="store_true", help="サムネイルPNGのみ生成")
    parser.add_argument("--audio-only", action="store_true", help="音声MP3とチャプターのみ生成")
    args = parser.parse_args()

    json_path = REPO_ROOT / "data" / args.lang / f"{args.slug}.json"
    if not json_path.exists():
        raise FileNotFoundError(f"JSON not found: {json_path}")

    data = json.loads(json_path.read_text(encoding="utf-8"))
    out_dir = SYNC_ROOT / "output" / args.lang / args.slug

    thumb_out = out_dir / f"{args.slug}_thumbnail.png"
    render_thumbnail(data, args.lang, args.slug, thumb_out)

    if args.thumb_only:
        return

    asyncio.run(build_audio_and_timeline(data, args.lang, args.slug, out_dir))


if __name__ == "__main__":
    main()
