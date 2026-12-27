# Patches

Changes to NVIDIA attestation-sdk 1.2.2 (commit `9d12801`) needed to build or run on macOS, applied in file-name order by the workflow. Each patch must apply cleanly with `git apply` and come with an explanation of why it is needed.

## 0001-static-build-skip-cmake-package-export.patch

Not specific to macOS: needed for any static build (`BUILD_SHARED_LIBS=OFF`), Linux included. In 1.2.2, `install(EXPORT nvatTargets)` is unconditional. With a static `libnvat`, that export lists the private dependencies `jwt-cpp`, `nlohmann_json` and `regorus_ffi`, which are in no export set, so CMake's generate step fails:

```
CMake Error: install(EXPORT "nvatTargets" ...) includes target "nvat" which requires target "own-jwt-cpp" that is not in any export set.
```

The patch keeps the CMake package export for shared builds only. It changes nothing in the code that is compiled.
