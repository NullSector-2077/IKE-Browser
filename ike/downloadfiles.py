"""Private per-run download storage and publication of inspected file descriptors."""

import errno
import fcntl
import os
import secrets
import shutil
import stat
import tempfile
from contextlib import contextmanager, suppress
from pathlib import Path

DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
COPY_BLOCK = 1024 * 1024
# open(2): the filesystem has no unnamed files (FAT, exFAT, NTFS), or the kernel lacks them
NO_TMPFILE = (errno.EOPNOTSUPP, errno.EISDIR)


@contextmanager
def directory_fd(path):
    fd = os.open(path, DIRECTORY)
    try:
        yield fd
    finally:
        os.close(fd)


class DownloadStorage:
    def __init__(self, root):
        self.root = root
        self.session = None
        self.lease = None
        if root.exists():
            try:
                self._sessions(False)
            except OSError:
                pass        # failed cleanup must not prevent the browser from opening

    def _sessions(self, create):
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        with directory_fd(self.root) as root_fd:
            if os.fstat(root_fd).st_uid != os.getuid():
                raise PermissionError(errno.EACCES, os.strerror(errno.EACCES))
            os.fchmod(root_fd, 0o700)
            fcntl.flock(root_fd, fcntl.LOCK_EX)
            for entry in self.root.glob("run-*"):
                try:
                    with directory_fd(entry) as lease:
                        fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        shutil.rmtree(entry)
                except OSError:     # another instance still owns this directory, or it is not ours
                    continue
            if create:
                session = Path(tempfile.mkdtemp(prefix="run-", dir=self.root))
                lease = os.open(session, DIRECTORY)
                try:
                    fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError:
                    os.close(lease)
                    raise
                self.session, self.lease = session, lease

    def allocate(self):
        if self.session is None:
            self._sessions(True)
        return Path(tempfile.mkdtemp(dir=self.session))

    def close(self):
        if self.lease is not None:
            shutil.rmtree(self.session, ignore_errors=True)
            os.close(self.lease)
            self.lease = self.session = None


def file_stamp(fd):
    info = os.fstat(fd)
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


@contextmanager
def read_file(path, protect=False):
    """Open only a regular file, without following an unexpected link or blocking on a FIFO."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as source:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(errno.EINVAL, os.strerror(errno.EINVAL))
        if protect:
            os.fchmod(fd, 0o600)
        yield source


def require_stamp(fd, expected):
    if file_stamp(fd) != expected:
        raise OSError(errno.ESTALE, os.strerror(errno.ESTALE))


def copy_checked(source, fd, stamp, cancelled):
    """Copy the exact inspected inode with bounded memory into an unnamed target file."""
    with os.fdopen(os.dup(fd), "wb") as target:
        left = stamp[2]
        while left:
            if cancelled():
                raise OSError(errno.ECANCELED, os.strerror(errno.ECANCELED))
            block = source.read(min(left, COPY_BLOCK))
            if not block:
                raise OSError(errno.ESTALE, os.strerror(errno.ESTALE))
            target.write(block)
            left -= len(block)
        target.flush()
    require_stamp(source.fileno(), stamp)


class PreparedDownload:
    """Hold the exact verified bytes and destination directory through publication."""

    def __init__(self, fd, parent, stamp, hidden=""):
        self.fd = None              # set last: close() runs from __del__ even when dup fails
        self.parent = os.dup(parent)
        self.fd, self.stamp, self.hidden = fd, stamp, hidden

    def close(self):
        if self.fd is not None:
            if self.hidden:         # a copy that was never published
                with suppress(OSError):
                    os.unlink(self.hidden, dir_fd=self.parent)
            os.close(self.fd)
            os.close(self.parent)
            self.fd = None

    def __enter__(self):
        return self

    def __exit__(self, *_error):
        self.close()

    def __del__(self):
        self.close()


def prepare_file(source_path, expected, target, cancelled):
    """Prepare a copy only when the downloads folder is on another filesystem."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with directory_fd(target.parent.resolve(strict=True)) as parent:
        with read_file(source_path) as source:
            fd = source.fileno()
            require_stamp(fd, expected)
            if os.fstat(parent).st_dev == expected[0]:
                duplicate = os.dup(fd)
                try:
                    return PreparedDownload(duplicate, parent, expected)
                except OSError:
                    os.close(duplicate)
                    raise
            copied, hidden = copy_target(parent)
            try:
                copy_checked(source, copied, expected, cancelled)
                return PreparedDownload(copied, parent, file_stamp(copied), hidden)
            except BaseException:
                os.close(copied)
                if hidden:
                    os.unlink(hidden, dir_fd=parent)
                raise


def copy_target(parent):
    """An unnamed file, else a hidden one that is removed unless it is published."""
    try:
        return os.open(".", os.O_TMPFILE | os.O_RDWR, 0o600, dir_fd=parent), ""
    except OSError as exc:
        if exc.errno not in NO_TMPFILE:
            raise
    hidden = ".ike-%s.part" % secrets.token_hex(8)
    return os.open(hidden, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent), hidden


def public_name(name, index):
    if not index:
        return name
    stem, dot, suffix = name.rpartition(".")
    if not stem or not dot:
        return "%s (%d)" % (name, index)
    return "%s (%d).%s" % (stem, index, suffix)


def publish_file(prepared, target):
    """Link the checked inode atomically. Existing files, directories and links all win."""
    require_stamp(prepared.fd, prepared.stamp)
    if not os.path.samestat(target.parent.stat(), os.fstat(prepared.parent)):
        raise OSError(errno.ESTALE, os.strerror(errno.ESTALE))
    for index in range(100):
        name = public_name(target.name, index)
        try:
            place(prepared, name)
            return target.with_name(name)
        except FileExistsError:
            continue
    raise FileExistsError(errno.EEXIST, os.strerror(errno.EEXIST))


def place(prepared, name):
    """Give the checked file its name, never in place of an existing entry."""
    if not prepared.hidden:
        os.link("/proc/self/fd/%d" % prepared.fd, name, dst_dir_fd=prepared.parent, follow_symlinks=True)
        return
    # Without hard links the name is first taken exclusively, so the rename can replace only that.
    os.close(os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=prepared.parent))
    try:
        os.rename(prepared.hidden, name, src_dir_fd=prepared.parent, dst_dir_fd=prepared.parent)
    except OSError:
        os.unlink(name, dir_fd=prepared.parent)
        raise
    prepared.hidden = ""
