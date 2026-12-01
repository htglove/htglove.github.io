#!/usr/bin/env python3
"""글마다 공유 썸네일(1200x630)을 만든다.
사용: python3 tools/make_og.py            (썸네일 없는 글만 생성)
      python3 tools/make_og.py --all      (전부 다시 생성)
결과: assets/og/<slug>.png, 글 front matter 에 image: 줄을 넣는다.
"""
import glob, os, re, sys, hashlib
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIRS = ["/usr/share/fonts/opentype/noto", "/usr/share/fonts/truetype/noto", "C:/Windows/Fonts"]
FONT_NAMES = [("NotoSansCJK-Bold.ttc", 1), ("NotoSansCJK-Black.ttc", 1), ("NotoSansCJK-Regular.ttc", 1), ("malgunbd.ttf", 0), ("malgun.ttf", 0)]
# 분류별 배경·강조색 (같은 느낌이 반복되지 않게 분류마다, 글마다 조금씩 달라진다)
THEMES = {
    "휴대폰 구매": [((13, 27, 62), (255, 138, 61)), ((24, 34, 84), (255, 196, 61))],
    "통신 생활": [((8, 54, 61), (94, 234, 212)), ((16, 60, 44), (163, 230, 53))],
    "IT·통신 뉴스": [((52, 16, 60), (244, 114, 182)), ((60, 22, 22), (251, 146, 60))],
    "지역": [((12, 42, 82), (96, 165, 250)), ((30, 27, 75), (165, 180, 252))],
}

def font(size):
    for d in FONT_DIRS:
        for name, idx in FONT_NAMES:
            p = os.path.join(d, name)
            if os.path.exists(p):
                return ImageFont.truetype(p, size, index=idx)
    raise SystemExit("한글 글꼴을 찾지 못했습니다 (Noto Sans CJK 또는 맑은 고딕 필요)")

def wrap(draw, text, f, width):
    lines, cur = [], ""
    for word in text.split(" "):
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=f) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

def render(title, label, kind, out):
    seed = int(hashlib.md5(title.encode("utf-8")).hexdigest(), 16)
    bg, accent = THEMES[kind][seed % len(THEMES[kind])]
    W, H = 1200, 630
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    # 배경 무늬: 글마다 위치가 다른 원 두 개
    light = tuple(min(255, c + 22) for c in bg)
    cx, cy = 820 + seed % 300, 80 + (seed >> 8) % 200
    d.ellipse((cx - 260, cy - 260, cx + 260, cy + 260), fill=light)
    cx2, cy2 = 60 + (seed >> 16) % 240, 520 + (seed >> 24) % 120
    d.ellipse((cx2 - 170, cy2 - 170, cx2 + 170, cy2 + 170), fill=light)
    d.rectangle((0, 0, 18, H), fill=accent)
    # 분류 라벨
    lf = font(34)
    lw = d.textlength(label, font=lf)
    d.rounded_rectangle((80, 84, 80 + lw + 52, 84 + 62), radius=31, outline=accent, width=3)
    d.text((80 + 26, 84 + 8), label, font=lf, fill=accent)
    # 제목 (길이에 맞춰 크기 조절)
    for size in (86, 76, 66, 58):
        tf = font(size)
        lines = wrap(d, title, tf, W - 170)
        if len(lines) <= 3:
            break
    y = 200
    for ln in lines:
        d.text((80, y), ln, font=tf, fill=(255, 255, 255))
        y += int(size * 1.32)
    d.text((80, H - 92), "올댓폰 휴대폰 정보 블로그", font=font(32), fill=(210, 216, 230))
    im.save(out, optimize=True)

def main():
    redo = "--all" in sys.argv
    os.makedirs(os.path.join(ROOT, "assets", "og"), exist_ok=True)
    made = 0
    for p in sorted(glob.glob(os.path.join(ROOT, "_posts", "*.md"))):
        slug = os.path.basename(p)[11:-3]
        text = open(p, encoding="utf-8").read()
        head = text.split("---", 2)[1]
        get = lambda k: (re.search(r'^%s:\s*"?(.*?)"?\s*$' % k, head, re.M) or [None, ""])[1]
        title, cat, region = get("title"), get("category"), get("region")
        rel = "/assets/og/%s.png" % slug
        out = os.path.join(ROOT, rel.lstrip("/"))
        if redo or not os.path.exists(out):
            label = (region + " 휴대폰 성지") if region else cat
            kind = "지역" if region else (cat if cat in THEMES else "휴대폰 구매")
            render(title, label, kind, out)
            made += 1
        if not re.search(r"^image:", head, re.M):
            text = re.sub(r"^(description:.*)$", r"\1\nimage: %s" % rel, text, count=1, flags=re.M)
            open(p, "w", encoding="utf-8").write(text)
    print("썸네일 %d개 생성" % made)

if __name__ == "__main__":
    main()
