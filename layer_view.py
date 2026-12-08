"""Read the merged filesystem of a restricted OCI-style tar layer stack."""
import tarfile


_MAX_FILES = 4096
_MAX_BYTES = 16 * 1024 * 1024


class UnsupportedLayer(ValueError):
    """The archive contains entries outside the supported layer format."""


def _path(name):
    parts = tuple(name.split('/'))
    if not name or any(part in ('', '.', '..') for part in parts):
        raise UnsupportedLayer(f'expected a canonical relative path: {name!r}')
    return parts


def _remove(entries, target, *, descendants_only=False):
    for path in tuple(entries):
        if path[:len(target)] == target and (not descendants_only or len(path) > len(target)):
            del entries[path]


def _read_layer(path):
    changes, removals, opaque = {}, [], []
    seen = set()
    total = 0
    with tarfile.open(path, mode='r:*') as archive:
        for count, member in enumerate(archive, 1):
            if count > _MAX_FILES:
                raise UnsupportedLayer('too many layer members')
            key = _path(member.name)
            if key in seen:
                raise UnsupportedLayer(f'duplicate path: {member.name}')
            seen.add(key)
            leaf = key[-1]
            if leaf.startswith('.wh.'):
                if not member.isfile() or member.size != 0:
                    raise UnsupportedLayer('whiteout must be an empty regular file')
                if leaf == '.wh..wh..opq':
                    opaque.append(key[:-1])
                else:
                    target = leaf[4:]
                    if target in ('', '.', '..') or target.startswith('.wh.'):
                        raise UnsupportedLayer('invalid whiteout target')
                    removals.append(key[:-1] + (target,))
            elif member.isdir():
                changes[key] = None
            elif member.isfile() and not member.issparse():
                total += member.size
                if total > _MAX_BYTES:
                    raise UnsupportedLayer('layer payload exceeds 16 MiB')
                with archive.extractfile(member) as payload:
                    changes[key] = payload.read()
            else:
                raise UnsupportedLayer(f'unsupported entry: {member.name}')
    return changes, removals, opaque


class LayerView:
    def __init__(self, layers):
        self._entries = {}
        for count, layer in enumerate(layers, 1):
            if count > 16:
                raise UnsupportedLayer('at most 16 layers are supported')
            changes, removals, opaque = _read_layer(layer)
            for target in removals:
                _remove(self._entries, target)
            for target in opaque:
                _remove(self._entries, target, descendants_only=True)
            required_dirs = {p[:i] for p in list(changes) + opaque + removals
                             for i in range(1, len(p))}
            required_dirs.update(p for p in opaque if p)
            for directory in sorted(required_dirs, key=len):
                if directory in changes and changes[directory] is not None:
                    raise UnsupportedLayer('file has a child in the same layer')
                self._entries[directory] = None
            for path, value in changes.items():
                if value is not None:
                    _remove(self._entries, path)
                self._entries[path] = value

    def files(self):
        return tuple(sorted('/'.join(path) for path, value in self._entries.items() if value is not None))

    def read(self, name):
        value = self._entries.get(_path(name))
        if value is None:
            raise FileNotFoundError(name)
        return value
