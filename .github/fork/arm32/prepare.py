#!/usr/bin/env python3
"""Apply the fork-only ARMv7 (armeabi-v7a) compatibility overlay.

The upstream project builds arm64-v8a only and has a few native stages that
contain AArch64-only machine code or NEON instructions. This script prepares a
clean checkout on the CI runner for an ARM32 build without committing any edits
to upstream-owned files on the fork's main branch.
"""

from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[3]
OVERLAY = Path(__file__).resolve().parent


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"ARM32 overlay: expected one occurrence of {label}, found {count}")
    return text.replace(old, new, 1)


def patch(path: Path, transform) -> None:
    original = path.read_text(encoding="utf-8")
    updated = transform(original)
    if updated == original:
        raise SystemExit(f"ARM32 overlay did not change {path}")
    path.write_text(updated, encoding="utf-8", newline="\n")


def patch_gradle(text: str) -> str:
    text = replace_once(
        text,
        '            abiFilters += listOf("arm64-v8a")',
        '            abiFilters += listOf("armeabi-v7a")',
        "app/build.gradle.kts ABI filter",
    )
    return text


def patch_cmake(text: str) -> str:
    text = replace_once(
        text,
        'file(GLOB ULTRAHDR_NEON_SOURCES "${ULTRAHDR_SOURCE_DIR}/lib/src/dsp/arm/*.cpp")\n',
        "# ARM32 fork: UltraHDR's ARM NEON kernels are AArch64-only.\nset(ULTRAHDR_NEON_SOURCES)\n",
        "UltraHDR NEON source glob",
    )
    text = replace_once(
        text,
        "    UHDR_ENABLE_INTRINSICS\n",
        "",
        "UltraHDR ARM intrinsics define",
    )
    text = replace_once(
        text,
        """set_source_files_properties(
    mgc_denoise_static/mgc_raisr_driver.cpp
    mgc_denoise_static/mgc_polysharp_driver.cpp
    mgc_denoise_static/mgc_raisr_jni.cpp
    PROPERTIES
    COMPILE_OPTIONS "-fno-fast-math;-ffp-contract=off"
)
""",
        "",
        "MGC per-source compile options",
    )
    # Only edit the my-native-lib source list; those filenames also occur in
    # configure_file() and other source lists elsewhere in the file.
    start = text.index("add_library(my-native-lib SHARED")
    end = text.index("\n)\n\n# Fotufilm mirrors", start) + 3
    sources = text[start:end]
    sources = replace_once(
        sources,
        "    raw_packed_unpack.cpp\n",
        "    raw_packed_unpack_arm32.cpp\n",
        "RAW unpack source",
    )
    sources = replace_once(
        sources,
        "    mgc_denoise_static/mgc_raisr_jni.cpp\n",
        "    mgc_denoise_static/mgc_raisr_arm32_stub.cpp\n",
        "MGC RAISR JNI source",
    )
    for snippet, label in (
        ("    mgc_denoise_static/mgc_raisr_driver.cpp\n", "MGC RAISR driver"),
        ("    mgc_denoise_static/mgc_polysharp_driver.cpp\n", "MGC Polysharp driver"),
        ('    "${MGC_RAISR_ASM}"\n', "MGC RAISR assembly"),
        ('    "${MGC_RAISR_TABLES_ASM}"\n', "MGC RAISR tables assembly"),
        ('    "${MGC_POLYSHARP_ASM}"\n', "MGC Polysharp assembly"),
    ):
        sources = replace_once(sources, snippet, "", label)
    text = text[:start] + sources + text[end:]
    return text


def patch_native_lib(text: str) -> str:
    text = replace_once(
        text,
        "#include <arm_neon.h>\n",
        "#if defined(__aarch64__)\n#include <arm_neon.h>\n#endif\n",
        "native-lib NEON include",
    )
    old_block = """    for (; x + 8 <= sourceWidth; x += 8) {
      const uint16x8x4_t rgba = vld4q_u16(sourceRow + x * 4);
      uint16x8x3_t rgb;
      rgb.val[0] = rgba.val[0];
      rgb.val[1] = rgba.val[1];
      rgb.val[2] = rgba.val[2];
      vst3q_u16(destinationRow + x * 3, rgb);
    }
"""
    new_block = """#if defined(__aarch64__)
    for (; x + 8 <= sourceWidth; x += 8) {
      const uint16x8x4_t rgba = vld4q_u16(sourceRow + x * 4);
      uint16x8x3_t rgb;
      rgb.val[0] = rgba.val[0];
      rgb.val[1] = rgba.val[1];
      rgb.val[2] = rgba.val[2];
      vst3q_u16(destinationRow + x * 3, rgb);
    }
#endif
"""
    return replace_once(text, old_block, new_block, "native-lib RGBA16 tile NEON loop")


def main() -> None:
    patch(ROOT / "app/build.gradle.kts", patch_gradle)
    patch(ROOT / "app/src/main/cpp/CMakeLists.txt", patch_cmake)
    patch(ROOT / "app/src/main/cpp/native-lib.cpp", patch_native_lib)

    shutil.copyfile(
        OVERLAY / "raw_packed_unpack_arm32.cpp",
        ROOT / "app/src/main/cpp/raw_packed_unpack_arm32.cpp",
    )
    shutil.copyfile(
        OVERLAY / "mgc_raisr_arm32_stub.cpp",
        ROOT / "app/src/main/cpp/mgc_denoise_static/mgc_raisr_arm32_stub.cpp",
    )
    print(f"Applied ARM32 overlay to {ROOT}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"ARM32 overlay failed: {error}", file=sys.stderr)
        raise
