# -*- coding: utf-8 -*-
"""cutebell 카페 글 매일 자동 실행 (cafe_config.json 의 시간대·개수 사용)
cafe_posts 안의 폴더를 이름 순서로, 아직 안 올린 것부터 하나씩 올립니다.
'_' 로 시작, '업로드완료.txt' 또는 '보류.txt' 가 있는 폴더는 건너뜀.
"""
import json, os, random, subprocess, sys, time
sys.path.insert(0, r"C:\autowin_cutebell")
BASE = r"C:\autowin_cutebell"
SHARED = r"C:\autowin"   # 전용 창 열기 파일은 폰안파 프로그램 것을 같이 씀
POSTS = os.path.join(BASE, "cafe_posts")
LOG = os.path.join(BASE, "cafe_log.txt")


def log(msg):
    line = time.strftime("%Y-%m-%d %H:%M ") + msg
    print(line)
    open(LOG, "a", encoding="utf-8").write(line + "\n")


def minutes(hhmm):
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m


def pick_times(win, n, gap):
    if n <= 0:
        return []
    if win < gap * (n - 1):
        gap = win // max(n - 1, 1)
    free = max(win - gap * (n - 1), 0)
    base = sorted(random.randint(0, free) for _ in range(n))
    return [b + gap * i for i, b in enumerate(base)]


def next_job():
    if not os.path.isdir(POSTS):
        return None
    for d in sorted(os.listdir(POSTS)):
        p = os.path.join(POSTS, d)
        if (os.path.isdir(p) and not d.startswith("_")
                and os.path.exists(os.path.join(p, "post.json"))
                and not os.path.exists(os.path.join(p, "업로드완료.txt"))
                and not os.path.exists(os.path.join(p, "보류.txt"))
                and not os.path.exists(os.path.join(p, "_실패.txt"))):
            return d
    return None


def pick_board(cfg):
    """올린 글이 가장 적은 게시판부터 (게시판별 비교 시험용으로 고르게 돌림)"""
    boards = cfg.get("boards") or []
    if not boards:
        return ""
    cnt = {b: 0 for b in boards}
    for d in os.listdir(POSTS):
        f = os.path.join(POSTS, d, "업로드완료.txt")
        if os.path.exists(f):
            try:
                b = json.load(open(f, encoding="utf-8")).get("board")
                if b in cnt:
                    cnt[b] += 1
            except Exception:
                pass
    low = min(cnt.values())
    return random.choice([b for b in boards if cnt[b] == low])


BUSY = ("C:\\autowin\\post_cafe.py", "cafe_rank_check.py", "blog_top_posts.py", "post_blog.py", "upload_clip.py", "make_clip.py", "make_voice_clip.py", "blog_stats.py", "keyword_research.py")


def busy():
    """폰안파 카페·블로그·클립 프로그램이 크롬창을 쓰는 중이면 True"""
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command",
                              "Get-CimInstance Win32_Process | Select-Object -ExpandProperty CommandLine"],
                             capture_output=True, text=True, encoding="utf-8", errors="ignore", timeout=60).stdout
        return any(b in out for b in BUSY)
    except Exception:
        return False


def wait_free(max_min=120):
    t0 = time.time()
    while busy() and time.time() - t0 < max_min * 60:
        log("다른 자동 작업(폰안파 카페·블로그·클립) 실행 중 → 3분 뒤 다시 확인")
        time.sleep(180)


def open_window():
    """전용 창이 없으면 띄움 (PC마다 이름이 달라서 둘 다 확인)"""
    import urllib.request
    try:
        urllib.request.urlopen("http://127.0.0.1:9222/json/version", timeout=2)
        return
    except Exception:
        pass
    for b in ("2_open_window.bat", "2_네이버창_열기.bat"):
        p = os.path.join(SHARED, b)
        if os.path.exists(p):
            subprocess.run(["cmd", "/c", p], cwd=SHARED)
            time.sleep(8)
            return


