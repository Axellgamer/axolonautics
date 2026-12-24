# Axolonautics Client

Minecraft: Java Edition **1.21.1** in the browser, built from source.

The end goal is a browser client that can load **NeoForge 21.1.x** mods and then
**Create Aeronautics**. This repository starts that path: first get vanilla
1.21.1 to the main menu in a browser with singleplayer, then add NeoForge,
then mods.

- Owner: AXOLOCHI (Axellgamer)
- Status: stage 0 (fetch, decompile and TeaVM probe on GitHub Actions)
- No game code and no assets are committed. GitHub Actions downloads them from
  Mojang's public servers and builds them there.

## Why we build our own port

No public source code for an Eaglercraft 1.21.1 client exists (checked
2026-12-24). The working 1.21.1 browser builds (IdeunClient) are closed source,
and the RaveTek 1.21.1 mirrors are stubs or contain injected malicious code.
So we build the 1.21.1 port ourselves, using official Minecraft 1.21.1 files.

## Layout

| Path | What it is |
| --- | --- |
| `port_version.json` | Pinned Minecraft 1.21.1 client SHA-1, Java level, TeaVM version |
| `scripts/fetch_minecraft.py` | Downloads the official 1.21.1 client jar, libraries and assets |
| `scripts/decompile.py` | Decompiles the client jar with Vineflower into `work/src` |
| `scripts/summarize_teavm.py` | Short summary of a TeaVM link log |
| `probe/` | Stage 0 TeaVM (wasm-gc) probe of the unpatched 1.21.1 client |
| `.github/workflows/build.yml` | Runs the stages on a GitHub Actions runner (16 GB RAM) |
| `docs/BUILD_NOTES.md` | Java, TeaVM, memory and time notes, measured on Actions |
| `docs/PORT_PLAN.md` | The stages from 1.21.1 jar to modded browser client |

## How to run

Actions tab -> **Build 1.21.1 client** -> *Run workflow*. Set `assets` to
`true` when the assets (~830 MB) are needed.

## Credits

- Fetch and build pattern: `Axellgamer/axolotl-client` and `chiikabu/webcraft`.
- TeaVM wasm-gc setup reference: `kingjoeishere/Eaglercraft-26.2-u2-workspace`
  and `melonman106/Eagler-26.2-Client`.
- Minecraft is a trademark of Mojang Studios. This project is not affiliated
  with or endorsed by Mojang or Microsoft. You need to own Minecraft: Java
  Edition to play.
