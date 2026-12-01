import array, datetime, math, os, re, subprocess, wave

RATE = 22050

def run(*args):
    subprocess.run(args, check=True)

with open('stories.txt', encoding='utf-8') as f:
    blocks = re.split(r'\n\s*\n', f.read().strip())
stories = [[l.strip() for l in b.splitlines() if l.strip()] for b in blocks]
number = os.environ.get('STORY', '').strip()
index = int(number) - 1 if number else datetime.date.today().toordinal() % len(stories)
lines = stories[index % len(stories)]

voice = array.array('h')
for text in lines:
    seconds = max(3, round(len(text.split()) * 0.4, 1))
    run('espeak-ng', '-v', 'en-us', '-s', '175', '-w', 'line.wav', text)
    run('ffmpeg', '-y', '-loglevel', 'error', '-i', 'line.wav', '-af', 'apad',
        '-t', str(seconds), '-ac', '1', '-ar', str(RATE), '-f', 's16le', 'line.raw')
    with open('line.raw', 'rb') as f:
        voice.frombytes(f.read())

# simple original background melody
notes = [262, 330, 392, 330, 220, 262, 330, 262, 175, 220, 262, 220, 196, 247, 294, 247]
step = int(RATE * 0.3)
for i in range(len(voice)):
    t = (i % step) / RATE
    freq = notes[(i // step) % len(notes)]
    tone = math.sin(2 * math.pi * freq * t) * min(1, t * 50) * math.exp(-6 * t)
    voice[i] = max(-32768, min(32767, int(voice[i] * 0.9 + tone * 3500)))

with wave.open('audio.wav', 'wb') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(RATE)
    w.writeframes(voice.tobytes())

run('ffmpeg', '-y', '-loglevel', 'error', '-i', 'video.mp4', '-i', 'audio.wav',
    '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-shortest', 'final.mp4')
os.replace('final.mp4', 'video.mp4')
print('Sound added')