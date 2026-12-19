/* SPDX-License-Identifier: MIT */
/* Fake registers only. Compile with gcc-13 -Wall -Wextra -Werror test64.c */
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include "vr155.h"
typedef unsigned char u8;
#define SHA256_DIGEST_SIZE 32
struct pci_dev {
	const char *slot;
	unsigned vendor, device, subsystem_vendor, subsystem_device, revision;
};
struct amdgpu_device {
	struct pci_dev *pdev;
	unsigned char *bios;
	unsigned bios_size;
	struct { struct { unsigned max_shader_engines, max_sh_per_se, max_cu_per_sh; } config; } gfx;
};
static bool vr64;
static const char *amdgpu_disable_cu;
static int fail, fail_restore, engine, writes;
static unsigned user[4], cc[4];
static const char *status;
#define pci_name(p) ((p)->slot)
#define hweight32(x) __builtin_popcount(x)
#define sha256(b,n,out) memcpy(out,b,32)
#define amdgpu_gfx_select_se_sh(a,i,j,k,l) (engine=(i))
#define mmCC_GC_SHADER_ARRAY_CONFIG 1
#define mmGC_USER_SHADER_ARRAY_CONFIG 2
#define RREG32_SOC15(g,z,r) ((r)==1 ? cc[engine] : user[engine])
#define dev_err(dev,fmt,msg) (status=(msg))
#define gfx_v9_0_get_cu_active_bitmap(a) (0xffffu ^ ((user[engine]|cc[engine])>>16))
#define WREG32_SOC15(g,z,r,v) do { assert((r)==2 && (v)==0); fake_write(0); } while (0)
#define gfx_v9_0_set_user_cu_inactive_bitmap(a,v) fake_write(v)
static void fake_write(unsigned mask)
{
	writes++;
	if ((mask==0 ? fail : fail_restore)!=engine)
		user[engine]=mask<<16;
}
#include "vr64.h"
static void reset(void)
{
	for (int i=0;i<4;i++) { user[i]=0xc0000000; cc[i]=1; }
	writes=0; fail=fail_restore=-1; status=NULL;
}
int main(void)
{
	u8 digest[32]={0xe2,0x74,0x42,0x47,0xc7,0x53,0x0c,0xcf,
		0x47,0x28,0x41,0xc5,0x4e,0xb3,0xae,0x94,
		0x33,0xfa,0x9f,0xaf,0x41,0xf5,0x32,0x16,
		0x26,0xa5,0x7e,0x3c,0x29,0x3c,0x75,0xe9};
	struct pci_dev p={"0000:03:00.0",0x1002,0x6860,0x1002,0x0c35,6};
	struct amdgpu_device a={&p,digest,47616,{{4,1,16}}};
	reset();
	assert(!vr64_trial(&a) && !writes);
	vr64=true;
	p.slot="0000:06:00.0"; assert(!vr64_trial(&a) && !writes);
	p.slot="0000:03:00.0";
	digest[1]^=1; assert(!vr64_trial(&a) && !writes); digest[1]^=1;
	amdgpu_disable_cu="0.0.1"; assert(!vr64_trial(&a) && !writes);
	amdgpu_disable_cu=NULL;
	for (int i=0;i<4;i++) {
		reset(); cc[i]|=1u<<16; assert(!vr64_trial(&a) && !writes);
		reset(); user[i]=0; assert(!vr64_trial(&a) && !writes);
		reset(); fail=i;
		assert(vr64_trial(&a)==-EIO && writes==8 && !strcmp(status,"verified"));
		for (int j=0;j<4;j++) assert(user[j]==0xc0000000);
		reset(); fail=i; fail_restore=(i+1)%4;
		assert(vr64_trial(&a)==-EIO && writes==8 && !strcmp(status,"unverified"));
	}
	reset(); assert(vr64_trial(&a)==1 && writes==4);
	for (int i=0;i<4;i++) assert(user[i]==0);
	assert(!vr64_trial(&a) && writes==4);
	puts("PASS: default off, selection, masks, four write failures, four rollback failures, repeat");
}
