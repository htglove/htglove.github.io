# -*- coding: utf-8 -*-
"""cutebell 카페 예약 작업 등록 (관리자 권한 PowerShell 에서 실행)
  py C:\\autowin_cutebell\\schedule_setup.py
- 작업 이름 CutebellAuto, 매일 cafe_config.json 의 window_start 에 run_cafe_queue.py 실행
- 폰안파 작업(CafeAuto·CafeRank)은 건드리지 않음"""
import json, os, subprocess, sys
BASE = r"C:\autowin_cutebell"
try:
    sys.path.insert(0, BASE)
    import cafe_sync
    cafe_sync.update_app()
except Exception as e:
    print("업데이트 확인 실패:", e)
cfg = json.load(open(os.path.join(BASE, "cafe_config.json"), encoding="utf-8"))
py = sys.executable
if py.lower().endswith("pythonw.exe"):
    py = py[:-11] + "python.exe"
print("파이썬 위치:", py)
ps = f"""
$a = New-ScheduledTaskAction -Execute '{py}' -Argument '"{os.path.join(BASE, "run_cafe_queue.py")}"' -WorkingDirectory '{BASE}'
$t = New-ScheduledTaskTrigger -Daily -At '{cfg["window_start"]}'
$s = New-ScheduledTaskSettingsSet -WakeToRun -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 6)
$p = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\\$env:USERNAME" -LogonType Interactive -RunLevel Highest
Register-ScheduledTask -TaskName 'CutebellAuto' -Action $a -Trigger $t -Settings $s -Principal $p -Force | Out-Null
"""
r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                   capture_output=True, text=True, encoding="utf-8", errors="ignore")
if r.returncode == 0:
    print(f"\n ===== SCHEDULE OK : 매일 {cfg['window_start']} ~ {cfg['window_end']} 사이 랜덤으로 {cfg['count']}개 (cutebell) =====")
else:
    print(r.stderr[:500])
    print("\n SCHEDULE FAILED - PowerShell 을 '관리자 권한으로 실행'해서 다시 해 보시고, 안 되면 이 화면을 Claude에게 보여 주세요")
