/* MIBFlow: host test of the AA tee keyframe telemetry (observation only).
 * cc -std=c99 -D_POSIX_C_SOURCE=200809L -pthread -Iaa_port/aa_hook -Iaa_port/common tests/aa_tee_stats_test.c */
#include <stdarg.h>
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
void aa_log(const char *fmt, ...);
#include "../aa_port/aa_hook/aa_tee.c"
void aa_log(const char *fmt, ...) { va_list ap; va_start(ap, fmt); vprintf(fmt, ap); va_end(ap); putchar('\n'); }

static int fails;
#define CHECK(c, m) do { if (!(c)) { printf("FAIL: %s\n", m); fails++; } } while (0)

static const unsigned char SPSPPS[] = { 0,0,0,1,0x67,1,2,3, 0,0,0,1,0x68,4,5 };
static unsigned char idr[64] = { 0,0,0,1,0x65 }, pfr[64] = { 0,0,0,1,0x41 };

int main(void)
{
    static unsigned char big[TEE_AU_MAX + 16];
    big[3] = 1; big[4] = 0x41;
    started = 1;
    aa_tee_codec(SPSPPS, sizeof(SPSPPS));
    aa_tee_frame(pfr, sizeof(pfr));                 /* before the first keyframe: first wait, not counted */
    CHECK(st_idr_waits == 0, "first wait of a stream is not counted");
    aa_tee_frame(idr, sizeof(idr));
    aa_tee_frame(pfr, sizeof(pfr));
    CHECK(st_aus == 2 && st_had_stream, "stream running");
    aa_tee_frame(big, sizeof(big));                 /* oversized AU: chain lost */
    CHECK(st_idr_waits == 1 && st_wait_since_ms != 0, "lost chain counted as waiting_for_idr");
    aa_tee_frame(pfr, sizeof(pfr));
    CHECK(st_aus == 2, "P frames dropped while waiting");
    aa_tee_frame(idr, sizeof(idr));
    CHECK(st_resumes == 1 && st_wait_since_ms == 0, "keyframe ends the wait (resume)");
    aa_tee_reset("test");
    aa_tee_codec(SPSPPS, sizeof(SPSPPS));
    aa_tee_frame(idr, sizeof(idr));
    CHECK(st_idr_waits == 1 && st_resumes == 1, "reset + new stream is not a lost keyframe");
    {   /* budget eviction of a keyframe */
        unsigned i;
        for (i = 0; i < TEE_CACHE_AUS + 5; ++i) aa_tee_frame(pfr, sizeof(pfr));
        CHECK(st_kf_evicted == 1, "keyframe evicted for the AU budget is counted");
    }
    {   uint64_t c = 5; unsigned char *b = NULL; size_t cap = 0;
        CHECK(next_au_locked(&c, &b, &cap) == 0 && st_client_skips == 1, "client behind the list counted as skip");
        free(b);
    }
    {   /* renderer (re)connects after the keyframe was evicted: it waits for the phone's next one */
        uint64_t c = 0; unsigned char *b = NULL; size_t cap = 0;
        CHECK(next_au_locked(&c, &b, &cap) == 0 && st_client_waits == 1 && st_client_wait_since_ms != 0,
              "new client without a cached keyframe counted as client_waits");
        CHECK(next_au_locked(&c, &b, &cap) == 0 && st_client_waits == 1, "one wait counted once");
        aa_tee_frame(idr, sizeof(idr));
        CHECK(next_au_locked(&c, &b, &cap) > 0 && st_client_wait_since_ms == 0, "next keyframe ends the client wait");
        free(b);
    }
    if (fails) return 1;
    printf("PASS aa_tee telemetry: waiting_for_idr, wait duration, keyframe_evicted, resumes, client skips, client waits\n");
    return 0;
}