def post_one(cfg):
    name = next_job()
    if name:
        wait_free()
    if not name:
        log("올릴 카페 글이 없습니다 (cafe_posts 비어 있음)")
        return False
    open_window()
    p = json.load(open(os.path.join(POSTS, name, "post.json"), encoding="utf-8"))
    board = p.get("board") or pick_board(cfg)
    log(f"시작: {name} -> 게시판 '{board}'")
    r = subprocess.run([sys.executable, os.path.join(BASE, "post_cafe.py"), os.path.join(POSTS, name), "--auto", "--board", board])
    if r.returncode:
        log(f"실패: {name} -> cafe_posts\\{name}\\_log 확인")
        open(os.path.join(POSTS, name, "_실패.txt"), "w", encoding="utf-8").write(str(r.returncode))
        return False   # 실패하면 그날은 멈춤 (같은 오류 반복 방지)
    log(f"완료: {name}")
    return True


def fix_schedule(cfg):
    """작업 스케줄러 CutebellAuto 시작 시각이 설정과 다르면 맞춤"""
    tn, st = "CutebellAuto", cfg["window_start"]
    try:
        raw = subprocess.run(["schtasks", "/query", "/tn", tn, "/xml"], capture_output=True).stdout or b""
        xml = ""
        for enc in ("utf-16", "utf-8", "cp949"):
            try:
                xml = raw.decode(enc)
                if "StartBoundary" in xml:
                    break
            except Exception:
                continue
        if f"T{st}:00" in xml or not xml:
            return
        r = subprocess.run(["schtasks", "/change", "/tn", tn, "/st", st], capture_output=True)
        log(f"예약 시각 변경: {tn} -> {st} ({'성공' if r.returncode == 0 else '실패: schedule_setup.py 를 관리자 권한으로 다시 실행해 주세요'})")
    except Exception as e:
        log(f"예약 시각 확인 실패: {e}")


def main():
    log(f"시작 (파이썬: {sys.executable})")
    cfg = json.load(open(os.path.join(BASE, "cafe_config.json"), encoding="utf-8"))
    try:
        import cafe_sync
        upd = cafe_sync.update_app()
        if upd:
            log(f"프로그램 {upd}개 업데이트됨 → 새 버전으로 다시 시작")
            sys.exit(subprocess.run([sys.executable] + sys.argv).returncode)
        got = cafe_sync.sync()
        log(f"새 글 {got}개 받음")
    except Exception as e:
        log(f"새 글 받기 실패: {e}")
    cfg = json.load(open(os.path.join(BASE, "cafe_config.json"), encoding="utf-8"))
    fix_schedule(cfg)
    from datetime import datetime, timedelta
    now = datetime.now()
    ws = datetime.combine(now.date(), datetime.strptime(cfg["window_start"], "%H:%M").time())
    we = datetime.combine(now.date(), datetime.strptime(cfg["window_end"], "%H:%M").time())
    if we <= ws:
        we += timedelta(days=1)
    # 블로그 발행 시간(avoid)을 피해서, 남은 시간대 안에서 랜덤 시각 고르기
    start_dt = max(now, ws) if now < we else now
    end_dt = we if now < we else now + (we - ws)
    avoid = []
    for a in cfg.get("avoid", []):
        s, e = a.split("-")
        avoid.append((datetime.combine(now.date(), datetime.strptime(s, "%H:%M").time()),
                      datetime.combine(now.date(), datetime.strptime(e, "%H:%M").time())))
    slots = []
    t = start_dt
    while t < end_dt:
        if not any(s <= t < e for s, e in avoid):
            slots.append(t)
        t += timedelta(minutes=1)
    n = min(int(cfg.get("count", 3)), len(slots))
    gap = int(cfg.get("min_gap_minutes", 45))
    times = []
    for g in (gap, gap // 2, 10, 1):
        for _ in range(800):
            pick = sorted(random.sample(slots, n)) if n else []
            if all((b - a).total_seconds() >= g * 60 for a, b in zip(pick, pick[1:])):
                times = pick
                break
        if times or not n:
            break
    start = now.timestamp()
    plan = [max(0, (x - now).total_seconds() / 60) for x in times]
    log("오늘 cutebell 글 시각: " + ", ".join(x.strftime("%H:%M") for x in times))
    for m in plan:
        while time.time() < start + m * 60:
            time.sleep(min(60, max(1, start + m * 60 - time.time())))
        if not post_one(cfg):
            break


if __name__ == "__main__":
    main()
