// Happy new year 2027: a greeting card for the Ultimate 64.
// A city by night with the idi8b logo, 384 x 256 without colour cells (Upic, by
// Aleksi Eeben), fireworks that glow and fade by palette changes (firmware 3.15
// and later), a scroller, and "Auld Lang Syne" from the REU through Ultimate
// Audio. Written by Xander Mol with Claude, 2026.
//
// Every frame: Upic draws the picture with the CPU (256 lines), then about 55
// lines are left for the scroller, the sparks and the colours (work()).
// NTSC has 263 lines: there the card shows rows 36-255 of a picture of its own
// (tools/picture.py), and about 42 lines are left. The fireworks and the music's
// clock stand still in every sixth frame, so they go as fast as on PAL.
#pragma region(main, 0x0880, 0x2f00, , , {code, data, bss, heap, stack})
#pragma stacksize(256)
#pragma heapsize(0)
// bytes 0-30 of a picture line are at $E000-$FEFF, 31-191 at $2F00-$CFFF
#pragma section(low, 0)
#pragma section(codelow, 0)
#pragma section(datalow, 0)
#pragma region(low, 0x0200, 0x0800, , 1, {codelow, datalow, low})
#pragma overlay(ovl_low, 1)
// under the KERNAL, free above the picture's columns; main() clears it
#pragma section(high, 0, , , bss)
#pragma region(high, 0xff10, 0xfff8, , , {high})
// what only runs at the start: the picture comes over it
#pragma section(first, 0)
#pragma section(firstdata, 0)
#pragma section(firstbss, 0, , , bss)
#pragma region(first, 0x2f00, 0x6000, , , {first, firstdata, firstbss})
#include <string.h>
#include <c64/vic.h>
#include <c64/cia.h>
#include "ultimate_common_lib.h"
#include "ultimate_dos_lib.h"
#include "ultimate_audio_lib.h"
#include "ultimate_turbo_lib.h"
#include "ultimate_upic_lib.h"
#include "assets.h"

#define PCM_AT  0x010000UL
#define BURSTS  4
#define SPARKS  32
#define FIRE    11                  // colours 11-14: one for each burst
#define TAIL    6

#define HUES 8
static const char hue[HUES][3] = {{255, 180, 50}, {80, 255, 100}, {80, 160, 255}, {255, 70, 80},
                                  {225, 100, 255}, {255, 235, 190}, {50, 240, 230}, {255, 110, 20}};

enum { WAIT, RISE, SHINE, CLEAN };

typedef struct
{
    char state, t, hue, wait, r;    // r: how wide it opens
    char col, x0, x1, y0, y1;       // the byte columns and rows it touched
    int x, y, vy;                   // the rocket, in 1/64 pixels
    unsigned tx[TAIL];              // the rocket's tail
    char ty[TAIL], tc[TAIL];
} Burst;
#pragma bss(high)
static Burst burst[BURSTS];
#pragma bss(bss)

#pragma bss(low)
static char pal[48];
static int px[BURSTS][SPARKS], py[BURSTS][SPARKS], vx[BURSTS][SPARKS], vy[BURSTS][SPARKS];
static __striped char *column[192];
#pragma bss(bss)

static bool have_audio, slow;       // slow: 48 MHz, 3 of every 4 dots are shown
static bool ntsc, even;            // even: NTSC at 48 MHz, see show_frame()
static char first_row;              // the picture's first row that is shown
static char first_line;             // two raster lines before it
static unsigned last_line;          // the raster line after the picture
static char late_clean;             // after so many lines no burst is cleaned up
static unsigned long picture_at, strip_from;
static char flash;
static unsigned strip_at, strip_cols;
static volatile char below[256];    // the untouched picture's column, from the REU
static char shift[192 * 6 + 8];     // the scroller's code, made by scroller_make()
static const signed char wave[64] = {
    0, 6, 12, 19, 24, 30, 36, 41, 45, 49, 53, 56, 59, 61, 63, 64, 64, 64, 63, 61, 59, 56, 53, 49, 45, 41, 36, 30, 24, 19, 12, 6,
    0, -6, -12, -19, -24, -30, -36, -41, -45, -49, -53, -56, -59, -61, -63, -64, -64, -64, -63, -61, -59, -56, -53, -49, -45, -41, -36, -30, -24, -19, -12, -6};

