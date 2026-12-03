"""Selected packed layouts from the Linux v6.12 AMDGPU headers."""

LINUX = "https://github.com/torvalds/linux/blob/adc218676eef25575469234709c2d87185ca223a/drivers/gpu/drm/amd/"
SOURCES = {
    "pci": "https://uefi.org/specs/UEFI/2.11/14_Protocols_PCI_Bus_Support.html#pci-option-roms",
    "pe": "https://learn.microsoft.com/en-us/windows/win32/debug/pe-format",
    "atom": LINUX + "include/atomfirmware.h",
    "atom_legacy": LINUX + "include/atombios.h",
    "interpreter": LINUX + "amdgpu/atom.c",
    "ppt": LINUX + "pm/powerplay/hwmgr/vega10_pptable.h",
    "ppt_driver": LINUX + "pm/powerplay/hwmgr/vega10_processpptables.c",
    "psp": "https://doc.coreboot.org/soc/amd/psp_integration.html",
    "psp_checksum": "https://github.com/coreboot/coreboot/blob/e41a92dc2989fac65086c56f7fc6f2515af0d7e1/util/amdfwtool/amdfwtool.c",
    "ps1": "https://github.com/dayzerosec/AMD-SP-Loader/blob/main/psp_file.py",
    "bytes": "input ROM bytes",
}

# A token is name:type[:unit]. Offsets follow from declared packed widths.
FIXED = {
    (4, 3, 1): ("atom_firmware_info_v3_1",
        "firmware_revision:u32 boot_sclk:u32:10kHz boot_mclk:u32:10kHz firmware_capability:u32 "
        "main_call_parser_entry:u32 bios_scratch_reg_startaddr:u32 boot_vddc:u16:mV boot_vddci:u16:mV "
        "boot_mvddc:u16:mV boot_vddgfx:u16:mV memory_module_id:u8 cooling_solution_id:u8 _:hex2 "
        "mc_baseaddr_high:u32 mc_baseaddr_low:u32"),
    (8, 3, 1): ("atom_smu_info_v3_1",
        "smuip_min_ver:u8 smuip_max_ver:u8 _:u8 gpuclk_ss_mode:u8 sclk_ss_percentage:u16 "
        "sclk_ss_rate:u16:10Hz gpuclk_ss_percentage:u16 gpuclk_ss_rate:u16:10Hz core_refclk:u32:10kHz "
        "ac_dc_gpio_bit:u8 ac_dc_polarity:u8 vr0hot_gpio_bit:u8 vr0hot_polarity:u8 "
        "vr1hot_gpio_bit:u8 vr1hot_polarity:u8 fw_ctf_gpio_bit:u8 fw_ctf_polarity:u8"),
    (11, 2, 1): ("vram_usagebyfirmware_v2_1",
        "start_address:u32:kB used_by_firmware:u16:kB used_by_driver:u16:kB"),
    (14, 2, 2): ("atom_gfx_info_v2_2",
        "gfxip_min_ver:u8 gfxip_max_ver:u8 max_shader_engines:u8 max_tile_pipes:u8 max_cu_per_sh:u8 "
        "max_sh_per_se:u8 max_backends_per_se:u8 max_texture_channel_caches:u8 regaddr_cp_dma_src_addr:u32 "
        "regaddr_cp_dma_src_addr_hi:u32 regaddr_cp_dma_dst_addr:u32 regaddr_cp_dma_dst_addr_hi:u32 "
        "regaddr_cp_dma_command:u32 regaddr_cp_status:u32 regaddr_rlc_gpu_clock_32:u32 rlc_gpu_timer_refclk:u32"),
    (24, 3, 1): ("atom_umc_info_v3_1",
        "ucode_version:u32 ucode_rom_startaddr:u32 ucode_length:u32 umc_reg_init_offset:u16 "
        "customer_ucode_name_offset:u16 mclk_ss_percentage:u16 mclk_ss_rate:u16:10Hz "
        "umcip_min_ver:u8 umcip_max_ver:u8 vram_type:u8 umc_config:u8 mem_refclk:u32:10kHz"),
    (27, 4, 1): ("atom_display_controller_info_v4_1",
        "display_caps:u32 boot_dispclk:u32:10kHz dce_refclk:u16:10kHz i2c_engine_refclk:u16:10kHz "
        "dvi_ss_percentage:u16 dvi_ss_rate:u16:10Hz hdmi_ss_percentage:u16 hdmi_ss_rate:u16:10Hz "
        "dp_ss_percentage:u16 dp_ss_rate:u16:10Hz dvi_ss_mode:u8 hdmi_ss_mode:u8 dp_ss_mode:u8 _:u8 "
        "hardcode_mode_num:u8 _:hex3 dpphy_refclk:u16:10kHz _:u16 dceip_min_ver:u8 dceip_max_ver:u8 "
        "max_disp_pipe_num:u8 max_vbios_active_disp_pipe_num:u8 max_ppll_num:u8 max_disp_phy_num:u8 "
        "max_aux_pairs:u8 remotedisplayconfig:u8"),
    (31, 4, 1): ("atom_asic_profiling_info_v4_1",
        "maxvddc:u32 minvddc:u32 avfs_meannsigma_acontant0:u32 avfs_meannsigma_acontant1:u32 "
        "avfs_meannsigma_acontant2:u32 avfs_meannsigma_dc_tol_sigma:u16 avfs_meannsigma_platform_mean:u16 "
        "avfs_meannsigma_platform_sigma:u16 gb_vdroop_table_cksoff_a0:u32 gb_vdroop_table_cksoff_a1:u32 "
        "gb_vdroop_table_cksoff_a2:u32 gb_vdroop_table_ckson_a0:u32 gb_vdroop_table_ckson_a1:u32 "
        "gb_vdroop_table_ckson_a2:u32 avfsgb_fuse_table_cksoff_m1:u32 avfsgb_fuse_table_cksoff_m2:u32 "
        "avfsgb_fuse_table_cksoff_b:u32 avfsgb_fuse_table_ckson_m1:u32 avfsgb_fuse_table_ckson_m2:u32 "
        "avfsgb_fuse_table_ckson_b:u32 max_voltage:u16:0.25mV enable_gb_vdroop_table_cksoff:u8 "
        "enable_gb_vdroop_table_ckson:u8 enable_gb_fuse_table_cksoff:u8 enable_gb_fuse_table_ckson:u8 "
        "psm_age_comfactor:u16 enable_apply_avfs_cksoff_voltage:u8 _:u8 "
        + " ".join(f"{clock}clk2gfxclk_{term}:u32" for clock in ("disp", "pix", "dcef", "phy")
                   for term in "abc")),
}
DATA_NAMES = {
    0:"utilitypipeline", 1:"multimedia_info", 2:"smc_dpm_info", 4:"firmwareinfo",
    6:"lcd_info", 8:"smu_info", 11:"vram_usagebyfirmware", 12:"gpio_pin_lut", 14:"gfx_info",
    15:"powerplayinfo", 22:"displayobjectinfo", 23:"indirectioaccess", 24:"umc_info", 27:"dce_info",
    28:"vram_info", 30:"integratedsysteminfo", 31:"asic_profiling_info", 32:"voltageobject_info",
}
COMMAND_NAMES = {
    0:"asic_init", 4:"digxencodercontrol", 10:"setengineclock", 11:"setmemoryclock",
    12:"setpixelclock", 13:"enabledisppowergating", 34:"blankcrtc", 35:"enablecrtc",
}
PP_NAMES = ("states fan thermal_controller socclk mclk gfxclk dcefclk vddc vddmem multimedia "
            "vce_states reserved power_tune hard_limit vddci pcie pixclk dispclk phyclk").split()
