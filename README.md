# Read-only container filesystem layer view

`LayerView` reads a stack of up to 16 local OCI-style tar layers from least to
most important. `files()` lists visible regular files. `read(path)` returns
their actual bytes. A `.wh.NAME` entry removes a lower entry and its descendants.
An opaque marker named `.wh..wh..opq` removes lower children of its directory.
Both operations apply before the current layer's files, regardless of tar order.

This in-memory reader supports canonical relative names, regular files and
directories in trusted local tar archives. It rejects links, special files,
noncanonical paths and duplicate paths within a layer. Each layer may contain
up to 4,096 entries and 16 MiB of regular file contents. Metadata such as modes
and owners is outside the read API. No archive is extracted to the host.

## Run locally

Python 3.9 or newer, standard library only. Demos use synthetic inputs and run offline.

```sh
python3 -m venv .venv
.venv/bin/python -m pip check
.venv/bin/python -B -m unittest -v
.venv/bin/python -B demo.py
```

The demo creates two synthetic tar layers, reads the updated `etc/app.cfg`,
and confirms that a whiteout has hidden the inherited `etc/legacy.cfg`.
