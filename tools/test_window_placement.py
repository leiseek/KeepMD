"""Window placement: saved position restore, off-screen rejection, monitor-relative maximize, activation recovery.

No mouse input: positions come from --config settings, WM_SYSCOMMAND and SetWindowPos, so the suite is
stable while the desktop is in use. Runs once per monitor for the maximize checks."""
import ctypes as C
from ctypes import wintypes as W
import hashlib, json, subprocess, time
from test_gui import ROOT, OUT, u, windows, wait, activate

u.GetWindowRect.argtypes = [W.HWND, C.POINTER(W.RECT)]
u.GetSystemMetrics.argtypes = [C.c_int]
u.MonitorFromRect.argtypes = [C.POINTER(W.RECT), W.DWORD]
u.MonitorFromRect.restype = W.HMONITOR
u.MonitorFromWindow.argtypes = [W.HWND, W.DWORD]
u.MonitorFromWindow.restype = W.HMONITOR
u.GetMonitorInfoW.argtypes = [W.HMONITOR, C.c_void_p]
u.GetMonitorInfoW.restype = W.BOOL
u.SetWindowPos.argtypes = [W.HWND, W.HWND, C.c_int, C.c_int, C.c_int, C.c_int, W.UINT]
u.IsIconic.argtypes = [W.HWND]
u.IsZoomed.argtypes = [W.HWND]
u.GetShellWindow.restype = W.HWND
u.GetForegroundWindow.restype = W.HWND
MONITOR_CALLBACK = C.WINFUNCTYPE(W.BOOL, W.HMONITOR, W.HDC, C.POINTER(W.RECT), W.LPARAM)
u.EnumDisplayMonitors.argtypes = [W.HDC, C.c_void_p, MONITOR_CALLBACK, W.LPARAM]

class MONITOR(C.Structure):
    _fields_ = [('size', W.DWORD), ('monitor', W.RECT), ('work', W.RECT), ('flags', W.DWORD)]

SWP_NOZORDER, SWP_NOACTIVATE = 0x0004, 0x0010
SC_MAXIMIZE, SC_RESTORE = 0xF030, 0xF120

def rect(h):
    r = W.RECT()
    u.GetWindowRect(h, C.byref(r))
    return r.left, r.top, r.right, r.bottom

def monitors():
    found = []
    def collect(handle, _hdc, _rect, _l):
        m = MONITOR()
        m.size = C.sizeof(m)
        u.GetMonitorInfoW(handle, C.byref(m))
        found.append((m.work.left, m.work.top, m.work.right, m.work.bottom, bool(m.flags & 1)))
        return True
    u.EnumDisplayMonitors(None, None, MONITOR_CALLBACK(collect), 0)
    return found

def visible(r):
    # Same criterion as the application: a third of the window inside a monitor's work area.
    for left, top, right, bottom, _ in screens:
        if min(r[2], right) - max(r[0], left) >= (r[2] - r[0]) / 3 and \
           min(r[3], bottom) - max(r[1], top) >= (r[3] - r[1]) / 3:
            return True
    return False

def launch(settings):
    config = OUT / 'placement.ini'
    config.write_text('[Reader]\nVisual=0\nDark=0\n' + settings, encoding='utf-8')
    process = subprocess.Popen([str(ROOT / 'build/release/keepmd.exe'), str(ROOT / 'tests/fixtures/welcome.md'),
                                '--config', str(config)], cwd=ROOT)
    hwnd = wait(lambda: (windows(process.pid) or [None])[0])
    wait(lambda: rect(hwnd)[3] - rect(hwnd)[1] > 300)
    time.sleep(.6)
    return process, hwnd

def close(process, hwnd):
    u.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.terminate()
        process.wait(timeout=5)

screens = monitors()
vx, vy, vw, vh = (u.GetSystemMetrics(n) for n in (76, 77, 78, 79))
virtual = (vx, vy, vx + vw, vy + vh)
primary = next(m for m in screens if m[4])
checks = []

