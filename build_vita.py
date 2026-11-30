#!/usr/bin/env python3
"""Handkerchief 2000 - PS Vita build (static recompilation port).

Stages: python build_vita.py build link vpk   (default: all)

Layout:
  port/                    the evolved port layer (Switch work applied: GBK text,
                           CJK font, save delete, queue purge, widescreen fix)
  build/hk-recomp/gen/     recompiled game code (from the player's own HDKWIN.EXE)
  out/                     Handkerchief2000.elf / .velf / eboot.bin / .vpk
  E:/vitasdk               VitaSDK (VITASDK env or --sdk override)

The VPK embeds code derived from the commercial executable: keep it local.
"""
import glob
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.abspath(__file__))
SDK = os.environ.get('VITASDK', 'E:/vitasdk')
CC = os.path.join(SDK, 'bin', 'arm-vita-eabi-gcc.exe')
GEN = os.path.join(ROOT, 'build', 'hk-recomp', 'gen')
PORT = os.path.join(ROOT, 'port')
BUILD = os.path.join(ROOT, 'build_vita')
OUT = os.path.join(ROOT, 'out')

TITLE = 'Handkerchief'
TITLE_ID = 'HKRC00010'
VERSION = '00.01'

# Matches port/vita/CMakeLists.txt plus -fno-strict-aliasing (our x86rt.h drops
# may_alias in favour of it).
ARCH = ['-mcpu=cortex-a9', '-mfpu=neon', '-mthumb']
CFLAGS = ['-std=gnu11', '-g', '-fsigned-char', '-fno-strict-aliasing', '-O2', '-DNDEBUG',
          '-DSH3_LOG_PATH="ux0:data/handkerchief/hklog.txt"', '-DSH3_LOG_LAZY']
INCS = ['-I' + os.path.join(PORT, 'rt'), '-I' + os.path.join(PORT, 'win32'), '-I' + PORT,
        '-I' + os.path.join(PORT, 'hk'), '-I' + os.path.join(PORT, 'third_party', 'tlsf'),
        '-I' + GEN, '-I' + os.path.join(SDK, 'arm-vita-eabi', 'include'),
        '-I' + os.path.join(SDK, 'arm-vita-eabi', 'include', 'SDL2')]
JOBS = max(2, (os.cpu_count() or 4) - 2)

SCE_STUBS = ['SceDisplay', 'SceCtrl', 'SceTouch', 'SceMotion', 'SceAudio', 'SceAudioIn',
             'SceGxm', 'ScePower', 'SceAppUtil', 'SceCommonDialog', 'SceAppMgr', 'SceSysmodule',
             'SceHid', 'SceIofilemgr', 'SceProcessmgr']


def tasks_list():
    T = []
    for f in sorted(glob.glob(os.path.join(GEN, '*.c'))):
        T.append((f, os.path.join(BUILD, 'gen_' + os.path.basename(f) + '.o'), 0))
    for sub in ('rt', 'win32', 'hk'):
        for f in sorted(glob.glob(os.path.join(PORT, sub, '*.c'))):
            T.append((f, os.path.join(BUILD, 'port_' + sub + '_' + os.path.basename(f) + '.o'), 1))
    T.append((os.path.join(PORT, 'third_party', 'tlsf', 'tlsf.c'),
              os.path.join(BUILD, 'port_tlsf.c.o'), 1))
    T.append((os.path.join(PORT, 'vita', 'main.c'), os.path.join(BUILD, 'vita_main.c.o'), 1))
    return T


def stage_build():
    os.makedirs(BUILD, exist_ok=True)
    T = tasks_list()

    def one(t):
        src, obj, is_port = t
        if os.path.exists(obj) and os.path.getmtime(obj) > os.path.getmtime(src):
            return None
        cmd = [CC] + ARCH + CFLAGS + INCS + ['-c', src, '-o', obj]
        if not is_port:
            cmd.insert(len(cmd) - 3, '-w')   # generated code: silence warnings only
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode != 0:
            return (src, (r.stderr or r.stdout or '')[-5000:])
        return None

    fails = []
    with ThreadPoolExecutor(JOBS) as pool:
        for res in pool.map(one, T):
            if res:
                fails.append(res)
                print('FAIL', os.path.basename(res[0]))
    if fails:
        for s, e in fails:
            print('=' * 50)
            print('FAIL:', s)
            print(e)
        raise SystemExit(1)
    print(f'build ok: {len(T)} files')


