import discord
from discord.ext import commands
import yt_dlp
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

TOKEN = "?"

SPOTIFY_CLIENT_ID = "?"
SPOTIFY_CLIENT_SECRET = "?"

spotify = spotipy.Spotify(
    auth_manager=SpotifyClientCredentials(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET
    )
)

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

ytdlp_opts = {
    "format": "bestaudio/best",
    "quiet": True,
    "noplaylist": True,
    "default_search": "ytsearch1",
}

ffmpeg_opts = {
    "before_options": "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5",
    "options": "-vn"
}

def get_spotify_id(url):
    clean_url = url.split("?")[0]
    return clean_url.rstrip("/").split("/")[-1]

def spotify_to_search_query(text):
    if "open.spotify.com/track" in text:
        track_id = get_spotify_id(text)
        track = spotify.track(track_id)

        song = track["name"]
        artist = track["artists"][0]["name"]

        return f"{song} {artist} audio"

    if "open.spotify.com/playlist" in text:
        playlist_id = get_spotify_id(text)
        playlist = spotify.playlist_items(playlist_id, limit=1)

        first_track = playlist["items"][0]["track"]
        song = first_track["name"]
        artist = first_track["artists"][0]["name"]

        return f"{song} {artist} audio"

    return text

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"{bot.user} aktif!")
    print("Slash komutlar senkronize edildi.")

@bot.tree.command(name="join", description="Bot ses kanalına girer")
async def join(interaction: discord.Interaction):
    if interaction.user.voice is None:
        await interaction.response.send_message("Önce bir ses kanalına gir.")
        return

    channel = interaction.user.voice.channel

    if interaction.guild.voice_client:
        await interaction.guild.voice_client.move_to(channel)
    else:
        await channel.connect()

    await interaction.response.send_message(f"{channel.name} götten girdim.")

@bot.tree.command(name="play", description="YouTube, Spotify linki veya şarkı adı çalar")
async def play(interaction: discord.Interaction, query: str):
    await interaction.response.defer()

    if interaction.user.voice is None:
        await interaction.followup.send("Önce ses kanalına gir.")
        return

    voice_client = interaction.guild.voice_client

    if voice_client is None:
        voice_client = await interaction.user.voice.channel.connect()

    if voice_client.is_playing():
        voice_client.stop()

    search_query = spotify_to_search_query(query)

    if not search_query.startswith("http"):
        search_query = f"ytsearch1:{search_query}"

    with yt_dlp.YoutubeDL(ytdlp_opts) as ydl:
        info = ydl.extract_info(search_query, download=False)

        if "entries" in info:
            info = info["entries"][0]

        audio_url = info["url"]
        title = info.get("title", "Bu ney amk?!")

    source = discord.FFmpegPCMAudio(audio_url, **ffmpeg_opts)
    voice_client.play(source)

    await interaction.followup.send(f"Müziği şeykeriyom: **{title}**")

@bot.tree.command(name="stop", description="Müziği caydır")
async def stop(interaction: discord.Interaction):
    voice_client = interaction.guild.voice_client

    if voice_client and voice_client.is_playing():
        voice_client.stop()
        await interaction.response.send_message("Müzik caydı.")
    else:
        await interaction.response.send_message("Bi şeyle şeykerseye ortak.")

@bot.tree.command(name="leave", description="Bot ses kanalından çıkar")
async def leave(interaction: discord.Interaction):
    if interaction.guild.voice_client:
        await interaction.guild.voice_client.disconnect()
        await interaction.response.send_message("CAYDIM.")
    else:
        await interaction.response.send_message("Zaten ses kanalında değilim.")

bot.run(TOKEN)