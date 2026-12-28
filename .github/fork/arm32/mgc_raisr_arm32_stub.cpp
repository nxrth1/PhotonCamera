#include <jni.h>

// The upstream MGC RAISR/Polysharp finish stage is lifted AArch64 machine code
// and cannot execute on ARMv7. Returning a failure makes the existing Kotlin
// caller fall back to the normal Lanczos-3 output path.
extern "C" JNIEXPORT jint JNICALL
Java_com_hinnka_mycamera_raw_MgcRaisrUpscale_nativeUpscaleBitmap(
    JNIEnv *, jclass, jobject, jobject, jfloat, jfloat, jfloat) {
  return -1;
}

extern "C" JNIEXPORT jint JNICALL
Java_com_hinnka_mycamera_raw_MgcRaisrUpscale_nativeUpscaleTile(
    JNIEnv *, jclass, jobject, jint, jint, jint, jint, jint, jint, jobject,
    jfloat, jfloat, jfloat) {
  return -1;
}
