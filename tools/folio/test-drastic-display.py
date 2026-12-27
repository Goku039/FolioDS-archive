"""Test the staged SuperDrastic runner and launcher without devices or game files."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


def check(runner, launcher, root):
    # Redirect all system clock accesses to fixtures even on an ARM host.
    script = root / 'superdrastic-run'
    script.write_text(runner.read_text().replace('/sys/', str(root / 'sys') + '/'))
    cpu = root / 'sys/devices/system/cpu/cpufreq/policy0/scaling_max_freq'
    cpu.parent.mkdir(parents=True)
    lib = root / 'test.so'
    subprocess.run(['cc', '-shared', '-fPIC', '-x', 'c', '-', '-o', lib],
                   input=b'void placeholder(void) {}\n', check=True)
    fake = root / 'drastic'
    fake.write_text("""#!/bin/sh
echo "${LD_PRELOAD:-plain}" >> starts
echo 400 > "$CPU_TEST"
case "$TEST" in
    crashed) exit 1 ;;
    failed) echo "passthrough: modeset failed" > "$DSFLIP_STATE" ;;
    *) echo ready > "$DSFLIP_STATE" ;;
esac
sleep 0.3
exit "$RC"
""")
    fake.chmod(0o700)
    starts, state = root / 'starts', root / 'state'
    for case, rc, expect in [('missing', 0, 74), ('failed', 0, 74), ('crashed', 0, 74),
                             ('ready', 0, 0), ('runtime-error', 17, 17)]:
        starts.write_text('')
        state.write_text('ready\n')  # A stale ready file must not mask startup failure.
        cpu.write_text('1800\n')
        env = dict(PATH=os.environ['PATH'], DSFLIP_HANDOVER='none',
                   DSFLIP_STATE=str(state), DSFLIP_GPU_CLOCKS='0', DSFLIP_AUDIO_RATE='0',
                   DSFLIP_LIB=str(root / 'missing.so' if case == 'missing' else lib),
                   DSFLIP_FALLBACK='1', TEST=case, RC=str(rc), CPU_TEST=str(cpu))
        p = subprocess.run(['sh', script, fake, 'Test.nds'], cwd=root, env=env,
                           capture_output=True, timeout=10, text=True)
        assert p.returncode == expect, (case, p)
        assert starts.read_text().splitlines() == ([] if case == 'missing' else [str(lib)])
        assert ('Folio DS: ' in p.stderr) == (expect == 74), p
        assert cpu.read_text() == '1800\n'
        print('PASS runner', case, 'exit', expect)

    # Run only display selection and the final overrides against fixtures.
    launch = launcher.read_text()
    select = launch[:launch.index('if [ ! -x $D/drastic ]')]
    env_start = launch.index('export DSFLIP_LIB="$folio_lib"')
    overrides = launch[env_start:launch.index('\nfi', env_start)+3]
    drm = root / 'drm'
    (drm / 'card0/device').mkdir(parents=True)
    uevent = drm / 'card0/device/uevent'
    (root / 'libsuperdrastic.so').touch()
    script.chmod(0o700)
    for num in (1, 2):
        (drm / f'card0-Virtual-{num}').mkdir()
    select = select.replace('/sys/class/drm', str(drm)).replace('SD=/usr/lib/superdrastic', f'SD="{root}"')
    probe = select + overrides + '\nprintf "%s %s %s" "$DSFLIP_LIB" "$DSFLIP_SHADER" "$SDL_AUDIODRIVER"'
    for driver, panels, target in [('virtio-pci', 0, 'missing'), ('virtio-pci', 0, 'vm'),
                                   ('rockchip', 0, 'native'), ('virtio-pci', 2, 'native')]:
        uevent.write_text('DRIVER=' + driver + '\n')
        if target == 'vm':
            (root / 'libsuperdrastic-vm.so').touch()
        for i in range(panels):
            (drm / f'card1-DSI-{i+1}').mkdir()
        p = subprocess.run(['sh', '-c', probe], capture_output=True, text=True,
                           env=dict(PATH=os.environ['PATH'], DSFLIP_SHADER='lcd', SDL_AUDIODRIVER='alsa'))
        assert p.returncode == (74 if target == 'missing' else 0), p
        if target == 'vm':
            assert p.stdout == str(root / 'libsuperdrastic-vm.so') + ' none dummy', p
        elif target == 'native':
            assert p.stdout == str(root / 'libsuperdrastic.so') + ' lcd alsa', p
        print('PASS display', driver, panels, 'DSI panels, path', target)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions must be enabled')
    with TemporaryDirectory() as tmp:
        check(Path(sys.argv[1]), Path(sys.argv[2]), Path(tmp))
