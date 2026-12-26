import os
import json
import asyncio
import requests
import google.generativeai as genai
import edge_tts
from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips

GEMINI_KEY = os.environ["GEMINI_API_KEY"]
PEXELS_KEY = os.environ["PEXELS_API_KEY"]
YT_API_KEY = os.environ["YOUTUBE_API_KEY"]
TG_TOKEN = os.environ["TELEGRAM_TOKEN"]
TG_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

genai.configure(api_key=GEMINI_KEY)

def get_viral_topic():
    url = f"https://googleapis.com{YT_API_KEY}"
    res = requests.get(url).json()
    titles = [item["snippet"]["title"] for item in res.get("items", [])]
    return titles[0] if titles else "3 Dark Psychology Tricks Used Everyday"

def generate_script(viral_ref):
    model = genai.GenerativeModel("gemini-1.5-flash")
    prompt = (
        f"Look at this viral US YouTube video title: '{viral_ref}'. "
        "Create a brand new, original 45-second YouTube Shorts script (around 95 words) on a similar "
        "Human Psychology or Social Behavior topic for a US audience. "
        "Start with a shocking 3-second hook. "
        "Return ONLY valid JSON in this exact format: "
        '{"title": "Catchy US Title #shorts", "description": "Engaging description with #psychology #shorts", "script": "Spoken narration only"}'
    )
    res = model.generate_content(prompt).text.strip()
    res = res.replace("```json", "").replace("```", "").strip()
    return json.loads(res)

async def create_voiceover(text, output_audio="voice.mp3"):
    communicate = edge_tts.Communicate(text, "en-US-ChristopherNeural")
    await communicate.save(output_audio)

def create_video(audio_path="voice.mp3", final_path="ready_video.mp4"):
    headers = {"Authorization": PEXELS_KEY}
    res = requests.get("https://pexels.com", headers=headers).json()
    video_url = res["videos"][0]["video_files"][0]["link"]
    with open("bg.mp4", "wb") as f:
        f.write(requests.get(video_url).content)

    audio = AudioFileClip(audio_path)
    video = VideoFileClip("bg.mp4").without_audio()
    loops = int(audio.duration // video.duration) + 1
    final_clip = concatenate_videoclips([video] * loops).subclip(0, audio.duration).set_audio(audio)
    final_clip.write_videofile(final_path, fps=24, codec="libx264", audio_codec="aac")

def send_telegram_approval(video_path, meta):
    with open("pending_meta.json", "w") as f:
        json.dump(meta, f)

    url = f"https://telegram.org{TG_TOKEN}/sendVideo"
    keyboard = {
        "inline_keyboard": [[
            {"text": "✅ Approve & Upload", "callback_data": "APPROVE_YT"},
            {"text": "❌ Reject", "callback_data": "REJECT_YT"}
        ]]
    }
    caption = f"🔥 Viral Topic Found!\n\n📌 Title: {meta['title']}\n\n📝 Script:\n{meta['script'][:700]}"
    with open(video_path, "rb") as v:
        requests.post(url, data={"chat_id": TG_CHAT_ID, "caption": caption, "reply_markup": json.dumps(keyboard)}, files={"video": v})

if __name__ == "__main__":
    topic = get_viral_topic()
    meta = generate_script(topic)
    asyncio.run(create_voiceover(meta["script"]))
    create_video()
    send_telegram_approval("ready_video.mp4", meta)