static unsigned seed = 0x2027;
static char rnd(void)
{
    seed ^= seed << 7;
    seed ^= seed >> 9;
    seed ^= seed << 8;
    return seed;
}

// REU to memory. The banks are switched off under $E000: the program runs with
// the ROMs out all the time.
#define REU ((volatile char *)0xdf00)
__noinline static void fetch(unsigned to, unsigned long from, unsigned n)
{
    REU[2] = to;
    REU[3] = to >> 8;
    REU[4] = from;
    REU[5] = from >> 8;
    REU[6] = from >> 16;
    REU[7] = n;
    REU[8] = n >> 8;
    REU[10] = 0;
    REU[1] = 0x91;
}

// --- The scroller: one byte (two pixels) to the left in every frame ------------

static void scroller_make(void)
{
    char *p = shift;
    for (char c = 0; c < 191; c++)
    {
        unsigned a = (unsigned)column[c + 1], b = (unsigned)column[c];
        p[0] = 0xb9;                                // lda column + 1,y
        p[1] = a;
        p[2] = a >> 8;
        p[3] = 0x99;                                // sta column,y
        p[4] = b;
        p[5] = b >> 8;
        p += 6;
    }
    p[0] = 0xc8;                                    // iny
    p[1] = 0xf0;                                    // beq to the rts
    p[2] = 3;
    p[3] = 0x4c;                                    // jmp shift
    p[4] = (unsigned)shift;
    p[5] = (unsigned)shift >> 8;
    p[6] = 0x60;
}

static void scroller_step(void)
{
    // the rows go up to 255: Y becomes 0 after the last
    __asm
    {
        ldy #BAND
        jsr shift
    }
    fetch((unsigned)column[191] + BAND, strip_from + (unsigned long)strip_at * BAND_H, BAND_H);
    strip_at++;
    if (strip_at >= strip_cols)
        strip_at = 0;
}

// --- Dots, only on the sky ----------------------------------------------------------

static const bool free_for_sparks[16] = {true, true, false, false, false, false, false, false, false, false, false, true, true, true, true, false};

static void dot(unsigned x, char y, char c)
{
    if (x >= 384 || y >= 170)
        return;
    char *p = column[(char)(x >> 1)];
    char v = p[y];
    if (x & 1)
    {
        if (free_for_sparks[v >> 4])
            p[y] = (v & 0x0f) | (c << 4);
    }
    else if (free_for_sparks[v & 0x0f])
        p[y] = (v & 0xf0) | c;
}

static void spark(int x, int y, char c, bool big)
{
    if (x < 0 || y < 0)
        return;
    unsigned sx = (unsigned)x >> 6;
    unsigned sy = (unsigned)y >> 6;
    if (sy >= 170)
        return;
    if (slow)                                       // two dots wide: a single one may not show
    {
        sx &= 0xfffe;
        dot(sx, sy, c);
        dot(sx + 1, sy, c);
        if (big)
        {
            dot(sx, sy + 1, c);
            dot(sx + 1, sy + 1, c);
        }
        return;
    }
    dot(sx, sy, c);
    if (big)
    {
        dot(sx + 1, sy, c);
        dot(sx, sy + 1, c);
        dot(sx + 1, sy + 1, c);
    }
}

// One pixel back to what the picture had there
static void undot(unsigned x, char y, char c)
{
    if (x >= 384 || y >= 170)
        return;
    char n = x >> 1;
    char *p = column[n];
    char v = p[y];
    if (((x & 1) ? v >> 4 : v & 0x0f) != c)
        return;
    fetch((unsigned)below, picture_at + ((unsigned long)n << 8) + y, 1);
    char g = below[0];
    p[y] = (x & 1) ? (v & 0x0f) | (g & 0xf0) : (v & 0xf0) | (g & 0x0f);
}

// One byte column of a burst that has faded: its dots out of the picture
static void clean_column(char n, char y0, char y1, char c)
{
    fetch((unsigned)below + y0, picture_at + ((unsigned long)n << 8) + y0, y1 - y0 + 1);
    char *p = column[n];
    char h = c << 4;
    for (char y = y0; y <= y1; y++)
    {
        char v = p[y], g = below[y];
        if (v != g)
        {
            if ((v & 0x0f) == c)
                v = (v & 0xf0) | (g & 0x0f);
            if ((v & 0xf0) == h)
                v = (v & 0x0f) | (g & 0xf0);
            p[y] = v;
        }
    }
}

