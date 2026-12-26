import os
import json
import requests
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

TG_TOKEN = os.environ["TELEGRAM_TOKEN"]
TG_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
YT_CLIENT_ID = os.environ["YT_CLIENT_ID"]
YT_CLIENT_SECRET = os.environ["YT_CLIENT_SECRET"]
YT_REFRESH_TOKEN = os.environ["YT_REFRESH_TOKEN"]

def check_telegram_approval():
    url = f"https://telegram.org{TG_TOKEN}/getUpdates"
    res = requests.get(url).json()
    updates = res.get("result", [])
    if not updates:
        return None
    
    last_update = updates[-1]
    requests.get(f"{url}?offset={last_update['update_id'] + 1}")
    
    callback = last_update.get("callback_query", {})
    if str(callback.get("message", {}).get("chat", {}).get("id")) == str(TG_CHAT_ID):
        return callback.get("data")
    return None

def upload_to_youtube():
    if not os.path.exists("ready_video.mp4") or not os.path.exists("pending_meta.json"):
        return

    with open("pending_meta.json") as f:
        meta = json.load(f)

    creds = Credentials(
        token=None,
        refresh_token=YT_REFRESH_TOKEN,
        token_uri="https://googleapis.com",
        client_id=YT_CLIENT_ID,
        client_secret=YT_CLIENT_SECRET
    )
    youtube = build("youtube", "v3", credentials=creds)

    request = youtube.videos().insert(
        part="snippet,status",
        body={
            "snippet": {
                "title": meta["title"],
                "description": meta["description"],
                "tags": ["psychology", "facts", "shorts", "usa"],
                "categoryId": "27"
            },
            "status": {"privacyStatus": "public"}
        },
        media_body=MediaFileUpload("ready_video.mp4", chunksize=-1, resumable=True)
    )
    response = request.execute()
    requests.post(f"https://telegram.org{TG_TOKEN}/sendMessage", data={
        "chat_id": TG_CHAT_ID,
        "text": f"🚀 Video Live on YouTube!\nhttps://youtube.com{response['id']}"
    })
    os.remove("ready_video.mp4")

if __name__ == "__main__":
    decision = check_telegram_approval()
    if decision == "APPROVE_YT":
        upload_to_youtube()
    elif decision == "REJECT_YT":
        requests.post(f"https://telegram.org{TG_TOKEN}/sendMessage", data={"chat_id": TG_CHAT_ID, "text": "🗑️ Video Rejected."})
