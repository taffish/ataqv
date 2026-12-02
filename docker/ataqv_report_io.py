# SPDX-License-Identifier: GPL-3.0-or-later
"""TAFFISH report-only output transaction; no QC or statistical operations."""
import contextlib
import ctypes
import fcntl
import os
import shutil
import signal
import stat
import sys
import uuid


class Interrupted(BaseException):
    def __init__(self, signum):
        self.status = 128 + signum


def interrupted(signum, frame):
    raise Interrupted(signum)


def identity(st):
    return st.st_dev, st.st_ino


def open_parent(path):
    """Pin every existing parent without following directory symlinks."""
    absolute = os.path.abspath(path)
    parent, name = os.path.split(absolute)
    if not name or name in ('.', '..') or absolute == '/':
        raise ValueError('A named report directory is required')
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for part in parent.split('/'):
            if not part:
                continue
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        return absolute, name, fd
    except BaseException:
        os.close(fd)
        raise


def rename_new(fd, source, destination):
    """Linux renameat2(NOREPLACE): never replace a concurrently created entry."""
    libc = ctypes.CDLL(None, use_errno=True)
    rename = libc.renameat2
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    if rename(fd, os.fsencode(source), fd, os.fsencode(destination), 1):
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), destination)


@contextlib.contextmanager
def output_directory(path, force):
    """Stage in an owned directory; keep the previous report as a recovery copy."""
    absolute, name, parent = open_parent(path)
    stage = '.ataqv-stage-' + uuid.uuid4().hex
    backup = '.ataqv-previous-' + uuid.uuid4().hex
    created = False
    stage_identity = None
    stage_fd = None
    published = False
    old = None
    try:
        # A directory flock has no lockfile to unlink and is released on process exit.
        fcntl.flock(parent, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            old = os.stat(name, dir_fd=parent, follow_symlinks=False)
        except FileNotFoundError:
            pass
        if old is not None:
            if not stat.S_ISDIR(old.st_mode):
                raise ValueError('Existing output must be a real directory, not a symlink or file')
            if not force:
                raise FileExistsError('Output exists; use a new directory or explicit --force')
        if not shutil.rmtree.avoids_symlink_attacks:
            raise RuntimeError('Safe fd-relative directory cleanup is unavailable')
        # Defer termination only across ownership bookkeeping and the bounded commit.
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT, signal.SIGTERM})
        try:
            os.mkdir(stage, 0o700, dir_fd=parent)
            created = True
            stage_fd = os.open(stage, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
            stage_identity = identity(os.fstat(stage_fd))
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        # Forked workers inherit the pinned parent fd, so generation cannot follow
        # a renamed/replaced parent path. Only the final child directory is new.
        staged_path = '/proc/self/fd/{}'.format(stage_fd)
        yield staged_path
        _, _, current_parent = open_parent(absolute)
        try:
            if identity(os.fstat(current_parent)) != identity(os.fstat(parent)):
                raise RuntimeError('Report parent changed; original output was not replaced')
        finally:
            os.close(current_parent)
        if identity(os.stat(stage, dir_fd=parent, follow_symlinks=False)) != stage_identity:
            raise RuntimeError('Staging identity changed; refusing publication or cleanup')
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT, signal.SIGTERM})
        try:
            if old is not None:
                now = os.stat(name, dir_fd=parent, follow_symlinks=False)
                if identity(now) != identity(old):
                    raise RuntimeError('Existing report changed; refusing replacement')
                rename_new(parent, name, backup)
                if identity(os.stat(backup, dir_fd=parent, follow_symlinks=False)) != identity(old):
                    raise RuntimeError('Previous report changed during rename; recovery copy retained')
            try:
                os.fchmod(stage_fd, 0o755)
                rename_new(parent, stage, name)
                published = True
                if identity(os.stat(name, dir_fd=parent, follow_symlinks=False)) != stage_identity:
                    raise RuntimeError('Published entry changed; previous report retained')
            except BaseException:
                if old is not None:
                    try:
                        rename_new(parent, backup, name)
                    except OSError:
                        print('mkarv: rollback could not restore the name; previous report retained at {!r}'.format(os.path.join(os.path.dirname(absolute), backup)), file=sys.stderr)
                raise
            if old is not None:
                print('mkarv: previous report retained at {!r}'.format(os.path.join(os.path.dirname(absolute), backup)), file=sys.stderr)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        _, _, final_parent = open_parent(absolute)
        try:
            if identity(os.fstat(final_parent)) != identity(os.fstat(parent)):
                raise RuntimeError('Report parent changed after publication; inspect the retained outputs')
        finally:
            os.close(final_parent)
    finally:
        try:
            if created and not published:
                try:
                    current = os.stat(stage, dir_fd=parent, follow_symlinks=False)
                except FileNotFoundError:
                    current = None
                if current is not None:
                    if identity(current) != stage_identity or not stat.S_ISDIR(current.st_mode):
                        raise RuntimeError('Staging identity changed; retained for inspection')
                    shutil.rmtree(stage, dir_fd=parent)
        finally:
            if stage_fd is not None:
                os.close(stage_fd)
            os.close(parent)


def worker_signals():
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    signal.signal(signal.SIGTERM, signal.SIG_DFL)


def run(generate, args):
    """Keep signal exit status and terminate workers before cleaning their stage."""
    import multiprocessing
    old_handlers = {s: signal.signal(s, interrupted) for s in (signal.SIGINT, signal.SIGTERM)}
    try:
        with output_directory(args.directory, args.force) as destination:
            args.directory = destination
            if args.concurrency > 1:
                with multiprocessing.get_context('fork').Pool(args.concurrency, initializer=worker_signals) as pool:
                    generate(pool)
            else:
                generate(None)
        return 0
    except Interrupted as exc:
        print('mkarv: interrupted; previous report preserved', file=sys.stderr)
        return exc.status
    except (Exception, KeyboardInterrupt) as exc:
        print('mkarv: report not published: {}'.format(exc), file=sys.stderr)
        return 130 if isinstance(exc, KeyboardInterrupt) else 1
    finally:
        for signum, handler in old_handlers.items():
            signal.signal(signum, handler)
