# Handkerchief 2000 — Switch / PS Vita 静态重编译移植

《手绢2000》（Handkerchief 2000，OPUS Corp. / ASK Co., Ltd.，1999）的静态重编译移植工程。

## 这是什么

不是模拟器。做法是把原版 Windows 程序里的 x86 机器码逐条翻译成 C 源码，再由各平台的
工具链编译成原生程序，直接跑在主机 CPU 上。

- 主目标：Nintendo Switch（libnx / SDL2）
- 次目标：PS Vita（VitaSDK / SDL2）
- 附带一个 PC 调试入口，方便对照真机行为

移植层负责原版依赖的 Windows 环境：Win32 API 子集、GDI 文本与位图、DirectDraw、
DirectSound，以及中文 GBK 文本与宋体点阵渲染。游戏逻辑本身保持原版行为。

## 仓库内容

| 路径 | 内容 |
|---|---|
| `port/rt/` | 运行核心：客户机内存、PE 装载、x86 分派、日志、堆 |
| `port/win32/` | Win32 API 兼容层（user32 / gdi32 / kernel32 / dsound 等） |
| `port/hk/` | 游戏专用的图形、声音、对话框与文本替换实现 |
| `port/vita/` | PS Vita 入口、CMake 工程与 LiveArea 资源 |
| `port/pc/` | PC 调试版入口 |
| `recomp/` | 静态重编译器：x86 (PE32) → C，Capstone 解码，可选 Ghidra 函数表 |
| `tools/` | 资源与字体工具：GBK 码表、宋体点阵、对话框/图标导出、NRO 打包等 |
| `docs/` | 引擎结构、存档与关卡格式、静态重编译记录、宽屏方案等笔记 |
| `build_vita.py` | PS Vita 构建脚本（build / link / vpk） |
| `LICENSE` | GPL-3.0 |
| `THIRD_PARTY_NOTICES.md` | 第三方代码与字体来源说明 |

## 不包含什么

- 不含游戏本体、`HDKWIN.EXE`、任何游戏资源（Bitmap / System / Wav / User）
- 不含由商业可执行文件翻译出来的 C 代码（`build/hk-recomp/gen/`）与构建产物
  （`.nro` / `.vpk` / `.elf`）

使用者需要自备合法取得的原版游戏，翻译代码由独立的重编译器针对自己的副本生成。
本仓库只提供移植层与构建脚本。

## 构建

PS Vita：

```sh
export VITASDK=/path/to/vitasdk
python build_vita.py build link vpk
```

需要 VitaSDK（含 SDL2）。`build_vita.py` 依赖已经存在的翻译代码
`build/hk-recomp/gen/`；这份翻译代码由 `recomp/` 里的重编译器针对你自己的
`HDKWIN.EXE` 生成，不在仓库内。

重新生成翻译代码：

```sh
pip install capstone
python recomp/x86rec.py            # 默认读 original-data/HDKWIN.EXE
```

输入输出路径可用环境变量覆盖：

| 变量 | 默认值 | 含义 |
|---|---|---|
| `HK_EXE` | `original-data/HDKWIN.EXE` | 自己的原版程序 |
| `HK_FUNCS` | `build/hk-recomp/re/functions.json` | Ghidra 导出的函数表 |
| `HK_GEN` | `build/hk-recomp/gen` | 生成的 C 代码目录 |

函数表由 `re/ghidra/ExportFunctions.java` 在 Ghidra 里导出（含函数入口与指令地址），
重编译器据此逐函数翻译：

```sh
analyzeHeadless <proj> hk -import original-data/HDKWIN.EXE \
    -scriptPath re/ghidra -postScript ExportFunctions.java build/hk-recomp/re/functions.json
```

Switch 版见 [lsyymmilo/Handkerchief2000-NX](https://github.com/lsyymmilo/Handkerchief2000-NX)。

## 许可

本仓库代码以 GPL-3.0 发布。重编译器与运行时的起点来自
[matfsouza/sh3vita](https://github.com/matfsouza/sh3vita) 与
[vallfrr/sh4vita](https://github.com/vallfrr/sh4vita)，字体使用 Liberation Sans，
详见 `THIRD_PARTY_NOTICES.md`。

游戏及其资源版权属 OPUS Corp. / ASK Co., Ltd.，本项目与权利人无关。

> AI生成
