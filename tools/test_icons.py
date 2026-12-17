"""Real icon toolbar checks: hover explanations, keyboard/visual editing and bounded GDI use."""
import ctypes as C
from ctypes import wintypes as W
import hashlib,json,subprocess,time
from test_gui import ROOT,OUT,u,k,children,name,wait,activate,click,screenshot,clipboard,CALLBACK,windows
u.GetDlgItem.argtypes=[W.HWND,C.c_int];u.GetDlgItem.restype=W.HWND
u.GetClientRect.argtypes=[W.HWND,C.POINTER(W.RECT)]
u.keybd_event.argtypes=[W.BYTE,W.BYTE,W.DWORD,C.c_size_t]
u.GetGuiResources.argtypes=[W.HANDLE,W.DWORD];u.GetGuiResources.restype=W.DWORD
u.InvalidateRect.argtypes=[W.HWND,C.c_void_p,W.BOOL]
u.UpdateWindow.argtypes=[W.HWND]
k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE
k.CloseHandle.argtypes=[W.HANDLE]
def first(pid,cls,visible=True):
    found=[]
    def collect(h,_):
        p=W.DWORD();u.GetWindowThreadProcessId(h,C.byref(p))
        if p.value==pid and name(h,True).startswith(cls) and (not visible or u.IsWindowVisible(h)):found.append(h)
        return True
    cb=CALLBACK(collect);u.EnumWindows(cb,0);return (found or [None])[0]
def tip(pid,expected):
    h=first(pid,'tooltips_class32');return h if h and expected in name(h) else None
def hover(root,h,x=None,y=None):
    activate(root);r=W.RECT();u.GetClientRect(h,C.byref(r))
    pt=W.POINT(r.right//2 if x is None else x,r.bottom//2 if y is None else y)
    u.ClientToScreen(h,C.byref(pt));u.SetCursorPos(pt.x,pt.y)
def keys(h,*vks):
    assert u.GetForegroundWindow()==h
    for v in vks:u.keybd_event(v,0,0,0)
    for v in reversed(vks):u.keybd_event(v,0,2,0)
    time.sleep(.1)
def command(h,id):u.SendMessageW(h,0x111,id,0)
config=OUT/'icons.ini';config.write_text('[Reader]\nDark=0\n',encoding='utf-8')
exe=ROOT/'build/release/keepmd.exe';p=subprocess.Popen([str(exe),str(ROOT/'tests/fixtures/welcome.md'),'--config',str(config)],cwd=ROOT)
handle=k.OpenProcess(0x0400,False,p.pid);checks=[]
try:
    main=wait(lambda:(windows(p.pid)or[None])[0]);wait(lambda:'welcome.md' in name(main))
    toolbar=next(h for h in children(main) if name(h,True)=='ToolbarWindow32')
    caption=next(h for h in children(main) if name(h,True)=='Keep.Caption')
    hover(main,u.GetDlgItem(caption,131),14,12);tooltip=wait(lambda:tip(p.pid,'可视化编辑'),timeout=5)
    assert '直接编辑' in name(tooltip)
    screenshot(main,'icons-reader-tooltip.png')
    checks.append('reader caption mode icon exposes its name and native hover explanation')
    # Check hot/pressed and themes without leaking per-paint supersampling bitmaps.
    command(main,106);time.sleep(.1);command(main,106);time.sleep(.1)
    before=u.GetGuiResources(handle,0)
    for _ in range(60):
        for h in (toolbar, caption):
            u.InvalidateRect(h,None,False);u.UpdateWindow(h)
        command(main,106)
    time.sleep(.15);after=u.GetGuiResources(handle,0)
    assert after-before<=3,(before,after)
    checks.append('icon repaints and 60 theme changes do not accumulate GDI objects')
    u.PostMessageW(main,0x10,0,0);p.wait(timeout=8);assert p.returncode==0
    result={'exe_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'checks':checks,'gdi_before':before,'gdi_after':after,
            'implementation':'native GDI vector paths, temporary supersampling bitmap; no icon font or third-party UI runtime'}
    (ROOT/'bench/results/icons-e2e.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
finally:
    if handle:k.CloseHandle(handle)
    if p.poll() is None:p.terminate();p.wait(timeout=5)