// --- Sound ----------------------------------------------------------------------

// b: the burst, for its place between left and right; two channels for the four
static void bang(char b, char volume)
{
    if (!have_audio)
        return;
    char n = rnd() % BANGS;
    uii_audio_channel_play(2 + (b & 1), PCM_AT + bang_at[n], bang_len[n], RATE + (rnd() & 63), volume,
                           (unsigned)burst[b].x / 96);
}

static void music_start(void)
{
    if (!have_audio)
        return;
    uii_audio_channel_play(0, PCM_AT, SIDE, RATE, 63, AUDIO_PAN_LEFT);
    uii_audio_channel_play(1, PCM_AT + SIDE, SIDE, RATE, 63, AUDIO_PAN_RIGHT);
}

#pragma code(first)
#pragma data(firstdata)

// --- The checks' screen: a line for each, and a bar while the file loads ---------
// In the style of UltimateDemo2026's hardware detection. The capitals and small
// letters of the ROM's second character set; the usual palette.
#define TEXT    ((char *)0x0400)
#define COLOURS ((char *)0xd800)
#define BAR_ROW 17
#define CHUNK   0x40000UL                           // loaded in one go
#define BAR     ((char)((PCM_SIZE + CHUNK - 1) / CHUNK))

#pragma bss(firstbss)
static char row;
static volatile char old[2], now[2];                // reu_16mb()
#pragma bss(bss)
__noinline static void put(char x, char colour, const char *s)
{
    unsigned at = row * 40 + x;
    for (char i = 0; s[i]; i++)
    {
        TEXT[at + i] = s[i];
        COLOURS[at + i] = colour;
    }
}
__noinline static void band(char r, char colour, char x, const char *s)
{
    // a line of the title: black letters on a colour
    for (char i = 0; i < 40; i++)
    {
        TEXT[r * 40 + i] = 0xa0;
        COLOURS[r * 40 + i] = colour;
    }
    for (char i = 0; s[i]; i++)
        TEXT[r * 40 + x + i] = s[i] | 0x80;
}
__noinline static void checking(const char *name)
{
    put(2, 1, name);
    put(13, 15, s":");
}
__noinline static void passed(const char *detail)
{
    put(15, 5, s"[ OK ]");
    put(23, 3, detail);
    row += 2;
}
__noinline static void failed(const char *detail, const char *hint)
{
    // the hint takes the free line below
    put(15, 10, s"[Fail]");
    put(23, 10, detail);
    row++;
    put(4, 7, hint);
    row++;
}
__noinline static void wait_frames(char n)
{
    while (n--)
    {
        while (vic.raster != 200)
            ;
        while (vic.raster == 200)
            ;
    }
}
// The bar: n of its BAR parts are done
__noinline static void bar(char n)
{
    for (char i = 0; i < BAR; i++)
    {
        TEXT[BAR_ROW * 40 + 1 + i] = 0xa0;
        COLOURS[BAR_ROW * 40 + 1 + i] = i < n ? 5 : 11;
    }
}
// PAL has raster lines up to 311, NTSC up to 262
__noinline static bool is_pal(void)
{
    // two whole frames, at any speed of the processor: the turbo may still be on
    char most = 0;
    for (char n = 0; n < 3; n++)                    // (the first may have begun)
    {
        while (!(vic.ctrl1 & 0x80))
            ;
        while (vic.ctrl1 & 0x80)
        {
            char y = vic.raster;
            if ((vic.ctrl1 & 0x80) && y > most)
                most = y;
        }
    }
    return most > 20;
}
// The REU's size: 16 MB has a byte of its own at 8 MB. Both bytes are put back.
__noinline static void stash(unsigned from, unsigned long to, unsigned n)
{
    REU[2] = from;
    REU[3] = from >> 8;
    REU[4] = to;
    REU[5] = to >> 8;
    REU[6] = to >> 16;
    REU[7] = n;
    REU[8] = n >> 8;
    REU[10] = 0;
    REU[1] = 0x90;
}
__noinline static bool reu_16mb(void)
{
    fetch((unsigned)old, 0, 1);
    fetch((unsigned)old + 1, 0x800000UL, 1);
    now[0] = 0x5a;
    stash((unsigned)now, 0, 1);
    now[0] = 0xa5;
    stash((unsigned)now, 0x800000UL, 1);
    now[0] = 0;
    fetch((unsigned)now, 0, 1);
    fetch((unsigned)now + 1, 0x800000UL, 1);
    stash((unsigned)old + 1, 0x800000UL, 1);
    stash((unsigned)old, 0, 1);
    return now[0] == 0x5a && now[1] == 0xa5;
}

