/* SPDX-License-Identifier: MIT */
#include <assert.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef unsigned char u8;
extern u8 *SHA256(const u8 *, size_t, u8 *);
#define sha256 SHA256
#define SHA256_DIGEST_SIZE 32
#define module_param_named(...)
#define MODULE_PARM_DESC(...)
#define dev_info(...)
#define pci_name(p) ((p)->slot)
static bool fail_alloc;
#define devm_kzalloc(dev, size, flags) (fail_alloc ? NULL : calloc(1, size))
struct pci_dev { const char *slot; unsigned vendor, device, revision, subsystem_vendor, subsystem_device; };
struct amdgpu_device { struct pci_dev *pdev; u8 *bios; size_t bios_size; };
#include "vr_green.h"

int main(int argc, char **argv)
{
    assert(argc == 2);
    FILE *f = fopen(argv[1], "rb");
    u8 image[64512], saved[64512];
    assert(f && fread(image, 1, sizeof image, f) == sizeof image && fgetc(f) == EOF);
    fclose(f);
    memcpy(saved, image, sizeof image);
    struct pci_dev p = {"0000:06:00.0", 0x1002, 0x6860, 0, 0x1002, 0x0c35};
    struct amdgpu_device a = {&p, image, sizeof image};
    assert(vr_green_display(&a, image) == image);
    vr_green_dp = true;
    p.slot = "0000:03:00.0";
    assert(vr_green_display(&a, image) == image);
    p.slot = "0000:06:00.0";
    image[1] ^= 1;
    assert(vr_green_display(&a, image) == image);
    image[1] ^= 1;
    fail_alloc = true;
    assert(vr_green_display(&a, image) == image);
    fail_alloc = false;
    u8 *copy = vr_green_display(&a, image);
    assert(copy != image && !memcmp(saved, image, sizeof image));
    for (unsigned i = 0; i < sizeof image; i++)
        if (i != 2 && i != 0x8ede && i != 0x8edf) assert(copy[i] == saved[i]);
    unsigned start = copy[0x8ede] + 256u * copy[0x8edf];
    assert(start == 64512 && copy[2] * 512 == 65024);
    assert(sizeof vr_paths == 313 && start + sizeof vr_paths <= 65024);
    assert(!memcmp(copy + start, vr_paths, sizeof vr_paths));
    unsigned n = 0;
    assert(copy[start + 6] == 9);
    for (int i = 0; i < 9; i++) {
        u8 *path = copy + start + 8 + 16 * i;
        if (path[4] || path[5]) {
            assert(path[0] == 0x13);
            assert(path[2] + 256u * path[3] < sizeof vr_paths);
            n++;
        }
    }
    assert(n == 6);
    free(copy);
    puts("PASS: disabled, wrong PCI, changed image, allocation failure, immutable original, six logical DP paths");
}
