# Build notes

Measured on GitHub Actions `ubuntu-latest` (public repo): 4 vCPU, 16 GB RAM,
14 GB SSD, Linux x64.

## Target

| Item | Value |
| --- | --- |
| Minecraft | 1.21.1 (release 2024-08-08) |
| Client jar | 26,836,906 bytes, SHA-1 `30c73b1c5da787909b2f73340419fdf13b9def88` |
| Game Java level | 21 (class file major 65) |
| Main class | `net.minecraft.client.main.Main` |
| Libraries (artifacts) | 97 jars, about 75 MB |
| Asset index | `17`, 830 MB total, 3,700+ objects |

Source of these numbers: the 1.21.1 version json on piston-meta.mojang.com
(sha1 `467f556e32880aa59b8eb2d209e83d96202cf94a`).

## Toolchain

| Piece | Version | Notes |
| --- | --- | --- |
| JDK | Temurin 21 | Runs Gradle, Vineflower and TeaVM. 1.21.1 bytecode is Java 21. |
| Gradle | 8.14.3 | Installed by `gradle/actions/setup-gradle@v4`; no wrapper committed yet. |
| TeaVM | 0.13.1 (`org.teavm` Gradle plugin) | wasm-gc target, task `generateWasmGC`. |
| Vineflower | 1.11.2 | Pinned URL + SHA-256 in `scripts/decompile.py`. |
| Python | 3.12 | Runs the fetch, decompile and summary scripts. |
| Runner memory | 16 GB | `gradle.properties`: `-Xmx12g` for the Gradle JVM. |

The reference 26.2 workspace uses a patched TeaVM 0.13.1 (`teavm-core-0.13.1-eagler.jar`)
for wasm-gc because stock 0.13.1 has wasm-gc codegen bugs on a graph of this
size. We start with stock 0.13.1 for the probe and move to the patched jars
when the link gets far enough to need them. The 26.2 JS target stays on stock
TeaVM, which is the fallback if wasm-gc blocks.

## Step results

Fill this table after each Actions run. "Peak RSS" is the `Maximum resident
set size` printed by `/usr/bin/time -v`.

| Step | Result | Peak RSS | Wall time | Notes |
| --- | --- | --- | --- | --- |
| Fetch 1.21.1 (no assets) | to be measured | | | client 26.8 MB + 97 jars (75 MB) + asset index |
| Fetch 1.21.1 (with assets) | not run yet | | | + about 830 MB |
| Decompile client jar (Vineflower 1.11.2) | to be measured | | | |
| TeaVM wasm-gc probe (unpatched) | to be measured | | | expected to fail with a missing-class list |

## Limits to remember

- A committed file must stay under 100 MB (GitHub limit). Release assets can
  be up to 2 GB. The built HTML belongs in a release asset or on Pages.
- A public-repo runner has 16 GB RAM. Incari's build (20 GB) does not fit; the
  Eaglercraft 26.2 workspace (about 10 GiB budget) does fit.
- Actions jobs stop at 6 hours; this workflow caps itself at 150 minutes.
