import io
import tarfile
from pathlib import Path
from tempfile import TemporaryDirectory

from layer_view import LayerView


def write_layer(path, entries):
    with tarfile.open(path, 'w') as archive:
        for name, content in entries:
            info = tarfile.TarInfo(name)
            info.size = len(content)
            archive.addfile(info, io.BytesIO(content))


def main():
    with TemporaryDirectory() as directory:
        base, top = (Path(directory) / name for name in ('base.tar', 'top.tar'))
        write_layer(base, [('etc/legacy.cfg', b'old'), ('etc/app.cfg', b'v1'), ('lib/keep', b'base')])
        write_layer(top, [('etc/app.cfg', b'v2'), ('etc/.wh.legacy.cfg', b'')])
        merged = LayerView([base, top])
        print('visible:', merged.files())
        print('app config:', merged.read('etc/app.cfg'))
        try:
            merged.read('etc/legacy.cfg')
        except FileNotFoundError:
            print('legacy config hidden by whiteout')


if __name__ == '__main__':
    main()