// Output: LOADED, NO_FILE, or BAD_FILE: there is one, but it is short, of another
// version, or not readable
enum { LOADED, NO_FILE, BAD_FILE };
__noinline static char load(void)
{
    char result = NO_FILE;
    static const char *const places[4] = {0, "/SD/idi8b/newyear2027", "/USB0/idi8b/newyear2027", "/USB1/idi8b/newyear2027"};
    for (char i = 0; i < 4; i++)
    {
        if (places[i])
            uii_change_dir((char *)places[i]);
        for (char again = 0; again < 3; again++)
        {
            uii_open_file(0x01, (char *)"newyear.pcm");
            if (!UII_SUCCESS)
                break;
            result = BAD_FILE;
            // the mark at the end may be there from the last time
            for (char k = 0; k < 4; k++)
                below[k] = 0;
            stash((unsigned)below, PCM_AT + PCM_SIZE - 4, 4);
            unsigned long at = 0;
            char part = 0;
            bar(0);
            while (at < PCM_SIZE)
            {
                unsigned long n = PCM_SIZE - at;
                if (n > CHUNK)
                    n = CHUNK;
                uii_load_reu_at(PCM_AT + at, n);
                if (!UII_SUCCESS)
                    break;
                at += n;
                bar(++part);
            }
            uii_close_file();
            // an "OK" is not enough: seen on an Ultimate 64 (firmware 3.16)
            // with nothing loaded, at the first try after a restart
            fetch((unsigned)below, PCM_AT + PCM_SIZE - 4, 4);
            if (below[0] == 0x45 && below[1] == 0x4e && below[2] == 0x44 && below[3] == 0x21)
                return LOADED;
        }
    }
    return result;
}

#pragma code(code)
#pragma data(data)

// --- Fireworks --------------------------------------------------------------------

static void launch(char b)
{
    Burst *u = burst + b;
    u->state = RISE;
    u->t = 0;
    u->hue = rnd() & 7;
    u->r = 22 + (rnd() & 15);
    u->x = (24 + rnd() + (rnd() & 79)) * 64;
    u->y = 168 * 64;
    u->vy = -190 - (rnd() & 127);
    for (char i = 0; i < TAIL; i++)
        u->ty[i] = 255;
}

static void explode(char b)
{
    Burst *u = burst + b;
    u->state = SHINE;
    u->t = 0;
    char cx = u->x >> 7, cy = u->y >> 6;
    u->x0 = u->x1 = cx;
    u->y0 = u->y1 = cy;
    char form = rnd() & 3, turn = rnd(), wide = u->r;
    for (char i = 0; i < SPARKS; i++)
    {
        char a = (turn + i * 2 + (rnd() & 1)) & 63;
        char r = form == 0 ? wide : form == 1 ? ((i & 1) ? wide : wide - (wide >> 2)) : (wide >> 1) + (rnd() & 15);
        px[b][i] = u->x;
        py[b][i] = u->y;
        vx[b][i] = ((int)wave[a] * r) >> 3;
        vy[b][i] = (((int)wave[(a + 16) & 63] * r) >> 3) - 12;
    }
}

static void tail(Burst *u, char c)
{
    char i = u->t % TAIL;
    if (u->ty[i] != 255)
        undot(u->tx[i], u->ty[i], c);
    if (u->state == RISE)
    {
        u->tx[i] = ((unsigned)u->x >> 6) & (slow ? 0xfffe : 0xffff);
        u->ty[i] = (unsigned)u->y >> 6;
        dot(u->tx[i], u->ty[i], c);
    }
    else
        u->ty[i] = 255;
}

