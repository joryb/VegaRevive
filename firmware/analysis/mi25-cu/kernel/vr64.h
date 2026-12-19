/* SPDX-License-Identifier: MIT */
/* Called under grbm_idx_mutex. Caller restores broadcast selection. */
static int vr64_trial(struct amdgpu_device *adev)
{
	unsigned int i, stock[4], count = 0;
	const struct pci_dev *p = adev->pdev;
	u8 digest[SHA256_DIGEST_SIZE];
	bool restored = true;

	if (!vr64 || !p || strcmp(pci_name(p), "0000:03:00.0") ||
	    p->vendor != 0x1002 || p->device != 0x6860 || p->revision != 6 ||
	    !adev->bios || adev->bios_size != 47616 || amdgpu_disable_cu ||
	    adev->gfx.config.max_shader_engines != 4 ||
	    adev->gfx.config.max_sh_per_se != 1 ||
	    adev->gfx.config.max_cu_per_sh != 16)
		return 0;

	sha256(adev->bios, adev->bios_size, digest);
	for (i = 0; i < 4; i++) {
		amdgpu_gfx_select_se_sh(adev, i, 0, 0xffffffff, 0);
		if (RREG32_SOC15(GC, 0, mmCC_GC_SHADER_ARRAY_CONFIG) != 1 ||
		    RREG32_SOC15(GC, 0, mmGC_USER_SHADER_ARRAY_CONFIG) != 0xc0000000)
			return 0;
		stock[i] = gfx_v9_0_get_cu_active_bitmap(adev);
		count += hweight32(stock[i]);
	}
	if (!vr155_candidate(pci_name(p), p->vendor, p->device, p->subsystem_vendor,
			     p->subsystem_device, p->revision, digest, count, stock))
		return 0;

	for (i = 0; i < 4; i++) {
		amdgpu_gfx_select_se_sh(adev, i, 0, 0xffffffff, 0);
		/* Stock helper skips zero. Only clear the validated user mask. */
		WREG32_SOC15(GC, 0, mmGC_USER_SHADER_ARRAY_CONFIG, 0);
	}
	for (i = 0; i < 4; i++) {
		amdgpu_gfx_select_se_sh(adev, i, 0, 0xffffffff, 0);
		if (RREG32_SOC15(GC, 0, mmGC_USER_SHADER_ARRAY_CONFIG) != 0 ||
		    gfx_v9_0_get_cu_active_bitmap(adev) != 0xffff)
			goto rollback;
	}
	return 1;

rollback:
	for (i = 0; i < 4; i++) {
		amdgpu_gfx_select_se_sh(adev, i, 0, 0xffffffff, 0);
		gfx_v9_0_set_user_cu_inactive_bitmap(adev, 0xc000);
		if (RREG32_SOC15(GC, 0, mmGC_USER_SHADER_ARRAY_CONFIG) != 0xc0000000 ||
		    gfx_v9_0_get_cu_active_bitmap(adev) != 0x3fff)
			restored = false;
	}
	dev_err(adev->dev, "VegaRevive: mask readback failed, stock restore %s\n",
		restored ? "verified" : "unverified");
	return -EIO;
}
