#include "raw_packed_unpack.h"

namespace photon {

// ARM32 compatibility fallback: the upstream implementation's AArch64 NEON
// table lookup has no ARMv7 equivalent. These scalar loops produce the same
// tightly packed uint16 Bayer output for RAW10 and RAW12.
void UnpackRaw10(const uint8_t *source, uint16_t *destination, size_t width,
                 size_t height, size_t rowStride) {
  for (size_t y = 0; y < height; ++y) {
    const uint8_t *input = source + y * rowStride;
    uint16_t *output = destination + y * width;
    for (size_t x = 0; x < width; x += 4, input += 5, output += 4) {
      const uint8_t low = input[4];
      output[0] = (static_cast<uint16_t>(input[0]) << 2) | (low & 3);
      output[1] = (static_cast<uint16_t>(input[1]) << 2) | ((low >> 2) & 3);
      output[2] = (static_cast<uint16_t>(input[2]) << 2) | ((low >> 4) & 3);
      output[3] = (static_cast<uint16_t>(input[3]) << 2) | (low >> 6);
    }
  }
}

void UnpackRaw12(const uint8_t *source, uint16_t *destination, size_t width,
                 size_t height, size_t rowStride) {
  for (size_t y = 0; y < height; ++y) {
    const uint8_t *input = source + y * rowStride;
    uint16_t *output = destination + y * width;
    for (size_t x = 0; x < width; x += 2, input += 3, output += 2) {
      const uint8_t low = input[2];
      output[0] = (static_cast<uint16_t>(input[0]) << 4) | (low & 15);
      output[1] = (static_cast<uint16_t>(input[1]) << 4) | (low >> 4);
    }
  }
}

} // namespace photon