static void step(char b)
{
    Burst *u = burst + b;
    char c = FIRE + b;
    u->t++;
    if (u->state == RISE)
    {
        tail(u, c);
        u->y += u->vy;
        u->vy += 4;
        if (u->vy > -50 || u->y < (int)(first_row + 20) * 64)
        {
            explode(b);
            flash = 20;
            bang(b, 34);
            // now and then a second colour inside it
            char o = b ^ 1;
            if (burst[o].state == WAIT && (rnd() & 1))
            {
                burst[o].x = u->x;
                burst[o].y = u->y;
                burst[o].r = u->r >> 1;
                burst[o].hue = (u->hue + 1 + (rnd() & 3)) & 7;
                burst[o].t = 0;
                burst[o].state = SHINE;             // its sparks a frame later
                burst[o].col = 1;
            }
        }
    }
    else if (u->state == SHINE)
    {
        if (u->col)                                 // (the second colour)
        {
            u->col = 0;
            for (char i = 0; i < TAIL; i++)
                u->ty[i] = 255;
            explode(b);
            return;
        }
        if (u->t <= TAIL)
            tail(u, c);
        if (u->t < 58)
        {
            bool big = u->t < 22 || u->t >= 50;
            bool dots = u->t >= 22 && u->t < 36;    // the middle is thinner
            for (char i = (u->t & 1); i < SPARKS; i += 2)    // half of them a frame
            {
                int x = vx[b][i], y = vy[b][i];
                int nx = px[b][i] + x, ny = py[b][i] + y;
                px[b][i] = nx;
                py[b][i] = ny;
                vx[b][i] = x - (x >> 4);
                vy[b][i] = y - (y >> 4) + 3;
                if (dots && (u->t & 2))
                    continue;
                spark(nx, ny, c, big);
                if (nx >= 0 && nx < 384 * 64)
                {
                    char n = nx >> 7;
                    if (n < u->x0)
                        u->x0 = n;
                    if (n + 1 > u->x1)
                        u->x1 = n + 1;
                }
                if (ny < 0)
                    u->y0 = 0;
                else
                {
                    unsigned n = (unsigned)ny >> 6;
                    if (n > 168)
                        n = 168;
                    if ((char)n < u->y0)
                        u->y0 = n;
                    if ((char)n + 1 > u->y1)
                        u->y1 = n + 1;
                }
            }
        }
        else if (u->t > 104)
        {
            u->state = CLEAN;
            if (u->x1 > 191)
                u->x1 = 191;
        }
    }
}

// Three columns of one burst in a frame
static void clean(void)
{
    for (char b = 0; b < BURSTS; b++)
    {
        Burst *u = burst + b;
        if (u->state != CLEAN)
            continue;
        for (char i = 0; i < 3; i++)
        {
            clean_column(u->x0, u->y0, u->y1, FIRE + b);
            if (u->x0 >= u->x1)
            {
                u->state = WAIT;
                break;
            }
            u->x0++;
        }
        return;
    }
}

// --- Colours ------------------------------------------------------------------------

// level 0-64 between the sky and a colour, the white core on top
static void mix(char index, const char *rgb, char level, char white)
{
    char *p = pal + index * 3;
    for (char k = 0; k < 3; k++)
    {
        unsigned v = rgb[k];
        v += ((255 - v) * white) >> 6;
        p[k] = pal[k] + (char)((((int)v - pal[k]) * level) >> 6);
    }
}

static char fade(char t, char from, char to)
{
    if (t <= from)
        return 64;
    if (t >= to)
        return 0;
    return ((unsigned)(to - t) * 64) / (char)(to - from);
}

static void lighter(char index, char by)
{
    char *p = pal + index * 3;
    const char *q = base_pal + index * 3;
    for (char k = 0; k < 3; k++)
        p[k] = q[k] + by;
}

static void colours(char beat)
{
    if (flash)
        flash--;
    lighter(0, flash);
    lighter(1, flash);
    lighter(2, flash >> 2);
    lighter(3, flash);
    lighter(15, flash << 1);
    for (char b = 0; b < BURSTS; b++)
    {
        Burst *u = burst + b;
        const char *h = hue[u->hue];
        char t = u->t;
        if (u->state == RISE)
            mix(FIRE + b, hue[5], 34 + (rnd() & 15), 0);
        else if (u->state == SHINE)
        {
            char l = fade(t, 34, 100);
            if (t > 52 && (rnd() & 1))              // it glitters while it dies
                l -= l >> 2;
            mix(FIRE + b, h, l, t < 24 ? fade(t, 0, 24) : (t > 52 && !(rnd() & 7)) ? 40 : 0);
        }
        else
            mix(FIRE + b, h, 0, 0);
    }
    // the logo and the letters: a light that runs through their colours
    static const char letters[5] = {6, 7, 8, 9, 10};
    for (char i = 0; i < 5; i++)
    {
        char n = letters[i] * 3, w = (beat - i * 8) & 127;
        w = w < 32 ? wave[w] : 0;
        for (char k = 0; k < 3; k++)
        {
            unsigned v = base_pal[n + k];
            pal[n + k] = v + (((255 - v) * w) >> 7);
        }
    }
}

