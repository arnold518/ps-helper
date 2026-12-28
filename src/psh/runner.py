"""Compile a solution and run it with limits."""

import fcntl
import hashlib
import os
import re
import resource
import shutil
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from . import PshError

FLAGS = ['-std=gnu++20', '-Wall', '-Wfatal-errors']
FAST = ['-O2']
CHECKED = ['-O1', '-g', '-fsanitize=address,undefined', '-fno-sanitize-recover=all', '-D_GLIBCXX_ASSERTIONS']
OUTPUT_LIMIT = 64 * 1024 * 1024
STACK = 256 * 1024 * 1024
BITS = re.compile(rb'^[ \t]*#[ \t]*include[ \t]*<bits/stdc\+\+\.h>', re.M)


def cache_dir():
    return Path(os.environ.get('XDG_CACHE_HOME') or Path.home() / '.cache') / 'psh'


def precompiled_header(flags, notify):
    """A folder holding bits/stdc++.h.gch for exactly these flags, or None."""
    version = subprocess.run(['g++', '--version'], capture_output=True, text=True).stdout.split('\n')[0]
    key = hashlib.sha256('\0'.join([version, *flags]).encode()).hexdigest()[:16]
    folder = cache_dir() / 'pch' / key
    header = folder / 'bits' / 'stdc++.h.gch'
    if header.exists():
        return folder
    header.parent.mkdir(parents=True, exist_ok=True)
    with open(folder / 'lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if header.exists():
            return folder
        notify('Preparing bits/stdc++.h for these flags (first time only)...')
        source = folder / 'header.hpp'
        source.write_text('#include <bits/stdc++.h>\n')
        # Compiling the real header, not a file including it, is what lets
        # `#include <bits/stdc++.h>` find the result.
        listing = subprocess.run(['g++', *flags, '-M', str(source)], capture_output=True, text=True)
        real = re.search(r'(\S+/bits/stdc\+\+\.h)', listing.stdout)
        if not real:
            return None
        temporary = header.with_suffix('.tmp')
        built = subprocess.run(['g++', *flags, '-w', '-x', 'c++-header', real[1], '-o', str(temporary)],
                               capture_output=True)
        if built.returncode:
            temporary.unlink(missing_ok=True)
            return None
        temporary.replace(header)
    return folder


def compile_solution(sources, checked=False, notify=lambda message: None):
    """Compile next to the first source. Return the program, or None on errors.

    g++ writes its messages straight to the terminal, keeping its colors.
    """
    if not shutil.which('g++'):
        raise PshError('g++ is not installed.')
    flags = FLAGS + (CHECKED if checked else FAST)
    include = []
    if any(BITS.search(source.read_bytes()) for source in sources):
        folder = precompiled_header(flags, notify)
        include = ['-I', str(folder)] if folder else []
    program = sources[0].with_suffix('.check' if checked else '')
    result = subprocess.run(['g++', *flags, *include, '-o', str(program), *map(str, sources)])
    return program if result.returncode == 0 else None


@dataclass
class Result:
    status: str  # ok, time, output, crash
    detail: str
    seconds: float
    memory: int  # bytes
    output: bytes
    errors: bytes


def execute(program, input_path, seconds, memory, checked=False):
    """Run once with input from a file, in the input's folder."""
    env = dict(os.environ)
    if checked:
        # Sanitizers reserve terabytes of address space, so RLIMIT_AS cannot be used.
        env['ASAN_OPTIONS'] = f'hard_rss_limit_mb={memory // 2**20}:detect_leaks=0'
        env['UBSAN_OPTIONS'] = 'print_stacktrace=1'

    def limit():
        for kind, value in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, OUTPUT_LIMIT),
                            (resource.RLIMIT_STACK, STACK), (resource.RLIMIT_CPU, int(seconds) + 2),
                            *([] if checked else [(resource.RLIMIT_AS, memory)])):
            hard = resource.getrlimit(kind)[1]
            if hard != resource.RLIM_INFINITY:
                value = min(value, hard)
            resource.setrlimit(kind, (value, hard))

    with open(input_path, 'rb') as stdin, tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        start = time.monotonic()
        process = subprocess.Popen([str(program.resolve())], stdin=stdin, stdout=out, stderr=err, env=env,
                                   cwd=input_path.parent, preexec_fn=limit, start_new_session=True)
        timed_out = False
        try:
            code, usage, timed_out = wait(process, start + seconds)
        except BaseException:
            kill_group(process)
            process.wait()
            raise
        elapsed = time.monotonic() - start
        out.seek(0)
        err.seek(0)
        output, errors = out.read(), err.read()

    if timed_out or code == -signal.SIGXCPU:
        status, detail = 'time', f'stopped after {seconds:g} s'
    elif code == -signal.SIGXFSZ or max(len(output), len(errors)) >= OUTPUT_LIMIT:
        status, detail = 'output', f'more than {OUTPUT_LIMIT // 2**20} MB of output'
    elif code < 0:
        status, detail = 'crash', signal.Signals(-code).name
    elif code:
        status, detail = 'crash', f'exit code {code}'
    else:
        status, detail = 'ok', ''
    return Result(status, detail, elapsed, usage.ru_maxrss * 1024, output, errors)


def wait(process, deadline):
    """Wait for the process itself, so its own memory use is known."""
    timed_out = False
    delay = 0.0005
    while True:
        pid, status, usage = os.wait4(process.pid, os.WNOHANG)
        if pid:
            process.returncode = os.waitstatus_to_exitcode(status)
            if not timed_out:
                kill_group(process)
            return process.returncode, usage, timed_out
        if not timed_out and time.monotonic() >= deadline:
            timed_out = True
            kill_group(process)
        time.sleep(delay)
        delay = min(delay * 1.5, 0.01)


def kill_group(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
