#include <amdgpu_drm.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <unistd.h>
int main(int argc, char **argv) {
  if (argc != 2)
    return 2;
  int fd = open(argv[1], O_RDONLY | O_CLOEXEC);
  if (fd < 0) {
    perror("open");
    return 1;
  }
  struct drm_amdgpu_info_device d = {0};
  struct drm_amdgpu_info info = {.return_pointer = (uintptr_t)&d,
                                 .return_size = sizeof d,
                                 .query = AMDGPU_INFO_DEV_INFO};
  if (ioctl(fd, DRM_IOCTL_AMDGPU_INFO, &info)) {
    perror("device info");
    return 1;
  }
  close(fd);
  printf("%s PCI %04x rev %02x chip %u ext %u engines %u arrays %u max %u "
         "active %u\n",
         argv[1], d.device_id, d.pci_rev, d.chip_rev, d.external_rev,
         d.num_shader_engines, d.num_shader_arrays_per_engine, d.num_cu_per_sh,
         d.cu_active_number);
  if (d.device_id != 0x6860 || d.num_shader_engines != 4 ||
      d.num_shader_arrays_per_engine != 1 || d.num_cu_per_sh != 16)
    return 3;
  unsigned total = 0;
  for (unsigned i = 0; i < 4; i++) {
    unsigned active = d.cu_bitmap[i][0];
    unsigned count = __builtin_popcount(active);
    printf("SE%u active %04x inactive %04x count %u\n", i, active,
           0xffff & ~active, count);
    total += count;
  }
  return total != d.cu_active_number;
}