// The palette to the Ultimate without waiting for its answer: the answer to the
// last one is taken away first; while that is not there, this one is left out.
#define UCI ((volatile char *)0xdf1c)
static char stuck;
// Takes the last answer away. Output: true = the next command can be sent
static bool uci_ready(void)
{
    char s = UCI[0];
    if (s & 0x30)
    {
        if (!(s & 0x20))                            // still working on it
        {
            if (++stuck > 100)
            {
                UCI[0] = 0x04;                      // give it up
                stuck = 0;
            }
            return false;
        }
        for (char i = 0; i < 32 && (UCI[0] & 0x40); i++)
            s = UCI[3];
        UCI[0] = 0x02;
        for (char i = 0; i < 200 && (UCI[0] & 0x32); i++)
            ;
        s = UCI[0];
    }
    if (s & 0x35)
        return false;
    if (s & 0x08)
        UCI[0] = 0x08;
    stuck = 0;
    return true;
}
static void palette_send(void)
{
    if (!uci_ready())
        return;
    UCI[1] = 0x04;                                  // the control target
    UCI[1] = 0x52;                                  // set palette
    for (char i = 0; i < 48; i++)
        UCI[1] = pal[i];
    UCI[0] = 0x01;
}

// --- The picture ----------------------------------------------------------------------

// The start of the next raster line, caught by looking at the line's number, and
// CIA 1's timer A at that moment. The timer counts 63 cycles (NTSC: 65), a raster line, so it
// tells how late the line was caught: at 48 MHz the processor sees $D012 only every
// second cycle, and a cycle late moves the whole picture 8 dots.
static volatile char seen;
static char in_time;                // the timer when a line is caught in time
static char cycle;                  // turns of a loop that takes one cycle of 1 MHz
__asm next_line
{
        lda $d012
    lw:
        cmp $d012
        beq lw
        lda $dc04
        sta seen
        rts
}

// The timer in step with the screen (display off, interrupts off, turbo on)
static void in_step(void)
{
    char early, late;
    do
    {
        cia1.cra = 0;
        cia1.ta = ntsc ? 64 : 62;                   // a raster line's cycles, less one
        cia1.cra = 0x11;
        early = 0;
        late = 255;
        for (char i = 0; i < 200; i++)
        {
            for (volatile char d = rnd() & 31; d; d--)
                ;
            __asm { jsr next_line }
            if (seen > early)
                early = seen;
            if (seen < late)
                late = seen;
        }
    } while ((char)(early - late) > 4);             // (it went through 0: again)
    in_time = early;
}

// One frame. As the library's uii_upic_show_frame() (Aleksi Eeben's Upic), with two
// differences. That one waits for the bottom of the screen first: work that ends
// after raster line 311 would cost a frame, black; here the work may take 53 lines.
// And a start that was caught late is put right, with in_step()'s timer.
extern char uii_upic_code[];
__noinline static void show_frame(void)
{
    __asm
    {
        lda #$00
        sta $d011
    f1:
        lda $d011
        bmi f1
        lda $d012
        cmp first_line
        bne f1
        jsr next_line
        lda in_time
        sec
        sbc seen
        lsr
        bcc good
        ldx cycle                                   // the other of the two cycles
    d1:
        dex
        bne d1
    good:
        ldy first_row
        lda even                                    // (not in the PAL loop: no time)
        bne line2
    line:
        lda $d012
    lw:
        cmp $d012
        beq lw
        lda #$80
        ldx uii_upic_turbo
        sta $d031
        stx $d031
        jsr uii_upic_code
        iny
        bne line
        rts
        // NTSC at 48 MHz: the same, with a wait of one cycle after each line. The
        // processor sees $D012 every second cycle; without the wait it caught every
        // other line of 65 cycles one cycle late, 8 dots to the side.
    line2:
        ldx cycle
    d2:
        dex
        bne d2
        lda $d012
    lw2:
        cmp $d012
        beq lw2
        lda #$80
        ldx uii_upic_turbo
        sta $d031
        stx $d031
        jsr uii_upic_code
        iny
        bne line2
    }
}

