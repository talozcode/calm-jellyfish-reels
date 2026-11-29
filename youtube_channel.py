"""Set the @calm_jellyfish channel page (Tal approved the wording 29/11/2026): description, keywords, country, language, banner.
Usage: python3 youtube_channel.py [banner.jpg]   (env from ~/.config/claude-vault/calmjellyfish-youtube.env)
channels.update replaces the whole brandingSettings part, so the current one is read first and only these fields change."""
import json, os, sys, urllib.request, urllib.parse
DESC = """A small piece of the deep sea, alive in real time. Made to ease stress and anxiety.

Glowing jellyfish drifting through deep blue water, with soft ambient music. A one minute Short every few hours, and longer videos to relax, study or fall asleep to.

The live aquarium, where you can touch the jellyfish, is free at https://calmjellyfish.com

Made by Tal Oz."""
KEYWORDS = ['jellyfish', 'jellyfish aquarium', 'relaxing video', 'calm', 'aquarium', 'ambient music', 'sleep', 'study', 'meditation',
            'mindfulness', 'stress relief', 'screensaver']
def tok():
    r = urllib.request.urlopen(urllib.request.Request('https://oauth2.googleapis.com/token', data=urllib.parse.urlencode({
        'client_id': os.environ['YT_CLIENT_ID'], 'client_secret': os.environ['YT_CLIENT_SECRET'],
        'refresh_token': os.environ['YT_REFRESH_TOKEN'], 'grant_type': 'refresh_token'}).encode()), timeout=60)
    return json.load(r)['access_token']
A = {'Authorization': 'Bearer ' + tok()}
def api(method, url, body=None, ctype='application/json'):
    data = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
    try: return json.load(urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers={**A, 'Content-Type': ctype}), timeout=300))
    except urllib.error.HTTPError as e: raise SystemExit(f'{method} {url.split("?")[0]} -> {e.code} {e.read().decode()[:600]}')
ch = api('GET', 'https://www.googleapis.com/youtube/v3/channels?part=brandingSettings&mine=true')['items'][0]
b = ch['brandingSettings']; c = b.setdefault('channel', {})
c['description'] = DESC
c['keywords'] = ' '.join(f'"{k}"' if ' ' in k else k for k in KEYWORDS)
c['defaultLanguage'] = 'en'
if len(sys.argv) > 1:
    up = api('POST', 'https://www.googleapis.com/upload/youtube/v3/channelBanners/insert?uploadType=media', open(sys.argv[1], 'rb').read(), 'image/jpeg')
    b.setdefault('image', {})['bannerExternalUrl'] = up['url']; print('banner uploaded')
r = api('PUT', 'https://www.googleapis.com/youtube/v3/channels?part=brandingSettings', {'id': ch['id'], 'brandingSettings': b})
print('updated:', r['brandingSettings']['channel'].get('keywords'), '| description', len(r['brandingSettings']['channel'].get('description', '')), 'chars')
