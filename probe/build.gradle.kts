import org.teavm.gradle.api.OptimizationLevel

// Stage 0 probe: feed the official Minecraft 1.21.1 client jar and its
// libraries to TeaVM (wasm-gc) and record what TeaVM says is missing.
// The game is NOT patched yet; this run only measures the port backlog.

plugins {
    java
    id("org.teavm") version "0.13.1"
}

java {
    toolchain {
        languageVersion = JavaLanguageVersion.of(21)
    }
}

val mcDir = rootProject.file(".minecraft")

repositories {
    mavenCentral()
    maven("https://libraries.minecraft.net")
}

dependencies {
    implementation(files(mcDir.resolve("versions/1.21.1/1.21.1.jar")))
    implementation(fileTree(mcDir.resolve("libraries")) { include("**/*.jar") })
    implementation(teavm.libs.jso)
    implementation(teavm.libs.jsoApis)
}

tasks.withType<JavaCompile>().configureEach {
    options.encoding = "UTF-8"
}

teavm {
    all {
        mainClass = "net.minecraft.client.main.Main"
    }
    wasmGC {
        targetFileName = "client.wasm"
        obfuscated = true
        debugInformation = false
        // NONE keeps the probe fast; errors are reported before code generation.
        optimization = OptimizationLevel.NONE
        strict = true
    }
}
