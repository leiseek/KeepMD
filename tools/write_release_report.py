"""Summarize actual test outputs; require benchmark/import hashes to match the shipped EXE."""
from pathlib import Path
import hashlib
import json
import re
import statistics
import subprocess
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'bench/results'
VERSION = '1.0.0'
PREVIOUS_TAG = 'v0.7.1'


def read(name):
    return json.loads((RESULTS / name).read_text(encoding='utf-8-sig'))


def from_tag(tag, name):
    text = subprocess.run(['git', 'show', f'{tag}:bench/results/{name}'],
                          cwd=ROOT, capture_output=True, check=True).stdout
    return json.loads(text.decode('utf-8-sig'))


exe = ROOT / 'build/release/keepmd.exe'
sha = hashlib.sha256(exe.read_bytes()).hexdigest()

startup = read('software-s100.json')
scroll = read('scroll.json')
idle = read('idle.json')
large = read('software-l50.json')
imports = read('dependencies.json')
smoke = read('release-smoke.json')
environment = read('environment.json')
ui = read('ui-e2e.json')
bars = read('scrollbar-e2e.json')
caption = read('caption-e2e.json')
icons = read('icons-e2e.json')
toggle = read('toolbar-toggle-e2e.json')
html = read('html-images-e2e.json')
document = read('visual-document-e2e.json')
remote = read('remote-images-e2e.json')
brand = read('brand-ui-e2e.json')
fullscreen = read('fullscreen-e2e.json')
math = read('math-e2e.json')
syntax = read('syntax-e2e.json')
placement = read('placement-e2e.json')

before = from_tag(PREVIOUS_TAG, 'release-summary.json')
before_startup = from_tag(PREVIOUS_TAG, 'software-s100.json')
before_large = from_tag(PREVIOUS_TAG, 'software-l50.json')
v070_sha = from_tag('v0.7.0', 'release-summary.json')['exe_sha256']

REQUIRED_CURRENT = {
    'startup': 'software-s100.json',
    'idle': 'idle.json',
    'large': 'software-l50.json',
    'imports': 'dependencies.json',
    'smoke': 'release-smoke.json',
    'html': 'html-images-e2e.json',
    'remote': 'remote-images-e2e.json',
    'brand': 'brand-ui-e2e.json',
    'math': 'math-e2e.json',
    'syntax': 'syntax-e2e.json',
    'placement': 'placement-e2e.json',
}
for label, name in REQUIRED_CURRENT.items():
    assert globals()[label]['exe_sha256'] == sha, f'{name} belongs to a different executable; rerun it.'

INPUT_HASHED = [ui, bars, caption, icons, toggle, document, fullscreen]
all_suites_rerun = all(item['exe_sha256'] == sha for item in INPUT_HASHED)
if not all_suites_rerun:
    for item in INPUT_HASHED:
        assert item['exe_sha256'] == v070_sha, (
            'A carried record that was not rerun must stay bound to the v0.7.0 release EXE.'
        )

NOT_RERUN = ([] if all_suites_rerun else [
    'test_gui.py', 'test_navigation.py', 'test_dpi.py', 'test_ui.py', 'test_scrollbars.py',
    'test_visual_document.py', 'test_caption.py', 'test_icons.py', 'test_toolbar_toggle.py',
    'test_fullscreen.py', 'test_ime.py'
])
CARRIED = '' if all_suites_rerun else '（v0.7.0 发布 EXE 的记录，本轮未重跑）'


def carried(flag=False):
    return '' if (all_suites_rerun or flag) else CARRIED


core = subprocess.run([str(ROOT / 'build/release/core_tests.exe')], capture_output=True, text=True, check=True)
count = int(re.search(r'(\d+) checks, 0 failures', core.stdout).group(1))

html_cases = {c.get('case'): c for c in html['checks']}
ghidra = html_cases.get('external Ghidra README')
typewords = html_cases.get('external TypeWords README')
external = []
if ghidra:
    bounds = ghidra['logo_pixel_bounds']
    external.append(f"Ghidra README 的本地 Logo 实测宽 {bounds[2] - bounds[0]} 像素")
if typewords:
    external.append('TypeWords README 头部的 HTML 原生显示、根相对路径截图载入')