// --- The frame's work ----------------------------------------------------------------

#ifndef START                           // (the measuring versions can begin later)
#define START 0
#endif
static unsigned second = START;
static char part, beat;

// lines since the picture's last one
static unsigned lines(void)
{
    unsigned y = vic.raster | ((vic.ctrl1 & 0x80) ? 256 : 0);
    return y >= last_line ? y - last_line : y + (ntsc ? 263 : 312) - last_line;
}
#ifndef TEST
#define LATE(n) (lines() > (n))
#else
#define LATE(n) false
#endif

#ifdef MEASURE                          // the latest line after each part, and frames over 52
static volatile char latest[6], over;
#define PART(n) { char q = lines(); if (q > latest[n]) latest[n] = q; if (n == 5 && q > (ntsc ? 39 : 52) && over < 255) over++; }
#else
#define PART(n)
#endif

static void work(void)
{
    PART(0)
    scroller_step();
    PART(1)
    static char sixth;
    if (ntsc && ++sixth == 6)
    {
        sixth = 0;
        palette_send();
        return;
    }
    beat++;
    if (++part >= 50)
    {
        part = 0;
        second++;
        if (second >= 134)                          // from the beginning
        {
            second = 0;
            music_start();
        }
    }
    // few at first and in the verse, more in the chorus, all with the pipes
    char busy = second < 12 ? 1 : second < 58 ? 2 : BURSTS;
    char pause = second < 12 ? 100 : second < 58 ? 60 : second < 81 ? 40 : second < 106 ? 8 : second < 118 ? 90 : 4;
    bool started = false;
    static char turn;
    if (even)                                       // too little time for four at once:
        turn++;                                     // the last ones wait a frame, in turn
    for (char k = 0; k < BURSTS; k++)
    {
        if (even && LATE(25))
            break;
        char b = (turn + k) & (BURSTS - 1);
        if (burst[b].state != WAIT)
            step(b);
        else if (burst[b].wait)
            burst[b].wait--;
        else if (b < busy && !started)
        {
            started = true;
            launch(b);
            burst[b].wait = pause + (rnd() & 31);
        }
    }
    PART(2)
    colours(beat);
    PART(3)
    palette_send();
    PART(4)
    if (!LATE(late_clean))
        clean();
    PART(5)
}

#pragma code(first)
#pragma data(firstdata)
// Everything that can go wrong, before the picture
__noinline static bool ready(void)
{
    vic.color_border = 0;
    vic.color_back = 0;
    vic.memptr = 0x17;                              // capitals and small letters
    memset(TEXT, 0x20, 1000);
    memset(COLOURS, 15, 1000);
    band(0, 5, 12, s"Happy New Year 2027");
    band(1, 13, 8, s"idreamtin8bits.com, 2026");
    row = 3;

    checking(s"Picture");
    ntsc = !is_pal();
    first_row = ntsc ? NTSC_TOP : 0;                // row 0 would be on line 25, or 5 on NTSC
    first_line = ntsc ? 39 : 23;
    last_line = ntsc ? 261 : 281;
    late_clean = ntsc ? 25 : 38;
    passed(ntsc ? s"NTSC" : s"PAL");

    checking(s"Ultimate");
    if (!uii_detect())
    {
        failed(s"not found", s"Switch the Command Interface on");
        return false;
    }
    passed(s"Command Interface");

    checking(s"Palette");
    uii_getpalette();
#ifndef TEST                                        // (the emulator has no palette command)
    if (!UII_SUCCESS)
    {
        failed(s"older firmware", s"This card needs firmware 3.15 or later");
        return false;
    }
#endif
    passed(s"can be changed");

    checking(s"Memory");
    if (!reu_16mb())
    {
        failed(s"no 16 MB REU", s"Switch the REU on, REU size 16 MB");
        return false;
    }
    passed(s"REU, 16 MB");

    checking(s"Sound");
    have_audio = uii_audio_detect();
    if (have_audio)
        passed(s"Ultimate Audio");
    else                                            // the card goes on, silent
        failed(s"none", s"Switch Map Ultimate Audio on");

    checking(s"Turbo");                             // looked at after the loading
    char turbo_row = row;
    row = BAR_ROW - 2;
    put(1, 15, s"Loading the music and the picture...");
    char loaded = load();
    if (loaded != LOADED)
    {
        row = BAR_ROW + 2;
        if (loaded == NO_FILE)
            put(1, 10, s"newyear.pcm is not found.");
        else
            put(1, 10, s"newyear.pcm: wrong version or damaged.");
        row++;
        put(1, 7, s"Put it beside the program, or in");
        row++;
        put(1, 7, s"/SD, /USB0 or /USB1 idi8b/newyear2027");
        return false;
    }
    row = turbo_row;
    uii_turbo_fast();
#ifndef TEST
#ifdef FORCE48                          // an Ultimate 64 Elite, tried on an Elite II
    uii_upic_init(UII_UPIC_48MHZ);
    slow = true;
    uii_upic_turbo = 0x8e;
    uii_turbo_set(0x8e);
    if (false)
#else
    char path = uii_upic_init(UII_UPIC_AUTO);
    slow = path == UII_UPIC_48MHZ;
    if (path == UII_UPIC_NONE)
#endif
    {
        failed(s"none", s"Switch the turbo registers on");
        return false;
    }
#endif
    passed(slow ? s"48 MHz" : s"64 MHz");
    row = BAR_ROW + 2;
    put(1, 1, s"Any key ends the card. Enjoy!");
    wait_frames(have_audio ? 75 : 200);             // time to read it
    return true;
}
#pragma code(code)
#pragma data(data)

