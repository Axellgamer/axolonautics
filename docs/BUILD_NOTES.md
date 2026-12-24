# Build notes

Measured on GitHub Actions `ubuntu-latest` (public repo). Run 1 saw: 4 vCPU,
15 GiB RAM (14 GiB available), 3 GiB swap, 145 GB disk, Ubuntu 26.04 image.

## Target

| Item | Value |
| --- | --- |
| Minecraft | 1.21.1 (release 2024-08-08) |
| Client jar | 26,836,906 bytes, SHA-1 `30c73b1c5da787909b2f73340419fdf13b9def88` |
| Game Java level | 21 (class file major 65) |
| Main class | `net.minecraft.client.main.Main` |
| Classes in client jar | 8,269 (without `module-info`) |
| Libraries (artifacts) | 97 jars, about 75 MB |
| Asset index | `17`, 3,913 objects, 830 MB total |

Source of these numbers: the 1.21.1 version json on piston-meta.mojang.com
(sha1 `467f556e32880aa59b8eb2d209e83d96202cf94a`).

## Toolchain

| Piece | Version | Notes |
| --- | --- | --- |
| JDK | Temurin 21.0.13+2 | Runs Gradle, Vineflower and TeaVM. 1.21.1 bytecode is Java 21. |
| Gradle | 8.14.3 | Installed by `gradle/actions/setup-gradle@v4`; no wrapper committed yet. |
| TeaVM | 0.13.1 (`org.teavm` Gradle plugin) | wasm-gc target, task `generateWasmGC`. |
| Vineflower | 1.11.2 | Pinned URL + SHA-256 in `scripts/decompile.py`. |
| Python | 3.12.16 | Runs the fetch, decompile and summary scripts. |
| Gradle JVM heap | `-Xmx12g` | `gradle.properties`. The run did not come near it yet. |

The reference 26.2 workspace uses a patched TeaVM 0.13.1 (`teavm-core-0.13.1-eagler.jar`)
for wasm-gc because stock 0.13.1 has wasm-gc codegen bugs on a graph of this
size. We start with stock 0.13.1 for the probe and move to the patched jars
when the link gets far enough to need them. The 26.2 JS target stays on stock
TeaVM, which is the fallback if wasm-gc blocks.

## Step results

"Peak RSS" is the `Maximum resident set size` from `/usr/bin/time -v`.

### Run 1 - 2026-12-24 - run 51650176148 - FAILED (expected)

| Step | Result | Peak RSS | Wall time | Notes |
| --- | --- | --- | --- | --- |
| Fetch 1.21.1 (no assets) | pass | 51 MB | 0.75 s | client jar sha1 ok, 97 library jars, asset index 17, assets skipped |
| Decompile client jar (Vineflower 1.11.2, `-Xmx6g`) | pass | 5.5 GiB | 84.2 s | 8,269 classes -> 5,363 `.java` files, warnings only |
| TeaVM wasm-gc probe (unpatched) | **fail** | not measured (see note) | 1 min 49 s | `Errors occurred during TeaVM build` |

- Run total (setup + steps + upload): 3 min 46 s. No step needed more than 16 GB.
- Fetch with assets (~830 MB) was not run yet.
- Note: peak RSS for the TeaVM step is wrong (128 MB): `/usr/bin/time -v`
  measures the `gradle` launcher, which forks a single-use daemon. The workflow
  now also prints `/sys/fs/cgroup/memory.peak` after the probe for the real peak.

## Probe findings (run 1): the 1.21.1 port backlog

Gradle output: `Execution failed for task ':probe:generateWasmGC' > Errors
occurred during TeaVM build`. The full log has 6,182 lines. TeaVM printed
292 problem messages (80 distinct). Grouped:

| Group | Messages | Examples |
| --- | ---: | --- |
| `java.util.concurrent` | 73 | `CompletableFuture`, `Executors`, `ForkJoinPool`, `ThreadFactory`, `LinkedBlockingQueue`, `ConcurrentLinkedQueue`, `ReentrantLock`, `AtomicLongArray`, `AtomicIntegerArray`, `ConcurrentHashMap(int,float,int)` |
| other `java.*` | 67 | `java.net.Proxy`/`Authenticator`, `Date.from(Instant)`, `UUID(long,long)`, `File.toPath`, `StackWalker`, `Class.getModule`, `ClassLoader.loadClass`/`getResources`, `reflect.ParameterizedType`/`Proxy`/`WildcardType`, `Process`, `FileChannel`, `RandomAccessFile.getChannel`, `Files.getFileStore`, `Math.fma`, `System.exit`/`loadLibrary`, `Runtime.addShutdownHook`/`maxMemory` |
| `sun.misc.Unsafe` | 51 | JOML `MemUtilUnsafe`, Netty, Guava |
| `com.*` (Guava and more) | 32 | `MapMakerInternalMap$Segment.lock`/`unlock` |
| `java.lang.UnsatisfiedLinkError` | 20 | reached through `org.lwjgl.system.Library.loadNative` |
| `java.security` | 8 | `MessageDigest`, `AccessController`, `Certificate`, `RuntimePermission` |
| `java.lang.management` | 1 | `ManagementFactory` |
| `org.apache.log4j` | 1 | `org.apache.log4j.Logger` (not a 1.21.1 library) |
| other | 39 | `MethodHandles.lookup`, `Class.getSigners`, `Package.getSpecificationVersion`, `SecurityManager.getClassContext`, `java.sql.Date`, `java.lang.ref` |

- No `org.lwjgl` class is missing: all LWJGL 3.3.3 jars are on the classpath.
  TeaVM reaches LWJGL only through native loading (`System.loadLibrary`,
  `UnsatisfiedLinkError`).
- The first problems are in `net.minecraft.client.main.Main` itself
  (`java.net.Proxy`, `Authenticator`), then `java.util.concurrent` and
  `sun.misc.Unsafe` through JOML, Netty and Guava.
- `log4j-api`, `log4j-core` and `log4j-slf4j2-impl` 2.22.1 are on the
  classpath; `log4j-1.2-api` is not a 1.21.1 library.

## Next step (stage 1)

1. Add `teavm-compat`: the JDK classes TeaVM lacks. Start with
   `java.util.concurrent`, `java.net.Proxy`/`Authenticator`, `java.security`
   and `StackWalker`. This alone should remove most of the 292 messages.
2. Add a web classpath: drop desktop-only jars (log4j/slf4j, ICU, oshi, JNA,
   text2speech, LWJGL) and replace them with same-name facades, as the 26.2
   target does with its `configurations` excludes and `teavm-compat`.
3. Facade `org.lwjgl.system` / `opengl` / `glfw` (and patch JOML so it does
   not pick `sun.misc.Unsafe`), then run the probe again. Goal: TeaVM reaches
   code generation for the client main class.

## Limits to remember

- A committed file must stay under 100 MB (GitHub limit). Release assets can
  be up to 2 GB. The built HTML belongs in a release asset or on Pages.
- A public-repo runner has 16 GB RAM. Incari's build (20 GB) does not fit; the
  Eaglercraft 26.2 workspace (about 10 GiB budget) does fit.
- Actions jobs stop at 6 hours; this workflow caps itself at 150 minutes.
