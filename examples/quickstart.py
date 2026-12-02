"""YouTube Playlist Scraper: quickstart.

    export SCRAPIER_API_KEY=sk_live_...
    python examples/quickstart.py
"""
from scrapier_youtube_playlist import YoutubePlaylist

client = YoutubePlaylist()  # reads SCRAPIER_API_KEY

url = "https://www.youtube.com/playlist?list=PLObrtcm1Kw6Odq5ks2R3bbJUGVVwQF-vw"
print(client.playlist_info(url))

for video in client.playlist(url):
    if video["is_playable"]:
        print(video["position"], video["view_count_int"],
              video["title"][:50])
