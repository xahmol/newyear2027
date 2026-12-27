#ifndef FRAMES
#define FRAMES 1600
#endif
// For the emulator, which has no turbo: the frames' work without Upic. Pictures,
// colours and the longest frames' cycles go to the REU from $A00000, 64 KB each.
__noinline static void store(unsigned from, unsigned long to, unsigned n)
{
    REU[2] = from; REU[3] = from >> 8;
    REU[4] = to; REU[5] = to >> 8; REU[6] = to >> 16;
    REU[7] = n; REU[8] = n >> 8; REU[10] = 0; REU[1] = 0x90;
}
static volatile unsigned long most, all;
static volatile unsigned over;
static volatile char mark[4];
static void test(void)
{
    char shot = 0;
    for (unsigned f = 1; f <= FRAMES; f++)
    {
        if (f == 300)
            second = 60;
        if (f == 600)
            second = 82;
        cia1.cra = 0; cia1.crb = 0;
        cia1.ta = 0xffff; cia1.tb = 0xffff;
        cia1.crb = 0x51; cia1.cra = 0x11;
        work();
        cia1.cra = 0;
        unsigned long c = ((unsigned long)(0xffff - cia1.tb) << 16) + (0xffff - cia1.ta);
        all += c;
        if (c > most)
            most = c;
        if (c > 150000UL)
            over++;
        if (f % 100 == 0)
        {
            unsigned long at = 0xa00000UL + ((unsigned long)shot << 16);
            for (char i = 0; i < 192; i++)
                store((unsigned)column[i], at + ((unsigned long)i << 8), 256);
            store((unsigned)pal, at + 0xc000, 48);
            store((unsigned)&most, at + 0xc030, 4);
            store((unsigned)&all, at + 0xc034, 4);
            store((unsigned)&over, at + 0xc038, 2);
            most = 0; all = 0; over = 0;
            shot++;
        }
    }
    mark[0] = 0x44; mark[1] = 0x4f; mark[2] = 0x4e; mark[3] = 0x45;
    store((unsigned)mark, 0xff0000UL, 4);
    *(volatile char *)0xd020 = 5;
    for (;;)
        ;
}