# A saved rectangle that only touches the edge of the virtual screen must fall back to the default position.
process, hwnd = launch(f'Maximized=0\nWindowX={virtual[2] - 20}\nWindowY=100\nWindowW=1060\nWindowH=820\n')
try:
    r = rect(hwnd)
    assert visible(r), r
    checks.append({'case': 'saved position barely touching the virtual screen edge is not restored', 'window': r})
finally:
    close(process, hwnd)

# A saved rectangle that is mostly below the work area must not come back under the taskbar.
process, hwnd = launch(f'Maximized=0\nWindowX=100\nWindowY={primary[3] - 60}\nWindowW=1060\nWindowH=820\n')
try:
    r = rect(hwnd)
    assert visible(r), r
    checks.append({'case': 'saved position mostly under the taskbar is not restored', 'window': r})
finally:
    close(process, hwnd)

# A valid position and size come back exactly.
prev_fg = u.GetForegroundWindow()
process, hwnd = launch('Maximized=0\nWindowX=120\nWindowY=90\nWindowW=900\nWindowH=700\n')
try:
    r = rect(hwnd)
    assert r[:2] == (120, 90), r
    checks.append({'case': 'valid saved position is restored exactly', 'window': r})
    # Activating a window that was pushed off-screen brings it back onto the nearest monitor.
    u.SetWindowPos(hwnd, None, virtual[2] - 15, 80, 900, 700, SWP_NOZORDER | SWP_NOACTIVATE)
    assert not visible(rect(hwnd))
    if u.GetForegroundWindow() == hwnd:
        activate(prev_fg or u.GetShellWindow())
        time.sleep(.3)
    for _ in range(5):
        activate(hwnd)
        time.sleep(.3)
        if u.GetForegroundWindow() == hwnd:
            break
    assert u.GetForegroundWindow() == hwnd, 'Activation did not take the foreground; no recovery exercised'
    wait(lambda: visible(rect(hwnd)), timeout=5)
    r = rect(hwnd)
    assert visible(r), r
    checks.append({'case': 'activating an off-screen window from the taskbar brings it back', 'window': r})
finally:
    close(process, hwnd)

for index, (left, top, right, bottom, _) in enumerate(screens):
    # Maximized=1 restores onto the monitor holding the saved position and lands exactly on its work area.
    process, hwnd = launch(f'Maximized=1\nWindowX={left + 200}\nWindowY={top + 100}\nWindowW=1000\nWindowH=700\n')
    try:
        wait(lambda: u.IsZoomed(hwnd))
        r = rect(hwnd)
        assert r == (left, top, right, bottom), (r, (left, top, right, bottom))
        checks.append({'case': f'Maximized=1 lands on the work area of monitor {index + 1}', 'window': r})
    finally:
        close(process, hwnd)
    # The caption buttons post SC_MAXIMIZE / SC_RESTORE; both keep the monitor-relative work area.
    process, hwnd = launch(f'Maximized=0\nWindowX={left + 200}\nWindowY={top + 100}\nWindowW=1000\nWindowH=700\n')
    try:
        normal = rect(hwnd)
        u.SendMessageW(hwnd, 0x0112, SC_MAXIMIZE, 0)
        wait(lambda: u.IsZoomed(hwnd))
        r = rect(hwnd)
        assert r == (left, top, right, bottom), (r, (left, top, right, bottom))
        u.SendMessageW(hwnd, 0x0112, SC_RESTORE, 0)
        wait(lambda: not u.IsZoomed(hwnd))
        time.sleep(.2)
        assert rect(hwnd) == normal, (rect(hwnd), normal)
        checks.append({'case': f'SC_MAXIMIZE and SC_RESTORE keep the work area of monitor {index + 1}',
                       'maximized': r, 'restored': normal})
    finally:
        close(process, hwnd)

result = {'exe_sha256': hashlib.sha256((ROOT / 'build/release/keepmd.exe').read_bytes()).hexdigest(),
          'monitors': [m[:4] for m in screens], 'checks': checks}
(ROOT / 'bench/results/placement-e2e.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, indent=2))