#ifdef TEST
#include "test.h"
#endif

int main(void)
{
    if (!ready())
    {
        __asm                                       // BASIC goes on below the text
        {
            ldx #21
            ldy #0
            clc
            jsr $fff0
        }
        return 0;
    }
    __asm
    {
        sei
        lda #$35                                    // the ROMs out, I/O in
        sta $01
        lda #$40                                    // an RTI for the RESTORE key
        sta $ff00
        lda #$00
        sta $fffa
        sta $fffe
        lda #$ff
        sta $fffb
        sta $ffff
    }
    memset(burst, 0, sizeof(burst));
    picture_at = PCM_AT + (slow ? PICTURE48 : PICTURE);
    if (ntsc)
        picture_at = PCM_AT + (slow ? PICTURE48_NTSC : PICTURE_NTSC);
    strip_from = PCM_AT + (slow ? STRIP48 : STRIP);
    strip_cols = slow ? STRIP48_COLS : STRIP_COLS;
    even = ntsc && slow;
    cycle = slow ? 9 : 12;                          // 5 cycles each: 47 or 63 with the ldx
    vic.ctrl1 = 0;
    for (char c = 0; c < 192; c++)
    {
        column[c] = (char *)((c < UII_UPIC_RELOC_COLS ? UII_UPIC_RELOC_BASE : UII_UPIC_BITMAP) + (unsigned)c * 256);
        fetch((unsigned)column[c], picture_at + ((unsigned long)c << 8), 256);
    }
    strip_at = 192;
    scroller_make();
    memcpy(pal, base_pal, 48);
#ifdef TEST
    test();
#endif
    while (vic.ctrl1 & 0x80)
        ;
    while (!(vic.ctrl1 & 0x80))                     // the display is off from here
        ;
    in_step();
    palette_send();
    music_start();
    bool keys = false;                              // not in the first two seconds
    do
    {
        show_frame();
        work();
        if (second >= 2)
            keys = true;
        cia1.pra = 0;                               // any key ends it
    } while (cia1.prb == 0xff || !keys);
    for (char i = 0; i < 5; i++)
        uii_audio_channel_stop(i);
    // The usual palette again. The last one may still be on its way: a try in
    // every frame, for two seconds or a little more (uci_ready() gives up a
    // command that hangs after 100 of them)
    for (char i = 0; i < 120; i++)
    {
        if (uci_ready())
        {
            UCI[1] = 0x04;
            UCI[1] = 0x54;
            UCI[0] = 0x01;
            break;
        }
        while (vic.raster != 200)
            ;
        while (vic.raster == 200)
            ;
    }
    __asm
    {
        lda #$00                                    // the turbo off
        sta $d031
        sta $d030
        lda #$37
        sta $01
        jmp $fce2
    }
    return 0;
}
