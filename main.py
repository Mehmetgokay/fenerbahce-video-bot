
import os
import asyncio
import subprocess
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont
from edge_tts import Communicate

# İlk test için örnek haber metni
HABER_BASLIGI = "FENERBAHÇE GÜNDEMİ"

HABER_METNI = (
    "Fenerbahçe gündeminde bugün sıcak gelişmeler yaşanıyor. "
    "Sarı-lacivertli takımın gündemindeki gelişmeleri takip ediyoruz. "
    "Bu video, otomasyon sisteminin ilk denemesi için hazırlanmıştır."
)

OUTPUT_AUDIO = "ses.mp3"
OUTPUT_IMAGE = "arka_plan.png"
OUTPUT_VIDEO = "fenerbahce_gundem.mp4"

VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 24


def font_yukle(boyut, kalin=False):
    if kalin:
        yol = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    else:
        yol = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

    try:
        return ImageFont.truetype(yol, boyut)
    except OSError:
        return ImageFont.load_default()


def metni_satirlara_bol(metin, font, maksimum_genislik, draw):
    kelimeler = metin.split()
    satirlar = []
    mevcut_satir = ""

    for kelime in kelimeler:
        deneme = f"{mevcut_satir} {kelime}".strip()
        bbox = draw.textbbox((0, 0), deneme, font=font)

        if bbox[2] - bbox[0] <= maksimum_genislik:
            mevcut_satir = deneme
        else:
            if mevcut_satir:
                satirlar.append(mevcut_satir)
            mevcut_satir = kelime

    if mevcut_satir:
        satirlar.append(mevcut_satir)

    return satirlar


def arka_plan_olustur():
    print("Fenerbahçe temalı görsel hazırlanıyor...")

    image = Image.new(
        "RGB",
        (VIDEO_WIDTH, VIDEO_HEIGHT),
        (8, 18, 48)
    )

    draw = ImageDraw.Draw(image)

    # Sarı-lacivert tasarım
    draw.rectangle(
        (0, 0, VIDEO_WIDTH, 28),
        fill=(255, 214, 0)
    )

    draw.polygon(
        [(0, 0), (420, 0), (0, 520)],
        fill=(15, 42, 92)
    )

    draw.polygon(
        [
            (VIDEO_WIDTH, VIDEO_HEIGHT),
            (650, VIDEO_HEIGHT),
            (VIDEO_WIDTH, 1450)
        ],
        fill=(15, 42, 92)
    )

    draw.rounded_rectangle(
        (70, 160, 1010, 1760),
        radius=44,
        outline=(255, 214, 0),
        width=5
    )

    label_font = font_yukle(34, True)
    title_font = font_yukle(76, True)
    body_font = font_yukle(48, False)
    footer_font = font_yukle(30, True)

    # Üst başlık
    draw.rounded_rectangle(
        (130, 250, 950, 330),
        radius=24,
        fill=(255, 214, 0)
    )

    label = "SARI-LACİVERT GÜNDEM"
    bbox = draw.textbbox((0, 0), label, font=label_font)
    label_width = bbox[2] - bbox[0]

    draw.text(
        ((VIDEO_WIDTH - label_width) / 2, 269),
        label,
        font=label_font,
        fill=(8, 18, 48)
    )

    # Ana başlık
    y = 440

    for line in ["FENERBAHÇE", "GÜNDEMİ"]:
        bbox = draw.textbbox((0, 0), line, font=title_font)
        line_width = bbox[2] - bbox[0]

        draw.text(
            ((VIDEO_WIDTH - line_width) / 2, y),
            line,
            font=title_font,
            fill=(255, 255, 255)
        )

        y += 105

    draw.rounded_rectangle(
        (180, 690, 900, 700),
        radius=5,
        fill=(255, 214, 0)
    )

    # Haber metni
    lines = metni_satirlara_bol(
        HABER_METNI,
        body_font,
        770,
        draw
    )

    line_height = 76
    text_block_height = len(lines) * line_height

    start_y = max(
        830,
        (VIDEO_HEIGHT - text_block_height) // 2
    )

    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=body_font)
        line_width = bbox[2] - bbox[0]

        draw.text(
            ((VIDEO_WIDTH - line_width) / 2, start_y),
            line,
            font=body_font,
            fill=(240, 243, 250)
        )

        start_y += line_height

    # Alt yazı
    footer = "FENERBAHÇE HABER / OTOMATİK VİDEO"
    bbox = draw.textbbox((0, 0), footer, font=footer_font)
    footer_width = bbox[2] - bbox[0]

    draw.text(
        ((VIDEO_WIDTH - footer_width) / 2, 1630),
        footer,
        font=footer_font,
        fill=(255, 214, 0)
    )

    image.save(OUTPUT_IMAGE)

    print("Görsel hazır.")


async def ses_uret():
    print("Türkçe seslendirme hazırlanıyor...")

    communicate = Communicate(
        HABER_METNI,
        "tr-TR-AhmetNeural"
    )

    await communicate.save(OUTPUT_AUDIO)

    print("Seslendirme hazır.")


def video_olustur():
    print("Video oluşturuluyor...")

    komut = [
        "ffmpeg",
        "-y",
        "-loop", "1",
        "-framerate", str(FPS),
        "-i", OUTPUT_IMAGE,
        "-i", OUTPUT_AUDIO,
        "-c:v", "libx264",
        "-tune", "stillimage",
        "-pix_fmt", "yuv420p",
        "-r", str(FPS),
        "-c:a", "aac",
        "-b:a", "128k",
        "-shortest",
        "-movflags", "+faststart",
        OUTPUT_VIDEO
    ]

    subprocess.run(komut, check=True)

    print("Video hazır: " + OUTPUT_VIDEO)


def telegrama_gonder():
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")

    if not bot_token or not chat_id:
        raise RuntimeError(
            "Telegram bilgileri bulunamadı. "
            "GitHub Secrets ayarlarını kontrol et."
        )

    print("Video Telegram'a gönderiliyor...")

    url = f"https://api.telegram.org/bot{bot_token}/sendVideo"

    with open(OUTPUT_VIDEO, "rb") as video_file:
        response = requests.post(
            url,
            data={
                "chat_id": chat_id,
                "caption": "Fenerbahçe gündem videosu"
            },
            files={
                "video": video_file
            },
            timeout=120
        )

    if not response.ok:
        raise RuntimeError(
            f"Telegram gönderim hatası: {response.text}"
        )

    print("Video Telegram'a başarıyla gönderildi!")


def main():
    if not Path("/usr/bin/ffmpeg").exists():
        kontrol = subprocess.run(
            ["bash", "-lc", "command -v ffmpeg"],
            capture_output=True
        )

        if kontrol.returncode != 0:
            raise RuntimeError("FFmpeg bulunamadı.")

    arka_plan_olustur()

    asyncio.run(ses_uret())

    video_olustur()

    telegrama_gonder()


if __name__ == "__main__":
    main()
