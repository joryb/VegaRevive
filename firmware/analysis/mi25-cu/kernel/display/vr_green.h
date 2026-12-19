/* SPDX-License-Identifier: MIT */
#include "vr_green_data.h"

static bool vr_green_dp;
module_param_named(vegarevive_green_dp, vr_green_dp, bool, 0444);
MODULE_PARM_DESC(vegarevive_green_dp, "Try HP display paths on the verified green MI25");

/* Only DC consumes the copy. The ATOM executor retains its original buffer. */
static void *vr_green_display(struct amdgpu_device *adev, void *original)
{
	const struct pci_dev *p = adev->pdev;
	u8 hash[SHA256_DIGEST_SIZE];
	u8 *copy;

	if (!vr_green_dp || !p || strcmp(pci_name(p), "0000:06:00.0") ||
	    p->vendor != 0x1002 || p->device != 0x6860 || p->revision != 0 ||
	    p->subsystem_vendor != 0x1002 || p->subsystem_device != 0x0c35 ||
	    !original || original != adev->bios || adev->bios_size != 64512)
		return original;

	sha256(original, 64512, hash);
	if (memcmp(hash, vr_green_hash, sizeof(hash)))
		return original;

	/* Keep all offsets below 64 KiB. Append a private display table
	 * at 0xfc00 and update only DC's view of the size and pointer.
	 */
	copy = devm_kzalloc(adev->dev, 65024, GFP_KERNEL);
	if (!copy)
		return original;
	memcpy(copy, original, 64512);
	memcpy(copy + 64512, vr_paths, sizeof(vr_paths));
	copy[2] = 127;
	copy[0x8ede] = 0;
	copy[0x8edf] = 0xfc;
	dev_info(adev->dev, "VegaRevive: testing six green MI25 DisplayPort paths in DC\n");
	return copy;
}
