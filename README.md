# nvattest 1.2.2 on macOS

Builds the `nvattest` command-line tool from [NVIDIA attestation-sdk](https://github.com/NVIDIA/attestation-sdk) 1.2.2 (commit `9d12801`) on macOS, for Apple Silicon (arm64) and Intel (x86_64), and checks that it gives the same results as on Linux.

Version 1.2.2 ships no macOS build. This repository checks whether it can be built there without changing NVIDIA's code, and records any change that turns out to be needed in `patches/`.

## What the workflow does

For each platform (Linux x86_64, macOS arm64 on `macos-14`, macOS x86_64 on `macos-15-intel`):

1. **Pinned sources.** It fetches NVIDIA's source at the pinned commit and vcpkg at the commit pinned in `vcpkg.json`. Each checkout is checked against its expected commit.
2. **Patches.** It applies `patches/*.patch`, if there are any.
3. **Build.** It builds `nvattest` with the same recipe everywhere (`scripts/build.sh`). OpenSSL, curl, libxml2, xmlsec and zlib come from vcpkg and are linked statically.
4. **Inspection** (`scripts/inspect.sh`). On macOS, the build fails if the binary links any library outside `/usr/lib` or `/System/Library`. The step also reports the architecture, the minimum macOS version and the code signature.
5. **Sample verification.** It verifies NVIDIA's public sample GPU evidence (`scripts/run_cases.py`), with RIM and OCSP fetched from NVIDIA's public services. There are four cases, one of them with a wrong nonce.

A final job compares each macOS verdict and its claims with Linux, ignoring timestamps and unique identifiers (`scripts/compare.py`). The run fails on any difference.

## Running it

To run it, use **Actions → nvattest 1.2.2 macOS build → Run workflow**. It also runs on every push to `main`.

Each run publishes the built binaries and the recorded verdicts as artifacts.

## Minimum macOS versions

| Target | Minimum | Reason |
|---|---|---|
| arm64 | 11.0 | first macOS release on Apple Silicon |
| x86_64 | 10.15 | `std::filesystem` requires it |

## License

The scripts in this repository are released under Apache-2.0 (see `LICENSE`). NVIDIA attestation-sdk is fetched at build time and keeps its own Apache-2.0 license.
