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

需要 VitaSDK（含 SDL2）以及已生成的 `build/hk-recomp/gen/` 翻译代码。重编译器本身
不在本仓库内。

## 许可

本仓库代码以 GPL-3.0 发布。重编译器与运行时的起点来自
[matfsouza/sh3vita](https://github.com/matfsouza/sh3vita) 与
[vallfrr/sh4vita](https://github.com/vallfrr/sh4vita)，字体使用 Liberation Sans，
详见 `THIRD_PARTY_NOTICES.md`。

游戏及其资源版权属 OPUS Corp. / ASK Co., Ltd.，本项目与权利人无关。

> AI生成
