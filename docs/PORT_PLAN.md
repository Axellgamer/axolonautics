# Port plan: Minecraft 1.21.1 to the browser

Stages are in order. Each stage ends with a GitHub Actions run and a note in
`docs/BUILD_NOTES.md`.

## Stage 0 - Fetch, decompile, probe (done, run 1)

Result of run 1 (2026-12-24): fetch passed (0.75 s), decompile passed (84 s,
5,363 `.java` files, 5.5 GiB peak), TeaVM probe failed as expected in 1 min
49 s with 292 problem messages (80 distinct). The group list and measurements
are in `docs/BUILD_NOTES.md`. The next work is stage 1.

1. `scripts/fetch_minecraft.py` downloads the official 1.21.1 client jar, its
   97 library jars and the asset index (assets optional) from Mojang.
2. `scripts/decompile.py` decompiles the client jar with Vineflower into
   `work/src`. This is the Java tree that later stages patch.
3. `:probe:generateWasmGC` feeds the unpatched client jar and all libraries to
   TeaVM 0.13.1 (wasm-gc). It is expected to fail. The error list is the port
   backlog: missing classes, missing methods, native methods, reflection.

## Stage 1 - Web class library and platform facades

What the 26.2 workspace (`target_teavm_wasm_gc/build.gradle.kts`) and
axolotl-client do, and what we copy for 1.21.1:

- Drop the desktop-only jars from the web classpath: `org.lwjgl` natives,
  log4j/slf4j, `com.mojang:logging`, `com.ibm.icu`, `text2speech`, oshi/JNA,
  Netty native epoll/kqueue.
- Provide same-name facades (same fully-qualified name, so TeaVM compiles the
  facade instead of the desktop class) for:
  - `org.lwjgl.glfw.*` -> canvas, keyboard, mouse, pointer lock (JavaScript bridge)
  - `org.lwjgl.opengl.*` -> WebGL2 calls
  - `org.lwjgl.openal.*`, `org.lwjgl.stb.*`, `org.lwjgl.freetype.*` -> Web Audio / image decode / font
  - `io.netty` transport -> WebSocket (multiplayer later)
  - `java.nio` buffers, `sun.misc.Unsafe`, file system -> browser storage
- Add the JDK classes TeaVM lacks under `teavm-compat`.

## Stage 2 - First link: 1.21.1 vanilla to the main menu

- Custom `MainClass` (like the 26.2 `wasm_gc_teavm.MainClass`) that starts the
  client with browser defaults (no login: username `Player`, assets embedded).
- Link with `:target_teavm_wasm_gc:generateWasmGC`, then `wasm-toolchain`
  style packaging into one HTML.
- Success check: the 1.21.1 main menu renders in Chromium, Play button works
  for a singleplayer world.

## Stage 3 - Singleplayer

- Run the integrated server in a Web Worker (as the 26.2 workspace's
  `target_teavm_wasm_gc_server`), save worlds in IndexedDB.
- Terrain meshing worker (`target_teavm_wasm_gc_mesh`).

## Stage 4 - NeoForge 21.1.x and Mixin

- Fetch NeoForge 21.1.x installer for 1.21.1, extract the patched classes and
  the Mixin jar (Sponge Mixin + MixinExtras, already pinned in axolotl-client's
  `scripts/fetch_minecraft.py`).
- Decide at that point: build-time Java mod loading (like melonman106's VBV
  client, which checks for injected Java classes at build time) or runtime
  loading (like axolotl-client's Java mod engine).

## Stage 5 - Create Aeronautics

- Add Create, Sable, Create Aeronautics jars for 1.21.1 NeoForge, resolve the
  missing browser APIs the same way as stage 1, then link and test.

## Open questions

- Stock TeaVM 0.13.1 wasm-gc vs the Eaglercraft patched jars (`wasm-toolchain/teavm-eagler-patch`).
- Which JDK host: 21 (game bytecode) or 25 (26.2 workspace host). TeaVM 0.13.1 runs on 21.