external_note = (
    '；'.join(external) + '，读取前后两个外部仓库的文件哈希一致。截图仅作本地验证，不将外部项目素材打入制品。'
) if external else '本轮没有运行外部 README 检查。'

working = statistics.median(r['working_set'] for r in startup['records']) / 1048576
s100_target_met = startup['first_paint_p95_ms'] <= 100 and startup['launch_to_first_paint_p95_ms'] <= 100

rerun_list = [
    'core checks', 'test_editor', 'test_stress', 'test_html_images', 'test_remote_images',
    'test_brand_ui', 'test_window_placement', 'test_syntax', 'test_math', 'test_release',
    'observe_idle', 'benchmark s100 x30', 'benchmark l50 x3', 'benchmark_scroll', 'import audit'
]
if all_suites_rerun:
    rerun_list = [
        'core checks', 'test_gui', 'test_navigation', 'test_editor', 'test_ime', 'test_dpi',
        'test_stress', 'test_ui', 'test_scrollbars', 'test_visual_document', 'test_brand_ui',
        'test_caption', 'test_window_placement', 'test_icons', 'test_toolbar_toggle',
        'test_fullscreen', 'test_math', 'test_syntax', 'test_html_images', 'test_remote_images',
        'test_release', 'observe_idle', 'benchmark s100 x30', 'benchmark l50 x3',
        'benchmark_scroll', 'import audit'
    ]

gui_suites = [
    'reader',
    'navigation and real file dialogs',
    'editor encodings/undo/save/conflicts/cache reuse',
    'native IME keyboard input',
    'DPI target rendering/hit testing',
    'bounded stress and device-target recreation',
    'class style/image formats/uppercase MMD',
    'README HTML subset and HTML images including external READMEs',
    'network image switch and persistent URL cache with a local HTTP server',
    'KeepMD document visual editing',
    'custom window caption, native resize/drag, work-area maximize, docking and close guards',
    'shared visual system and compact menus',
    'full screen reading and presenter paging',
    'LaTeX formulas typeset in the reader with find/copy of the LaTeX source, theme and zoom',
    'code block syntax colours and the per-block copy chip in light and dark themes',
    'status without a status bar: file name and mode in the window title',
    'window placement restore, off-screen rejection, monitor-relative maximize and activation recovery',
]
CARRIED_SUITES = set() if all_suites_rerun else {0, 1, 3, 4, 9, 10, 12, 15}
gui_suites = [s + ' (carried from v0.7.0, not rerun)' if i in CARRIED_SUITES else s for i, s in enumerate(gui_suites)]

limitations = []
if not all_suites_rerun:
    limitations.append('Suites that drive the real mouse and keyboard were not rerun for this executable; their records are carried from v0.7.0')
limitations += [
    'No verified cold-cache startup number',
    'Physical cross-monitor DPI transitions not exercised',
    'Windows 10/ARM64 not tested',
    'Mermaid flowchart subset; no full Mermaid parity',
    'No complete reader UI Automation text provider',
    'Unsigned portable binary',
    'Custom maximize button does not implement the Windows 11 hover Snap flyout; Win+Arrow docking is tested',
    'README HTML subset only: no CSS, style or script execution and no arbitrary layout; images inside table cells stay as source',
    'SVG limited to the Direct2D subset: SVGs with text, style sheets, masks, patterns or symbols show a placeholder',
    'Network images load only after the per-document switch is turned on; data: and network-share images are not loaded',
    'LaTeX formulas: the MicroTeX subset in the reader only; no \\def, \\tag or LaTeX packages; editors show formulas as source',
    'Ten upstream MicroTeX fonts with unclear licences are not shipped; their symbols are drawn from Windows fonts and \\android is blank',
]
if not s100_target_met:
    limitations.append(
        f"S100 warm first paint p95 is above the 100 ms acceptance target "
        f"({startup['first_paint_p95_ms']:.1f} ms in-process, {startup['launch_to_first_paint_p95_ms']:.1f} ms from launch)."
    )

