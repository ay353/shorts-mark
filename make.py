import datetime, os, random, re, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
INK = (25, 25, 40)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
F = lambda s: ImageFont.truetype(FONT, s)
SKIES = [(120,190,245),(255,205,140),(240,180,215),(150,225,190),(250,150,120),(110,100,160)]
SHIRTS = [(235,100,90),(70,140,230),(250,185,50),(90,180,130),(160,100,210)]

def person(d, x, y, color, mood):
    d.ellipse([x-130, y+330, x+130, y+380], fill=(60,60,70))
    for lx in (-55, 25):
        d.rounded_rectangle([x+lx, y+240, x+lx+30, y+355], 15, fill=INK)
    d.ellipse([x-120, y, x+120, y+290], fill=color, outline=INK, width=8)
    d.ellipse([x-100, y-190, x+100, y+10], fill=(255,214,170), outline=INK, width=8)
    r = 20 if mood == 'shock' else 12
    for ex in (-38, 38):
        d.ellipse([x+ex-r, y-115-r, x+ex+r, y-115+r], fill=INK)
    if mood == 'shock':
        d.ellipse([x-25, y-75, x+25, y-20], fill=INK)
    elif mood == 'sad':
        d.arc([x-45, y-55, x+45, y+15], 200, 340, fill=INK, width=9)
    else:
        d.arc([x-48, y-100, x+48, y-35], 20, 160, fill=INK, width=9)

def battery(d, x, y, pct):
    d.rounded_rectangle([x-95, y-180, x+95, y+180], 36, fill=(235,240,250), outline=INK, width=14)
    d.rounded_rectangle([x-58, y-90, x+58, y+80], 14, outline=INK, width=8)
    color = (40,190,90) if pct > 40 else (225,55,55)
    d.rectangle([x-46, y+68-146*pct/100, x+46, y+68], fill=color)
    d.text((x, y+130), f'{pct}%', font=F(44), fill=INK, anchor='mm')

def wrap(d, text, font, width):
    lines = ['']
    for word in text.split():
        new = (lines[-1] + ' ' + word).strip()
        if d.textlength(new, font=font) <= width or not lines[-1]:
            lines[-1] = new
        else:
            lines.append(word)
    return lines

def draw(text, rng, path):
    im = Image.new('RGB', (W, H), rng.choice(SKIES))
    d = ImageDraw.Draw(im)
    for x in (20, 250, 500, 720, 920):
        h = rng.randint(280, 540)
        d.rectangle([x, 1330-h, x+170, 1330], fill=(90,95,130))
        for wy in range(1370-h, 1290, 90):
            for wx in (x+30, x+100):
                d.rectangle([wx, wy, wx+40, wy+45], fill=(250,230,150))
    d.rectangle([0, 1330, W, H], fill=rng.choice([(90,170,90),(110,110,130),(70,60,90)]))
    low = text.lower()
    mood = 'shock' if re.search(r'shock|scream|!', low) else 'sad' if re.search(r'sad|cried|alone|lost', low) else 'ok'
    spots = rng.choice([[540], [300, 780], [210, 540, 870]])
    for x in spots:
        person(d, x, 1150, rng.choice(SHIRTS), mood)
    if 'battery' in low or 'phone' in low:
        m = re.search(r'(\d+)%', low)
        battery(d, 540, 760, min(int(m.group(1)), 100) if m else 100)
    font = F(60)
    lines = wrap(d, text, font, 880)
    d.rounded_rectangle([50, 160, 1030, 230 + len(lines)*88], 40, fill='white', outline=INK, width=8)
    for i, line in enumerate(lines):
        d.text((540, 239 + i*88), line, font=font, fill=INK, anchor='mm')
    im.save(path)

def main():
    with open('stories.txt', encoding='utf-8') as f:
        blocks = re.split(r'\n\s*\n', f.read().strip())
    stories = [[l.strip() for l in b.splitlines() if l.strip()] for b in blocks]
    number = os.environ.get('STORY', '').strip()
    index = int(number) - 1 if number else datetime.date.today().toordinal() % len(stories)
    index %= len(stories)
    rng = random.Random(index)
    with tempfile.TemporaryDirectory() as tmp:
        names = []
        for i, text in enumerate(stories[index]):
            png, mp4 = f'{tmp}/{i}.png', f'{tmp}/{i}.mp4'
            draw(text, rng, png)
            seconds = max(3, round(len(text.split()) * 0.4, 1))
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', png,
                '-vf', f'format=yuv420p,loop=-1:1,trim=duration={seconds}',
                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', mp4], check=True)
            names.append(f"file '{mp4}'\n")
        with open(f'{tmp}/list.txt', 'w') as f:
            f.writelines(names)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0',
            '-i', f'{tmp}/list.txt', '-c', 'copy', 'video.mp4'], check=True)
    print(f'Story {index+1} of {len(stories)} -> video.mp4')

main()