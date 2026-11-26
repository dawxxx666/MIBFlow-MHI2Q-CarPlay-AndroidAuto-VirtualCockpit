/* MIBFlow 2.0.3 (2.1.0: shmem-safe writer): tiny status files for the VC image pipeline diagnostics.
 * Each producer rewrites ONE small /tmp file at most every 2 s (rename = atomic);
 * GEM "Diagnostyka obrazu VC" / mibflow_vc_status.sh turns them into one summary.
 * Header-only, no allocation, no locks taken by callers. */
#ifndef MIBFLOW_VC_STATUS_H
#define MIBFLOW_VC_STATUS_H
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <fcntl.h>

static inline uint64_t mf_vc_now_ms(void)
{
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0) return 0;
    return (uint64_t)ts.tv_sec * 1000u + (uint64_t)ts.tv_nsec / 1000000u;
}

/* write "<text>" to path.  2.1.0: /tmp on the MMI is /dev/shmem, where rename() is NOT
 * supported - in 2.0.3..2.0.9 no status file ever appeared on the car.  tmp + rename is
 * tried first (atomic where it works); on failure the file is written DIRECTLY with one
 * write() (a reader may briefly see a partial file - the summary tolerates it).
 * Failures are silent (diagnostics only). */
static inline void mf_vc_write_file(const char *path, const char *text)
{
    char tmp[96];
    int fd, n = (int)strlen(text);
    if ((int)strlen(path) + 5 >= (int)sizeof(tmp)) return;
    snprintf(tmp, sizeof(tmp), "%s.tmp", path);
    fd = open(tmp, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd >= 0) {
        int ok = write(fd, text, (size_t)n) == n;
        close(fd);
        if (ok && rename(tmp, path) == 0) return;
        unlink(tmp);
    }
    fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) return;
    if (write(fd, text, (size_t)n) != n) { /* partial: next write replaces it */ }
    close(fd);
}

/* rate limiter: 1 when at least period_ms passed since *last (also on first call) */
static inline int mf_vc_due(uint64_t *last, uint64_t now, uint64_t period_ms)
{
    if (*last && now >= *last && now - *last < period_ms) return 0;
    *last = now;
    return 1;
}
#endif
