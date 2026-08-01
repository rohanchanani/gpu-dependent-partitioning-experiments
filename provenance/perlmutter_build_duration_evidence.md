# Perlmutter Build-Duration Evidence

The interactive collection transcript preserved one explicitly timestamped,
successful Realm benchmark rebuild on a Perlmutter GPU node. The command was:

```bash
cmake --build build_pm_deppart --target benchmark -j 8
```

The node printed:

```text
node=nid001068
build_start=2026-07-11T10:14:51-07:00
...
[100%] Built target benchmark
build_end=2026-07-11T10:19:25-07:00
```

The observed duration was therefore 274 seconds (4 minutes 34 seconds). This
was a substantial incremental build after both the image and preimage GPU
implementation headers changed: the output shows recompilation of the 1D, 2D,
and 3D image/preimage CUDA template instantiations, followed by relinking Realm
and the benchmark.

The same transcript contains a second, less precisely instrumented rebuild
after a by-field GPU implementation change. The build command was submitted at
2026-07-09T01:09:00Z and completion was observed at 2026-07-09T01:15:59Z,
about seven minutes later. Since that run did not print node-side start and end
timestamps, the 4-minute-34-second measurement above is the stronger record.

These measurements are not clean builds from an empty build directory and do
not include CMake configuration, dependency download, Realm/Legion package
installation, scheduler queue delay, or a clean LegionSolvers build. They are
appropriate as representative incremental compilation evidence only. A clean
source-build duration was not separately instrumented and should not be
reported as measured.
