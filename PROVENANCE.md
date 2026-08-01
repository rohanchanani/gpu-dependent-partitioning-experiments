# Evaluation Provenance

## Runtime

- Realm base commit: `9b026a46941f95a3115d8b2fb4dd43d2ca532323`
- Realm branch: `review-tiling`
- Legion commit: `26dc03e562c62b218a318b45a57d5f756afe3614`
- Legion branch: `gpudeppart`
- Realm benchmark build: CMake `Release`, C++/CUDA `-O3 -DNDEBUG`, CUDA
  architecture 80

## LegionSolvers

- Base commit: `eea439021fca3714134bdc782a38ccddec77d765`
- Branch: `main`
- Build type: `RelWithDebInfo`
- CUDA architecture: 80

## Final Data Identities

The package copies of the final CSVs are byte-identical to the files used for
the paper figures in `/Users/rohanchanani/Downloads/profiles/` at packaging
time. `CHECKSUMS.sha256` records their identities along with every other
artifact file.

## Statistical Method

Every plotted point is a median of three independent executions. Raw data and
min/max summaries are retained. No runs were dropped from the final
microbenchmark matrix; its failure table contains zero failure rows.
