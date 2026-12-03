"""Pinned directory ownership for packaging cleanup; never follow replacements."""
import os
from pathlib import Path
import stat

FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC

def identity(value):
    return value.st_dev, value.st_ino

class Directory:
    def __init__(self, path):
        self.path = Path(path).absolute()
        self.chain = []
        self.fd = None
        try:
            parent = os.open('/', FLAGS)
            self.chain.append((parent, None, identity(os.fstat(parent))))
            for part in self.path.parts[1:]:
                child = os.open(part, FLAGS, dir_fd=parent)
                self.chain.append((child, part, identity(os.fstat(child))))
                parent = child
            self.fd = parent
        except BaseException:
            self.close()
            raise

    def check(self):
        for index, (fd, name, expected) in enumerate(self.chain):
            current = os.fstat(fd) if index == 0 else os.stat(
                name, dir_fd=self.chain[index - 1][0], follow_symlinks=False)
            if not stat.S_ISDIR(current.st_mode) or identity(current) != expected:
                raise OSError('directory identity/parent changed; preserved: ' + str(self.path))

    def access(self):
        self.check()
        # Linux is the supported container runtime; macOS only runs local unit fixtures.
        return Path('/proc/self/fd') / str(self.fd) if Path('/proc/self/fd').is_dir() else self.path

    def close(self):
        for fd, _, _ in reversed(self.chain):
            os.close(fd)
        self.chain.clear()
        self.fd = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

def clear_directory(fd):
    """Delete only descendants reached through the owned, opened directory."""
    for name in os.listdir(fd):
        before = os.stat(name, dir_fd=fd, follow_symlinks=False)
        if stat.S_ISDIR(before.st_mode):
            child = os.open(name, FLAGS, dir_fd=fd)
            try:
                if identity(os.fstat(child)) != identity(before):
                    raise OSError('child directory changed before cleanup: ' + name)
                clear_directory(child)
                after = os.stat(name, dir_fd=fd, follow_symlinks=False)
                if identity(after) != identity(before) or not stat.S_ISDIR(after.st_mode):
                    raise OSError('child directory changed during cleanup: ' + name)
                os.rmdir(name, dir_fd=fd)
            finally:
                os.close(child)
        else:
            after = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if identity(after) != identity(before):
                raise OSError('child changed during cleanup: ' + name)
            os.unlink(name, dir_fd=fd)

def remove_owned(parent, name, expected):
    """Refuse changed parents/roots; leaf links are unlinked, never traversed."""
    parent.check()
    current = os.stat(name, dir_fd=parent.fd, follow_symlinks=False)
    if not stat.S_ISDIR(current.st_mode) or identity(current) != expected:
        raise OSError('owned directory replaced; preserved: ' + name)
    child = os.open(name, FLAGS, dir_fd=parent.fd)
    try:
        if identity(os.fstat(child)) != expected:
            raise OSError('owned directory changed while opening: ' + name)
        clear_directory(child)
        parent.check()
        current = os.stat(name, dir_fd=parent.fd, follow_symlinks=False)
        if not stat.S_ISDIR(current.st_mode) or identity(current) != expected:
            raise OSError('owned directory changed during cleanup: ' + name)
        os.rmdir(name, dir_fd=parent.fd)
    finally:
        os.close(child)