PP_RECORDS = {
    "states": "soc_high:u8 soc_low:u8 gfx_high:u8 gfx_low:u8 mem_high:u8 mem_low:u8 "
              "classification:u16 caps_and_settings:u32 classification2:u16",
    "mclk": "clock:u32:10kHz soc_voltage_index:u8 mem_voltage_index:u8 vddci_index:u8",
    "multimedia": "vddc_index:u8 dclk:u32:10kHz vclk:u32:10kHz eclk:u32:10kHz pspclk:u32:10kHz",
    "vce_states": "vce_clock_index:u8 flag:u8 sclk_index:u8 mclk_index:u8",
    "hard_limit": "socclk:u32:10kHz gfxclk:u32:10kHz mclk:u32:10kHz vddc:u16 vddci:u16 vddmem:u16",
    "pcie": "lclk:u32:10kHz generation_raw:u8 lane_width_raw:u8",
}
for domain in ("socclk", "dcefclk", "pixclk", "dispclk", "phyclk"):
    PP_RECORDS[domain] = "clock:u32:10kHz voltage_index:u8"
for rail in ("vddc", "vddmem", "vddci"):
    PP_RECORDS[rail] = "voltage_raw:u16"

PP_TUNE_COMMON = (
    "socket_power_limit:u16:W battery_power_limit:u16:W small_power_limit:u16:W tdc_limit:u16 "
    "edc_limit:u16 software_shutdown_temp:u16:C hotspot_limit:u16:C liquid1_limit:u16:C "
    "liquid2_limit:u16:C hbm_limit:u16:C vr_soc_limit:u16:C vr_mem_limit:u16:C plx_limit:u16:C "
    "load_line_resistance:u16"
)
PP_FAN_GAINS = (
    "target_temperature:u16:C minimum_pwm_limit:u16 target_gfxclk:u16 "
    "gain_edge:u16 gain_hotspot:u16 gain_liquid:u16 gain_vr_vddc:u16 gain_vr_mvdd:u16 gain_plx:u16 "
    "gain_hbm:u16 enable_zero_rpm:u8 stop_temperature:u16:C start_temperature:u16:C"
)

# Known wire layouts from vega10_pptable.h, its pinned consumers and UPP.
# An unfamiliar revision remains bounded but opaque.
PP_RECORD_REVISIONS = {
    "states": {2}, "mclk": {1}, "multimedia": {1}, "vce_states": {0, 1},
    "hard_limit": {0, 1}, "pcie": {2},
    **{name: {0} for name in ("socclk", "dcefclk", "pixclk", "dispclk", "phyclk")},
    **{name: {1} for name in ("vddc", "vddmem", "vddci")},
}
