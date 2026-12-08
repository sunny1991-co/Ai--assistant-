# Sahayak Music Studio — prototype

Standalone Python client for a self-hosted ACE-Step 1.5 REST server (not the acemusic.ai consumer account). See https://github.com/ACE-Music/ACE-Step-1.5/blob/main/docs/en/API.md for server installation and API. No API key is stored in this repository.

From this directory:
```sh
python -m unittest -v
export ACE_STEP_URL=http://127.0.0.1:8001
# Set ACE_STEP_API_KEY only if your own server requires it.
python ace_client.py --genre bhakti --lyrics lyrics.txt --duration 60 --output song.mp3
```
Adjust the URL to your actual server port. Use a private server or HTTPS and authenticated access when remote. Do not expose a GPU server publicly without access control.

The six presets are initial heuristics, not validated music chart research. Lyrics are supplied as a UTF-8 file; an automatic lyric writer is not yet wired up. Offline tests mock the API. A real GPU endpoint, native-language listening review (Hindi/Punjabi/Haryanvi), pronunciation and voice/music balance checks, MP3 playback, and Android integration are required before release. This does not provide free unlimited GPU or integrate the consumer ACE website. MP4 animation is not included in this prototype.
