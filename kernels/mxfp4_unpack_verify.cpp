// CPU correctness harness. Does not initialize a GPU or load a third-party SO.
#include "mxfp4_unpack.h"
#include <cstdio>
#include <cstdint>
#include <initializer_list>

static uint32_t scalar(uint32_t q) {
    // Independent scalar E2M1 formula, not the packed lookup or sign trick.
    uint32_t result = 0;
    for (unsigned lane = 0; lane < 4; ++lane) {
        unsigned nibble = (q >> (lane * 8)) & 15;
        unsigned exponent = (nibble >> 1) & 3, mantissa = nibble & 1;
        int magnitude = exponent ? int((2 + mantissa) << (exponent - 1)) : int(mantissa);
        int value = nibble & 8 ? -magnitude : magnitude;
        result |= uint32_t(value & 255) << (lane * 8);
    }
    return result;
}
static bool check(uint32_t q) {
    return vega_mxfp4_table(q) == scalar(q) && vega_mxfp4_signed_magnitude(q) == scalar(q);
}
int main() {
    static_assert(sizeof(unsigned) == 4, "32-bit unsigned required");
    unsigned checks = 0;
    // Exhaust all 16^4 relevant low nibbles, including every negative-zero and
    // adjacent-sign combination. High nibbles are masked out by the primitive.
    for (uint32_t index = 0; index < 65536; ++index) {
        uint32_t q = 0;
        for (unsigned lane = 0; lane < 4; ++lane)
            q |= ((index >> (lane * 4)) & 15) << (lane * 8);
        for (uint32_t fill : {0U, 0xf0f0f0f0U, 0x80808080U}) {
            if (!check(q | fill)) return 1;
            ++checks;
        }
        // The second output half receives q >> 4. Cover every relevant nibble
        // combination there too, with both low-nibble backgrounds.
        for (uint32_t fill : {0U, 0x0f0f0f0fU}) {
            uint32_t packed = (q << 4) | fill;
            if (!check(packed >> 4)) return 2;
            ++checks;
        }
    }
    // All possible int8 multipliers for every decoded E2M1 value. This verifies
    // signed interpretation before a dot product; no FP scale claim is made.
    unsigned products = 0;
    for (unsigned q = 0; q < 16; ++q) {
        uint32_t word = q * 0x01010101U;
        for (int x = -128; x <= 127; ++x) {
            int decoded = int(vega_mxfp4_signed_magnitude(word) & 255);
            if (decoded >= 128) decoded -= 256;
            int expected = int(scalar(word) & 255);
            if (expected >= 128) expected -= 256;
            if (decoded * x != expected * x) return 3;
            ++products;
        }
    }
    std::printf("{\"status\":\"PASS\",\"exhaustive_four_nibble_patterns\":65536,"
                "\"packed_checks\":%u,\"signed_int8_products\":%u,"
                "\"hardware_execution\":\"NOT_RUN\",\"scope\":\"INTEGER_UNPACK_ONLY\"}\n", checks, products);
}
