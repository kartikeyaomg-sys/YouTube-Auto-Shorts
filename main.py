import os
import random
import tempfile
import textwrap
from datetime import datetime, timezone
from pathlib import Path

from google.auth.exceptions import RefreshError
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from gtts import gTTS
from moviepy.editor import AudioFileClip, ImageClip
from PIL import Image, ImageDraw, ImageFont


QUOTES = [
    "Zindagi me haar tab hoti hai jab tum maan lete ho, warna jeet pakki hai.",
    "Mehnat itni khamoshi se karo ki safalta shor macha de.",
    "Kal se behtar bano, kal ka tum aaj se aage hona chahiye.",
    "Aaj ka dard kal ki taqat banega, rukna mat.",
    "Sapne wo nahi jo neend me aaye, sapne wo hai jo neend na aane de.",
]

CAPTIONS = [
    "Aaj ka chhota sa reminder: {quote}",
    "Apne sapno ke liye aaj ek kadam aur badhao. {quote}",
    "Har nayi subah ek naya mauka hai. {quote}",
    "Khud par bharosa rakho aur aage badhte raho. {quote}",
    "Is baat ko yaad rakho: {quote}",
    "Aaj ki motivation, seedhe dil se: {quote}",
    "Rukna nahi, kyunki tumhari mehnat rang layegi. {quote}",
]

HASHTAG_SETS = [
    ["#HindiMotivation", "#SuccessMindset", "#DailyInspiration"],
    ["#MotivationalQuotes", "#NeverGiveUp", "#PositiveThinking"],
    ["#HindiQuotes", "#SelfBelief", "#KeepGoing"],
    ["#MotivationHindi", "#DreamBig", "#HardWork"],
    ["#Inspiration", "#LifeLessons", "#BelieveInYourself"],
    ["#SuccessQuotes", "#StayFocused", "#Hindi"],
    ["#DailyMotivation", "#Sapne", "#Mehnat"],
]


def get_credentials():
    required = ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
    missing = [name for name in required if not os.environ.get(name, "").strip()]
    if missing:
        names = ", ".join(missing)
        raise RuntimeError(
            f"Missing required GitHub Actions secrets: {names}. "
            "Add them under Settings > Secrets and variables > Actions."
        )

    return Credentials(
        None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"].strip(),
        client_id=os.environ["YT_CLIENT_ID"].strip(),
        client_secret=os.environ["YT_CLIENT_SECRET"].strip(),
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )


def daily_content(today):
    rng = random.Random(today.toordinal())
    quote = rng.choice(QUOTES)
    script = rng.choice(CAPTIONS).format(quote=quote)
    title = f"{quote[:60]} | Hindi Motivation {today:%d %b %Y} #Shorts"
    hashtags = HASHTAG_SETS[today.toordinal() % len(HASHTAG_SETS)]
    description = (
        f"{script}\n\n"
        f"{today:%A, %d %B %Y} ki nayi motivation video.\n\n"
        f"{' '.join(hashtags)} #Shorts"
    )
    return script, title[:100], description


def create_video(quote, output_dir):
    audio_path = output_dir / "voice.mp3"
    image_path = output_dir / "background.jpg"
    video_path = output_dir / "short.mp4"

    gTTS(text=quote, lang="hi", slow=False).save(str(audio_path))

    image = Image.new("RGB", (1080, 1920), color=(10, 10, 20))
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf", 60
        )
    except OSError:
        font = ImageFont.load_default()

    wrapped = "\n".join(textwrap.wrap(quote, width=20))
    draw.multiline_text((100, 800), wrapped, fill=(255, 215, 0), font=font, spacing=18)
    image.save(image_path)

    audio = AudioFileClip(str(audio_path))
    video = ImageClip(str(image_path)).set_duration(audio.duration).set_audio(audio)
    try:
        video.write_videofile(
            str(video_path),
            fps=24,
            codec="libx264",
            audio_codec="aac",
            logger=None,
        )
    finally:
        video.close()
        audio.close()
    return video_path


def upload_video(credentials, video_path, title, description):
    youtube = build("youtube", "v3", credentials=credentials, cache_discovery=False)
    request = youtube.videos().insert(
        part="snippet,status",
        body={
            "snippet": {
                "title": title,
                "description": description,
                "categoryId": "22",
            },
            "status": {"privacyStatus": "public", "madeForKids": False},
        },
        media_body=MediaFileUpload(
            str(video_path), mimetype="video/mp4", resumable=True, chunksize=8 * 1024 * 1024
        ),
    )

    response = None
    while response is None:
        _, response = request.next_chunk()
    return response["id"]


def main():
    credentials = get_credentials()
    today = datetime.now(timezone.utc).date()
    quote, title, description = daily_content(today)
    print(f"Creating today's Short: {title}")

    with tempfile.TemporaryDirectory() as temp_dir:
        video_path = create_video(quote, Path(temp_dir))
        video_id = upload_video(credentials, video_path, title, description)

    video_url = f"https://www.youtube.com/shorts/{video_id}"
    print(f"Upload Ho Gaya! {video_url}")
    output_file = os.environ.get("GITHUB_OUTPUT")
    if output_file:
        with open(output_file, "a", encoding="utf-8") as output:
            output.write(f"video_url={video_url}\n")


if __name__ == "__main__":
    try:
        main()
    except RefreshError as error:
        raise SystemExit(
            "YouTube OAuth refresh failed. Check YT_CLIENT_ID, YT_CLIENT_SECRET, "
            "and YT_REFRESH_TOKEN, then generate a fresh refresh token with "
            "the YouTube Data API upload scope."
        ) from error
    except HttpError as error:
        raise SystemExit(f"YouTube upload failed: {error}") from error
