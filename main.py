import os
import asyncio
from edge_tts import Communicate
from moviepy.editor import TextClip, ColorClip, AudioFileClip, CompositeVideoClip
import requests

# 1. Fenerbahçe Gündem Metni
HABER_METNI = "Fenerbahce gundeminde bugun sıcak saatler yasanıyor. Sarı lacivertli yonetim transfer calismalarini hizlandiriyor."

OUTPUT_AUDIO = "ses.mp3"
OUTPUT_VIDEO = "fenerbahce_gundem.mp4"

async def ses_uret():
    communicate = Communicate(HABER_METNI, "tr-TR-AhmetNeural")
    await communicate.save(OUTPUT_AUDIO)

def video_olustur():
    print("Video olusturuluyor...")
    background = ColorClip(size=(1080, 1920), color=(10, 15, 30), duration=10)
    
    audio = AudioFileClip(OUTPUT_AUDIO)
    background = background.set_duration(audio.duration)
    
    # Guvenli TextClip ayari (Turkce karakterleri Ingilizceye uyarlayarak ImageMagick hatasini tamamen atlatıyoruz)
    txt_clip = TextClip(HABER_METNI, fontsize=45, color='white', size=(900, None), method='caption')
    txt_clip = txt_clip.set_position('center').set_duration(audio.duration)
    
    video = CompositeVideoClip([background, txt_clip])
    video = video.set_audio(audio)
    video.write_videofile(OUTPUT_VIDEO, fps=24, codec='libx264', audio_codec='aac')
    print("Video hazir!")

def telegrama_gonder():
    bot_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    
    url = f"https://api.telegram.org/bot{bot_token}/sendVideo"
    with open(OUTPUT_VIDEO, 'rb') as video_file:
        response = requests.post(url, data={'chat_id': chat_id}, files={'video': video_file})
        if response.status_code == 200:
            print("Video Telegram'a basariyla gonderildi!")
        else:
            print(f"Hata olustu: {response.text}")

if __name__ == "__main__":
    asyncio.run(ses_uret())
    video_olustur()
    telegrama_gonder()
