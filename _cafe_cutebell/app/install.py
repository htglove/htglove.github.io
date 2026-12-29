# -*- coding: utf-8 -*-
"""cutebell 카페 자동 글쓰기 설치 (한 번만)
관리자 권한 PowerShell 에서 아래 한 줄 실행:
  py -c "import urllib.request as u;exec(u.urlopen('https://raw.githubusercontent.com/htglove/htglove.github.io/main/_cafe_cutebell/app/install.py').read().decode('utf-8'))"
- C:\\autowin_cutebell 폴더를 만들고 프로그램 파일을 받음
- 작업 스케줄러에 CutebellAuto 등록
- 폰안파 프로그램(C:\\autowin)은 고치지 않고, 그 전용 크롬 창·로그인만 같이 씀"""
import hashlib, json, os, subprocess, sys, time, urllib.parse, urllib.request
BASE = r"C:\autowin_cutebell"
RAW = "https://raw.githubusercontent.com/htglove/htglove.github.io/main/_cafe_cutebell/app/"


def get(url):
    with urllib.request.urlopen(url + "?t=" + str(int(time.time())), timeout=30) as r:
        return r.read()


if not os.path.exists(r"C:\autowin\windows.json"):
    sys.exit("[멈춤] C:\\autowin\\windows.json 이 없습니다. 폰안파 카페 프로그램이 있는 PC에서 실행해 주세요.")
os.makedirs(os.path.join(BASE, "cafe_posts"), exist_ok=True)
man = json.loads(get(RAW + "manifest.json").decode("utf-8"))
for name, sha in man["files"].items():
    data = get(RAW + urllib.parse.quote(name))
    if hashlib.sha256(data).hexdigest() != sha:
        sys.exit(f"[멈춤] 받은 파일 내용이 목록과 다릅니다: {name} (잠시 뒤 다시 실행)")
    open(os.path.join(BASE, name), "wb").write(data)
    print("받음:", name)
subprocess.run([sys.executable, os.path.join(BASE, "schedule_setup.py")], cwd=BASE)
print("\n설치 끝. 시험: py C:\\autowin_cutebell\\post_cafe.py <글폴더>  (확인 모드, 등록은 직접 누름)")
