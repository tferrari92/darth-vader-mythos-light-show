#!/usr/bin/env python3
"""Compiles both sketches and puts them in the simulator (firmware.js).

    python3 simulator/build.py            compile
    python3 simulator/build.py --test     compile, then run every show and fault (needs Node)
    python3 simulator/build.py --serve    compile, then open the simulator in the browser

Needs arduino-cli and the same libraries as the real boards. MultiRGBWLeds is taken from
the folder next to this repo; use --library PATH if it is somewhere else.
"""
import argparse, base64, functools, http.server, re, subprocess, sys, tempfile, webbrowser
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent


def compile_sketch(sketch, library, out):
    command = ['arduino-cli', 'compile', '--fqbn', 'arduino:avr:nano', '--output-dir', str(out)]
    if library:
        command += ['--library', str(library)]
    subprocess.run(command + [str(REPO / sketch)], check=True)
    return out / f'{sketch}.ino.hex'


def read_hex(path):
    """Intel HEX to raw bytes."""
    memory = bytearray()
    for line in Path(path).read_text().split():
        record = bytes.fromhex(line[1:])
        if sum(record) & 255:
            sys.exit(f'Damaged line in {path}: {line}')
        size, address, kind = record[0], record[1] << 8 | record[2], record[3]
        if kind == 0:
            memory.extend(b'\xff' * (address + size - len(memory)))
            memory[address:address + size] = record[4:4 + size]
    return bytes(memory)


def define(name):
    source = (REPO / 'accessory/accessory.ino').read_text()
    return int(re.search(rf'^#define {name} (\d+)', source, re.M).group(1))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--library', type=Path, default=REPO.parent / 'MultiRGBWLeds')
    p.add_argument('--hex', nargs=2, metavar=('MAIN', 'ACCESSORY'), help='use these .hex files instead of compiling')
    p.add_argument('--test', action='store_true')
    p.add_argument('--serve', action='store_true')
    a = p.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        if a.hex:
            files = a.hex
        else:
            files = [compile_sketch('master', a.library, Path(tmp) / 'main'),
                     compile_sketch('accessory', None, Path(tmp) / 'accessory')]
        main_code, accessory_code = (base64.b64encode(read_hex(f)).decode() for f in files)
    (HERE / 'firmware.js').write_text(
        '// Made by build.py from master.ino and accessory.ino. Do not edit.\n'
        'const FIRMWARE = {\n'
        f'  front: {define("NUM_FRONT")}, // LEDs of each strip\n'
        f'  rear: {define("NUM_REAR")},\n'
        f'  main: "{main_code}",\n'
        f'  accessory: "{accessory_code}",\n'
        '};\n')
    print('simulator/firmware.js is up to date')

    if a.test and subprocess.run(['node', str(HERE / 'test.js')]).returncode:
        sys.exit(1)
    if a.serve:
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(HERE))
        with http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
            url = f'http://127.0.0.1:{server.server_port}/'
            print(f'{url}   (Ctrl+C to stop)')
            webbrowser.open(url)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == '__main__':
    main()
