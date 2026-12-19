/* SPDX-License-Identifier: MIT */
/* Pure predicate shared by the kernel diagnostic and the offline test. */
static bool vr155_candidate(const char *bdf, unsigned int vendor,
			    unsigned int device, unsigned int sv,
			    unsigned int sd, unsigned int rev,
			    const unsigned char *digest, unsigned int count,
			    const unsigned int *masks)
{
	static const unsigned char expected[32] = {
		0xe2, 0x74, 0x42, 0x47, 0xc7, 0x53, 0x0c, 0xcf,
		0x47, 0x28, 0x41, 0xc5, 0x4e, 0xb3, 0xae, 0x94,
		0x33, 0xfa, 0x9f, 0xaf, 0x41, 0xf5, 0x32, 0x16,
		0x26, 0xa5, 0x7e, 0x3c, 0x29, 0x3c, 0x75, 0xe9
	};
	unsigned int i;

	if (strcmp(bdf, "0000:03:00.0") || vendor != 0x1002 ||
	    device != 0x6860 || sv != 0x1002 || sd != 0x0c35 ||
	    rev != 6 || count != 56 || memcmp(expected, digest, sizeof(expected)))
		return false;
	for (i = 0; i < 4; i++)
		if (masks[i] != 0x3fff)
			return false;
	return true;
}
