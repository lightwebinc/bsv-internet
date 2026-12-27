# Examples for chapters 10 to 12

Builds every worked example of chapters 10, 11 and 12 and decodes each
one back. It reads the published vectors in `vectors/` with the second,
independent reader there (`vectors/beefip.py`), so it needs Python 3 and
nothing else.

```sh
python3 examples.py
```

The record examples of chapter 12 come from the public vectors of
[bvpc](https://github.com/lightwebinc/bvpc) (`vrec/testdata`). Point the
tool at a checkout to print them:

```sh
python3 examples.py --bvpc /path/to/bvpc
```

Where no vector is published (the hop carrier, the usage tree), the tool
builds the example from the layout in the specification and says so.
The output is the same on every run.