def stage_link():
    objs = sorted(glob.glob(os.path.join(BUILD, '*.o')))
    if not objs:
        raise SystemExit('no objects')
    os.makedirs(OUT, exist_ok=True)
    elf = os.path.join(OUT, 'Handkerchief2000.elf')
    cmd = [CC] + ARCH + ['-o', elf] + objs + ['-lSDL2'] + \
          ['-l' + s + '_stub' for s in SCE_STUBS] + \
          ['-lm', '-pthread', '-Wl,-q', '-Wl,-z,nocopyreloc',
           '-L' + os.path.join(SDK, 'arm-vita-eabi', 'lib')]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    print((r.stdout or '')[-2000:])
    print((r.stderr or '')[-8000:])
    if r.returncode != 0:
        raise SystemExit('link failed')
    print('link ok ->', elf)


def stage_vpk():
    os.makedirs(OUT, exist_ok=True)
    elf = os.path.join(OUT, 'Handkerchief2000.elf')
    velf = os.path.join(OUT, 'Handkerchief2000.velf')
    eboot = os.path.join(OUT, 'eboot.bin')
    sfo = os.path.join(OUT, 'param.sfo')
    vpk = os.path.join(OUT, 'Handkerchief2000.vpk')
    tools = {t: os.path.join(SDK, 'bin', t + '.exe') for t in
             ('vita-elf-create', 'vita-make-fself', 'vita-mksfoex', 'vita-pack-vpk')}
    sce = os.path.join(PORT, 'vita', 'sce_sys')

    def run(cmd, **kw):
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', **kw)
        if r.returncode != 0:
            print((r.stderr or r.stdout or '')[-3000:])
            raise SystemExit('failed: ' + os.path.basename(cmd[0]))
        return r

    run([tools['vita-elf-create'], elf, velf])
    print('velf ok')
    # -c compress, -s "safe": as vita.cmake's vita_create_self does by default
    run([tools['vita-make-fself'], '-c', '-s', velf, eboot])
    print('eboot.bin ok')
    # PARAM.SFO: 365 MB of main memory (ATTRIBUTE2=12), as the reference CMakeLists
    run([tools['vita-mksfoex'], '-s', f'APP_VER={VERSION}', '-s', f'TITLE_ID={TITLE_ID}',
         '-d', 'ATTRIBUTE2=12', TITLE, sfo])
    print('param.sfo ok')
    assets = [(os.path.join(sce, 'icon0.png'), 'sce_sys/icon0.png'),
              (os.path.join(sce, 'livearea', 'contents', 'bg.png'), 'sce_sys/livearea/contents/bg.png'),
              (os.path.join(sce, 'livearea', 'contents', 'startup.png'), 'sce_sys/livearea/contents/startup.png'),
              (os.path.join(sce, 'livearea', 'contents', 'template.xml'), 'sce_sys/livearea/contents/template.xml')]
    cmd = [tools['vita-pack-vpk'], '-s', sfo, '-b', eboot, vpk]
    for src, dst in assets:
        cmd += ['-a', src + '=' + dst]
    run(cmd)
    print('vpk ok ->', vpk, os.path.getsize(vpk), 'bytes')


def fix_livearea(vpk):
    """Re-pack the LiveArea PNGs as 8-bit palette images stored in
    port/vita/sce_sys/livearea/palette/*.b64. Any .png written to disk is
    re-encoded to RGBA by the platform's image hook, and the Vita installer
    rejects RGBA LiveArea art with 0x8010113D - so the palette bytes live as
    text and go straight into the VPK."""
    import base64, struct, zipfile
    pal = os.path.join(PORT, 'vita', 'sce_sys', 'livearea', 'palette')
    targets = {'sce_sys/icon0.png': 'icon0.png',
               'sce_sys/livearea/contents/bg.png': 'bg.png',
               'sce_sys/livearea/contents/startup.png': 'startup.png'}
    patched = {}
    for dst, name in targets.items():
        p = os.path.join(pal, name + '.b64')
        if not os.path.exists(p):
            raise SystemExit('missing palette image: ' + p)
        data = base64.b64decode(open(p, 'rb').read())
        w, h, bd, ct = struct.unpack('>IIBB', data[16:26])
        if ct != 3:
            raise SystemExit(f'{p}: not an 8-bit palette PNG (colortype {ct})')
        patched[dst] = data
    tmp = vpk + '.tmp'
    src = zipfile.ZipFile(vpk)
    with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as out:
        for zi in src.infolist():
            out.writestr(zi, patched.get(zi.filename) or src.read(zi.filename))
    src.close()
    z = zipfile.ZipFile(tmp)
    if z.testzip() is not None:
        raise SystemExit('livearea patch: zip CRC error')
    z.close()
    os.replace(tmp, vpk)
    print('livearea palette fix ok ->', vpk, os.path.getsize(vpk), 'bytes')


if __name__ == '__main__':
    stages = sys.argv[1:] or ['build', 'link', 'vpk']
    for s in stages:
        print(f'=== {s} ===')
        if s == 'build':
            stage_build()
        elif s == 'link':
            stage_link()
        elif s == 'vpk':
            stage_vpk()
            fix_livearea(os.path.join(OUT, 'Handkerchief2000.vpk'))