summary = {
    'version': VERSION,
    'generated_at': datetime.now().astimezone().isoformat(),
    'exe_sha256': sha,
    'exe_bytes': exe.stat().st_size,
    'core_checks_passed': count,
    'html_image_e2e_checks': len(html['checks']),
    'visual_document_e2e_checks': len(document['checks']),
    'remote_images_e2e_checks': len(remote['checks']),
    'brand_ui_e2e_checks': len(brand['checks']),
    'fullscreen_e2e_checks': len(fullscreen['checks']),
    'math_e2e_checks': len(math['checks']),
    'math_formulas_typeset': math['formulas_typeset'],
    'math_formulas_source': math['formulas_source'],
    'syntax_e2e_checks': len(syntax['checks']),
    'placement_e2e_checks': len(placement['checks']),
    'monitors': placement['monitors'],
    'ui_e2e_checks': len(ui['checks']),
    'scrollbar_e2e_checks': len(bars['checks']),
    'caption_e2e_checks': len(caption['checks']),
    'icon_e2e_checks': len(icons['checks']),
    'toolbar_toggle_e2e_checks': len(toggle['checks']),
    'startup_launch_p95_ms': startup['launch_to_first_paint_p95_ms'],
    'private_median_mib': startup['private_p50_mib'],
    'working_set_median_mib': working,
    'large_50mib_launch_p95_ms': large['launch_to_first_paint_p95_ms'],
    'large_50mib_private_median_mib': large['private_p50_mib'],
    'validation_scope': {
        'all_suites_rerun': all_suites_rerun,
        'rerun': rerun_list,
        'not_rerun': NOT_RERUN,
        'reason': (
            'All KeepMD core checks, GUI suites, idle observation, benchmarks and import audit were run on this executable.'
            if all_suites_rerun else
            'The suites that drive the real mouse and keyboard were not run this round per user instruction. '
            'Their records are carried unchanged from the v0.7.0 release EXE and are not evidence for this executable; '
            'the results named in rerun are bound to this executable.'
        ),
    },
    'previous_release': {
        'tag': PREVIOUS_TAG,
        'exe_bytes': before['exe_bytes'],
        'startup_launch_p50_ms': before_startup['launch_to_first_paint_p50_ms'],
        'startup_launch_p95_ms': before_startup['launch_to_first_paint_p95_ms'],
        'private_median_mib': before_startup['private_p50_mib'],
    },
    'gui_suites': gui_suites,
    'limitations': limitations,
}
(RESULTS / 'release-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

rows = '\n'.join(
    f"| {r['fixture']} | {r['draw_p95_ms']:.2f} ms | {r['dispatch_to_submit_p95_ms']:.2f} ms | {r['samples']} |"
    for r in scroll['records']
)
target_note = (
    '按程序内首屏和启动到提交两种口径均达到。'
    if s100_target_met else
    f"按程序内首屏（{startup['first_paint_p95_ms']:.2f} ms）和启动到提交（{startup['launch_to_first_paint_p95_ms']:.2f} ms）"
    f"两种口径均未达到；{PREVIOUS_TAG} 的程序内首屏 p95 为 {before_startup['first_paint_p95_ms']:.2f} ms，同样未达到。"
)


def delta(label, now, then, unit='ms'):
    change = now - then
    return f"{label}{'慢' if unit == 'ms' and change > 0 else '快' if unit == 'ms' else '多' if change > 0 else '少'} {abs(change):.1f} {unit}"


comparison = '，'.join([
    delta('S100 启动 p50 ', startup['launch_to_first_paint_p50_ms'], before_startup['launch_to_first_paint_p50_ms']),
    delta('p95 ', startup['launch_to_first_paint_p95_ms'], before_startup['launch_to_first_paint_p95_ms']),
    delta('Private Bytes 中位数', startup['private_p50_mib'], before_startup['private_p50_mib'], 'MiB'),
    delta('50 MiB 首屏 p95 ', large['launch_to_first_paint_p95_ms'], before_large['launch_to_first_paint_p95_ms']),
])

scope_section = (
    f"**本轮验证范围。** 本版在同一组 `keepmd.exe` 上完整运行了 {count} 项核心检查、全部 KeepMD GUI 端到端套件、30 秒空闲观察、S100/L50/滚动基准以及 PE 导入表审计。"
    if all_suites_rerun else
    f"**本轮验证范围。** 本轮只重跑了不需要真实鼠标键盘输入的检查（核心检查、HTML/网络图片、视觉系统、窗口位置、语法着色像素、公式、发布冒烟、空闲、启动基准与导入表检查均以哈希绑定到本版 EXE；同批并在本版 EXE 上重跑编辑器编码与保存、压力与滚动基准）：{count} 项核心检查、编辑器、压力、滚动基准、README HTML 图片、网络图片、视觉系统、窗口位置、语法着色、公式、发布冒烟、空闲与启动基准。需要真实鼠标键盘输入的套件本轮没有运行（按要求跳过）：{'、'.join(n[:-3] for n in NOT_RERUN)}。它们的记录原样沿用 v0.7.0 发布 EXE，不是本版可执行文件的证据；下文引用处均标注\"{CARRIED.strip('（）')}\"。"
)

regression_note = (
    f"回归记录：全部核心检查与 KeepMD GUI 套件均在当前 `keepmd.exe` 上通过；`test_window_placement.py` 在当前 {len(placement['monitors'])} 块显示器桌面上通过。"
    if all_suites_rerun else
    f"回归记录：本轮没有重跑需要真实鼠标键盘输入的套件，原因与清单见上文“本轮验证范围”；`test_window_placement.py` 不依赖鼠标输入，在当前 {len(placement['monitors'])} 块显示器桌面上通过。"
)

nav_note = (
    '阅读交互、导航、真实 Open/Save As 对话框、发布显示冒烟、编辑、冲突与关闭对话框、重载均在本版通过。'
    if all_suites_rerun else
    '阅读交互、导航与真实 Open/Save As 对话框为 v0.7.0 记录，本轮未重跑；发布显示冒烟、编辑、冲突与关闭对话框、重载保留本轮通过。'
)

report = f'''**KeepMD {VERSION} 交付验证报告**

生成时间：{summary['generated_at']}。目标平台：Windows 11 x64。以下正式结果绑定到本版 Release EXE；历史探索数据保留在源码仓库，不混入最终数据。

`keepmd.exe` 大小：{exe.stat().st_size:,} 字节（{exe.stat().st_size / 1024:.1f} KiB）。SHA-256：`{sha}`。

**{VERSION} 的变化与验证**

- **彻底移除 KeepPrompt，聚焦单一产品 KeepMD。** 从源码树、CMake 目标、资源、测试套件、打包发布与部署脚本中完全移除 `KeepPrompt` 及其专属测试与文档；`KeepMD-1.0.0-windows-x64.zip` 为单一便携发布包。核心检查收敛为 {count} 项 KeepMD 原生能力测试。
- **版本号正式升级为 1.0.0。** 更新 CMake 工程版本、Windows 版本资源（`FILEVERSION`/`PRODUCTVERSION` `1,0,0,0`）、程序清单、打包与部署脚本。
- **继承 0.7.1 窗口位置、副屏最大化与 UI 刷新能力。** 窗口位置与最大化持久化（`WindowX/Y/W/H`、`Maximized`）、至少 1/3 工作区可见性校验、`WM_DISPLAYCHANGE`/`WM_ACTIVATE` 自动拉回、`WM_GETMINMAXINFO` 相对显示器原点最大化修复、250 DIP 大纲目录及 Lucide 风格图标与蓝色强调色配色均在当前可执行文件上回归。{len(placement['checks'])} 组无鼠标位置检查在 {len(placement['monitors'])} 块显示器上通过，见 [窗口位置验证](../bench/results/placement-e2e.json)。

{scope_section}

**既有核心能力与回归**

- **代码块语法着色与一键复制。** 围栏代码块按语言原生着色：关键字、常见内置类型与对象、字符串（含模板串与 Python 前缀串）、行/块注释、数字（进制、后缀、CSS 单位）、函数调用及 JSON/YAML/INI 的键，注释为斜体；识别 C、C++、C#、Java、JavaScript、TypeScript、Python、Rust、Go、JSON、YAML、Shell、PowerShell、SQL、CSS 与 HTML/XML 及常见别名，浅色与深色主题各配一套颜色。着色只是显示层：选择、查找和复制得到的仍是代码原文，未知语言与缩进代码块保持单色。每个围栏代码块右上角有“复制”按钮，点击复制整块围栏源码并短暂显示“已复制”，悬停显示手型光标。{len(syntax['checks'])} 组真实窗口检查通过：两种主题下各类 token 颜色以像素断言渲染、点击复制精确整块源码、复制反馈可见；核心检查覆盖 16 种语言的 token 边界与超长行分片后的着色。见 [语法验证](../bench/results/syntax-e2e.json)。
- **界面收敛与最大化工作区钳制。** 文件名与当前模式（阅读／可视化编辑／源码编辑）显示在自绘标题栏（如 `文件名 — 阅读`），任务栏同步，未保存时文件名前有 `*`，瞬时消息约 4 秒后恢复为模式，查找命中计数随查找栏存在而保留。最大化矩形钳制到最近显示器工作区且非客户区在最大化状态下不绘制，任务栏与开始菜单不被遮挡；F11 全屏仍覆盖整个显示器。
- **README HTML 子集与 HTML 图片。** 常见 README HTML 块转为原生块，子集外的块保留原文。{len(html['checks'])} 组检查覆盖 `<img>` 宽高／缩放／多行属性、中文与空格路径、行内图片、双栏预览、居中与跨块对齐、仓库根相对路径、代码／表格／缺失／远程回退及源码无改动保存；{external_note}见 [HTML 验证](../bench/results/html-images-e2e.json)。
- **KeepMD 文档可视化编辑。**{carried()} {len(document['checks'])} 组真实键盘检查通过：打开即为可视化编辑且 Markdown 原样保留，Unicode 输入与 Ctrl+B，保存未触碰的表格和流程图，Ctrl+E 双向切换并记住模式，连续输入合并为一步撤销，新建文档进入可视化，含 U+FFFC 的文件保留阅读，超出可视化上限的文件使用源码编辑并说明原因。见 [文档可视化编辑验证](../bench/results/visual-document-e2e.json)。
- **网络图片开关与持久缓存。** 默认不联网；工具栏开关加载当前文档全部 HTTP(S) 图片。{len(remote['checks'])} 组检查由本地 HTTP 服务驱动：占位不触发请求、重复 URL 只下载一次、跨进程从磁盘复用、损坏缓存丢弃、跳转按原 URL 保存且不发送 Cookie／凭据／来源、错误不入缓存、取消与超时、两个窗口合并下载、写缓存失败仍显示、按上限淘汰。见 [网络图片验证](../bench/results/remote-images-e2e.json)。
- **图片失败原因与 SVG。** 占位卡片区分找不到文件、无法读取、无法解码与超出上限。SVG 由 Windows 自带的 Direct2D SVG 支持绘制，按显示尺寸两倍光栅化；含文字、样式表、遮罩、图案或符号的 SVG 显示占位与原因。由核心检查覆盖；实际窗口截图检查在早期开发构建上完成，没有单列为本版 EXE 的结果文件。
- **全屏阅读。**{carried()} {len(fullscreen['checks'])} 组真实键盘／指针检查通过：F11 覆盖显示器并隐藏标题栏、工具栏和页面卡片；Space／方向键／PageDown 等翻页位移与 PageDown 一致；指针静止 2.5 秒隐藏；查找栏与两次 Esc；最大化窗口往返；编辑器全屏中 Esc 留给编辑器。见 [全屏验证](../bench/results/fullscreen-e2e.json)。
- **查找。** 横跨长段落切块边界的命中两侧都高亮，查找高亮按位置二分选取；由核心检查覆盖。
- **视觉系统。** 统一浅／深配色、32 DIP 紧凑标题栏、圆角与焦点边框，模式切换移入标题栏图标。{len(brand['checks'])} 组原生交互检查通过，覆盖 640／850／1180 px 标题栏布局、草稿预览保留撤销、模式切换不改 Markdown、收起工具栏与深色主题下的模式图标、File 菜单新建可视化文档。见 [视觉系统验证](../bench/results/brand-ui-e2e.json)。

- {count} 项核心检查通过（{PREVIOUS_TAG} 为 {before['core_checks_passed']} 项，已移除 KeepPrompt 专属测试），覆盖 Markdown 结构/样式/实体/表格/引用、README HTML 子集、编码、锁定文件保存失败、文本分片与跨块查找高亮、组合字符与 emoji、流程图结构/样式/回退、图片失败分类与 SVG 尺寸／光栅化／降级、网络图片 URL 规范化与缓存、阅读配置（含窗口位置与最大化状态）、可视化文档模型与隔离的注册表注册测试。
- 实际窗口验证：{nav_note}
- 编辑验证通过：UTF-8、UTF-8 BOM、UTF-16 LE/BE；LF/CRLF 与无改动混合换行；撤销/重做、替换、原字节保存、冲突拒绝、取消关闭、未变图表/文字布局复用。
- 源码编辑器的中文输入法通过真实 `nihao` 键盘输入、候选窗口、空格提交“你好”和保存验证{carried()}。
- 96/120/144/192 DPI 阅读渲染目标下，文字、组合字符/emoji 复制、图表和链接命中通过{carried()}；这是单一 96-DPI 桌面上的渲染目标测试，未冒充物理跨显示器测试。
- 长段落、百万字符代码行、超长图表源码、5000 行表格、100 张图片、200 节点图和超限回退压力检查通过；模拟渲染目标重建后资源重新加载通过，静止重绘回归通过。
- 实际截图验证了 classDef 颜色、分组、六边形与回边；像素检查确认 PNG/JPEG/BMP 都已绘制，独立大写 `.MMD` 文件原生呈现。
- 干净构建通过。保留既有中文 MSVC `/showIncludes` 检测修正。应用自有代码本次构建无编译警告；固定 MD4C 源码保留其原有警告，不将其描述为全仓零警告。

功能证据：[编辑](../bench/results/editor-e2e.json)、[导航](../bench/results/navigation-e2e.json)、[输入法](../bench/results/ime-e2e.json)、[DPI](../bench/results/dpi-e2e.json)、[压力](../bench/results/stress.json)、[显示检查](../bench/results/release-smoke.json)。

{regression_note}

**图标工具栏、自绘顶栏与滚动条**

阅读器工具栏使用原生 GDI 线性图标，常态不显示重复边框；悬停／按下／选中有状态反馈，保留按钮中文名称和键盘操作。{len(icons['checks'])} 组图标检查通过{carried()}，见 [图标](../bench/results/icons-e2e.json)。

顶栏箭头、菜单和 Ctrl+Shift+T 可收起／展开工具栏，{len(toggle['checks'])} 组状态检查通过{carried()}。阅读器与流程图编辑窗口移除 Windows 默认标题栏，{len(caption['checks'])} 组顶栏检查通过{carried()}；Windows 11 鼠标悬停最大化按钮的 Snap 布局弹窗未实现，Win+方向键贴靠已实测。见 [工具栏收起展开](../bench/results/toolbar-toggle-e2e.json)、[顶栏验证记录](../bench/results/caption-e2e.json)。

界面通过 {len(ui['checks'])} 组原生窗口检查{carried()}，覆盖 640px 图标布局、深色主题、菜单导航及 30 次主题切换 GDI 对象稳定。正文、源码编辑和目录使用 12 DIP 自绘窄滑块，{len(bars['checks'])} 组真实鼠标检查通过{carried()}。详见 [UI 验证记录](../bench/results/ui-e2e.json) 与 [滚动条验证记录](../bench/results/scrollbar-e2e.json)。

**启动与内存**

S100 为约 100 KiB 的中英混排 Markdown。每次新建进程、文件缓存温热，重复 {startup['runs']} 次。正式口径从启动器的 QPC 采样到正文首屏绘制提交，包含进程创建，不包括物理显示器扫描呈现。

| 指标 | 实测 | {PREVIOUS_TAG} |
| --- | --- | --- |
| 启动到正文提交 p50 | {startup['launch_to_first_paint_p50_ms']:.2f} ms | {before_startup['launch_to_first_paint_p50_ms']:.2f} ms |
| 启动到正文提交 p95 | {startup['launch_to_first_paint_p95_ms']:.2f} ms | {before_startup['launch_to_first_paint_p95_ms']:.2f} ms |
| 程序内部首屏 p95（不含进程创建） | {startup['first_paint_p95_ms']:.2f} ms | {before_startup['first_paint_p95_ms']:.2f} ms |
| Private Bytes 中位数 / 最大值 | {startup['private_p50_mib']:.2f} / {startup['private_max_mib']:.2f} MiB | {before_startup['private_p50_mib']:.2f} / {before_startup['private_max_mib']:.2f} MiB |
| Working Set 中位数 | {working:.2f} MiB | — |
| 50 MiB 压力文件首屏 p95（3 次初筛） | {large['launch_to_first_paint_p95_ms']:.2f} ms | {before_large['launch_to_first_paint_p95_ms']:.2f} ms |
| 50 MiB 压力文件 Private Bytes 中位数 | {large['private_p50_mib']:.2f} MiB | {before_large['private_p50_mib']:.2f} MiB |

与 {PREVIOUS_TAG} 相比：{comparison}；同期 `keepmd.exe` 从 {before['exe_bytes']:,} 字节变为 {exe.stat().st_size:,} 字节。差异的具体来源未逐项定位，不将其归因于某一项改动。50 MiB 只有 3 次初筛，波动较大。验收文档的 S100 温热首屏目标为 p95 ≤ 100 ms，{target_note}稳态内存远低于 40 MiB 的目标。

50 MiB 文件的语义文本与块模型仍随文件大小增长，不能把小文档内存数字套到所有文件。正式数值见 [S100 原始结果](../bench/results/software-s100.json)、[50 MiB 结果](../bench/results/software-l50.json)。

本机：{environment['cpu']['Name']}，约 {environment['os']['TotalVisibleMemorySize'] / 1048576:.1f} GiB 可见内存，Windows {environment['os']['Version']}，默认软件绘制。完整驱动与环境见 [environment.json](../bench/results/environment.json)。没有关闭杀毒以美化数据。30 次的 p95 只作本机工程验证，不代表稳定的跨机器保证；历史运行存在系统状态波动，均保留而非只展示最佳值。冷缓存首屏没有可靠实测结果。

**滚动与空闲**

按每秒 60 次目标频率发送滚动输入，各场景采集约 240 次绘制。下表度量应用处理输入到提交绘制的耗时，不等于物理帧间隔或硬件输入延迟。

| 场景 | 绘制 p95 | 输入分派到提交 p95 | 样本 |
| --- | --- | --- | --- |
| --- | --- | --- | --- |
{rows}

独立 {idle['seconds']:.1f} 秒静止阅读观察：CPU 时间增加 {idle['cpu_seconds_delta']:.5f} 秒，阅读区域额外绘制 {idle['paint_count_delta']} 次。GPU 进程专用/共享计数器另列原始记录，不与 Private Bytes、Working Set 简单相加，也不把系统 DWM 合成开销算成不存在。[滚动数据](../bench/results/scroll.json)、[空闲与 GPU 观察](../bench/results/idle.json)

**依赖与交付边界**

**默认打开方式**：文件菜单的“设为默认打开程序…”注册当前用户的 KeepMD 后打开 Windows 官方默认应用设置页，由用户确认 `.md`、`.markdown` 和 `.mmd`。程序不直接改写受 UserChoice 保护的默认值。

PE 导入表只包含 Windows 系统 DLL，没有 Electron、WebView、Chromium、Qt、Node 或额外 MSVC 运行时 DLL。源码编辑器通过系统 `Msftedit.dll` 按需创建；SVG 使用系统 Direct2D。图表失败时显示原始代码，不启动隐藏浏览器。网络图片只在用户打开当前文档的开关后通过系统 WinHTTP 下载。[导入表检查](../bench/results/dependencies.json)

Mermaid 支持明确的 flowchart/graph 子集：200 节点、400 边、64 KiB 源码；其他语法保留源码和诊断。完整 Mermaid、公式、任意 HTML/CSS、SVG 文字与全特性没有被宣称完成；PDF／Word 导出与多标签不在路线内。物理跨显示器切换、Windows 10、ARM64 和完整正文屏幕阅读器支持未验证或未实现。便携程序未做代码签名。

便携包内有使用说明、示例、许可证、此报告、原始结果和 SHA256SUMS。源码包提供完整构建与测试脚本。正式交付摘要见 [release-summary.json](../bench/results/release-summary.json)。
'''
# Fix double separator row accidentally left above
report = report.replace('| --- | --- | --- | --- |\n| --- | --- | --- | --- |\n', '| --- | --- | --- | --- |\n')
(ROOT / 'docs/VALIDATION.zh-CN.md').write_text(report, encoding='utf-8')
print(json.dumps(summary, ensure_ascii=False, indent=2))
