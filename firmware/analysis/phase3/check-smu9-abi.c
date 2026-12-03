/* Standalone ABI assertions against pinned upstream smu9_driver_if.h and smu9.h. */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include "smu9_driver_if.h"

#define CHECK_SIZE(type, length) _Static_assert(sizeof(type) == length, #type " size")
#define CHECK_OFFSET(type, field, pos) _Static_assert(offsetof(type, field) == pos, #field " offset")

CHECK_SIZE(PPTable_t, 800);
CHECK_SIZE(PllSetting_t, 12);
CHECK_SIZE(DisplayClockTable_t, 4);
CHECK_SIZE(QuadraticInt_t, 16);
CHECK_SIZE(GbVdroopTable_t, 16);
CHECK_OFFSET(PPTable_t, SocketPowerLimit, 0x000);
CHECK_OFFSET(PPTable_t, SocVid, 0x038);
CHECK_OFFSET(PPTable_t, MinVoltageVid, 0x040);
CHECK_OFFSET(PPTable_t, GfxclkLevel, 0x048);
CHECK_OFFSET(PPTable_t, SocclkDid, 0x0a8);
CHECK_OFFSET(PPTable_t, DisplayClockTable, 0x0f0);
CHECK_OFFSET(PPTable_t, DisplayClock2Gfxclk, 0x170);
CHECK_OFFSET(PPTable_t, GfxDpmVoltageMode, 0x1b0);
CHECK_OFFSET(PPTable_t, MemVid, 0x1c4);
CHECK_OFFSET(PPTable_t, UclkLevel, 0x1c8);
CHECK_OFFSET(PPTable_t, MemSocVoltageIndex, 0x1f8);
CHECK_OFFSET(PPTable_t, LowestUclkReservedForUlv, 0x1fc);
CHECK_OFFSET(PPTable_t, NumMemoryChannels, 0x200);
CHECK_OFFSET(PPTable_t, MemoryChannelWidth, 0x202);
CHECK_OFFSET(PPTable_t, CksEnable, 0x204);
CHECK_OFFSET(PPTable_t, PspLevelMap, 0x214);
CHECK_OFFSET(PPTable_t, PcieGenSpeed, 0x218);
CHECK_OFFSET(PPTable_t, FanStopTemp, 0x220);
CHECK_OFFSET(PPTable_t, FuzzyFan_ErrorSetDelta, 0x240);
CHECK_OFFSET(PPTable_t, BtcGbVdroopTableCksOn, 0x258);
CHECK_OFFSET(PPTable_t, StaticVoltageOffsetVid, 0x298);
CHECK_OFFSET(PPTable_t, AConstant, 0x2a0);
CHECK_OFFSET(PPTable_t, DC_tol_sigma, 0x2ac);
CHECK_OFFSET(PPTable_t, GfxBoostState, 0x2c0);
CHECK_OFFSET(PPTable_t, AcgEnable, 0x2cc);
CHECK_OFFSET(PPTable_t, AcgBtcGbVdroopTable, 0x2d4);
CHECK_OFFSET(PPTable_t, AcgAvfsGb, 0x2e4);
CHECK_OFFSET(PPTable_t, AcgFreqTable, 0x2f4);
CHECK_OFFSET(PPTable_t, MmHubPadding, 0x314);
CHECK_SIZE(Watermarks_t, 124);
CHECK_SIZE(WatermarkRowGeneric_t, 12);
CHECK_OFFSET(Watermarks_t, WatermarkRow[WM_DCEFCLK], 48);
CHECK_OFFSET(Watermarks_t, MmHubPadding, 96);

int main(void)
{
    puts("PASS: pinned SMU9 PowerPlay and Watermarks sizeof/offsetof assertions");
    return 0;
}
