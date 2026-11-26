/* MIBFlow layer for LuKa altscreen_hook.c (2.2.0 etap 5: moved out of LuKa's file to keep merges small).
 * Included at the place the code used to stand; it uses what altscreen_hook.c defined above. */
/* MIBFlow "cards without ETA" (GEM: ETA na mapie CarPlay WYL., the default). */
#define ALT_CLUSTER_URL_NOETA_LEFT     "maps:/car/instrumentcluster?showETA=no&maneuverLayout=leftAligned&showSpeedLimit=no"
#define ALT_CLUSTER_URL_NOETA_CENTER   "maps:/car/instrumentcluster?showETA=no&maneuverLayout=topAligned&showSpeedLimit=no"
#define ALT_CLUSTER_URL_NOETA_RIGHT    "maps:/car/instrumentcluster?showETA=no&maneuverLayout=rightAligned&showSpeedLimit=no"

/* MIBFlow 2.1.1: LuKa's CarPlay settings rule the cards (alt_url: Ukryte = map only while
 * our arrows are live, Widoczne = cards always; alt_layout = card position).  MIBFlow adds
 * only two words on top, both off unless chosen in GEM:
 *   surface file (one word): base -> cards without ETA, eta -> cards with ETA,
 *       absent -> LuKa (with ETA).  The 2.0.x/2.1.0 word "map" is migrated by the
 *       installer to alt_url=0 + base; read here as base.
 *   small-cards marker: present -> the small Sport/Classic views show the map only.
 *       OFF (default) is LuKa's own policy: the centred card in the small views, so the
 *       URL does not change on View with the centred layout (no Yanosik restart). */
#ifndef MIBFLOW_SURFACE_FILE      /* host test: tests/mibflow_cluster_url_test.c */
#define MIBFLOW_SURFACE_FILE     "/mnt/app/root/mibr-carplay111-nav.surface"
#define MIBFLOW_SMALL_CARDS_OFF  "/mnt/app/root/mibflow_small_cards.off"
#define MIBFLOW_MAP_ONLY_URL     "/mnt/app/root/mibflow_map_only_url"
#define MIBFLOW_VIEW_REFRESH_OFF "/mnt/app/root/mibflow_view_refresh.off"
#endif
/* 2.1.2: the map-only scene (cards Hidden while arrows show, or small views map-only).
 * LuKa's maneuverLayout=no left the car marker right of centre on the user's car
 * (Apple keeps room for a left card).  GEM word: top (default) / plain / luka. */
#define MIBFLOW_URL_MAP_TOP   "maps:/car/instrumentcluster/map?showETA=no&maneuverLayout=topAligned&showSpeedLimit=no"
#define MIBFLOW_URL_MAP_PLAIN "maps:/car/instrumentcluster/map"
#define MIBFLOW_REACQUIRE_FILE   "/tmp/mibr-alt111-gen2-reacquire"
enum { MF_SURFACE_NONE = -1, MF_SURFACE_MAP = 0, MF_SURFACE_BASE = 1, MF_SURFACE_ETA = 2 };

static int mibflow_surface_pref(void)
{
    char buf[16];
    ssize_t n;
    int fd = open(MIBFLOW_SURFACE_FILE, O_RDONLY);
    if (fd < 0) return MF_SURFACE_NONE;
    n = read(fd, buf, sizeof(buf) - 1);
    close(fd);
    if (n <= 0) return MF_SURFACE_NONE;
    buf[n] = 0;
    buf[strcspn(buf, "\r\n")] = 0;
    if (!strcmp(buf, "base")) return MF_SURFACE_BASE;
    if (!strcmp(buf, "eta")) return MF_SURFACE_ETA;
    if (!strcmp(buf, "map")) return MF_SURFACE_MAP;
    return MF_SURFACE_NONE;
}

static int mibflow_small_cards_hidden(void)
{
    return access(MIBFLOW_SMALL_CARDS_OFF, F_OK) == 0;
}

/* MIBFlow 1.0 beta3: card position in the SMALL views (Sport/Classic) when the small cards are
 * shown: file mibflow_small_pos = "left" | "right"; absent/other = centred (LuKa's policy).
 * Returns the maneuverLayout justification: 1 top/centre, 2 left, 3 right. */
#ifndef MIBFLOW_SMALL_POS_FILE
#define MIBFLOW_SMALL_POS_FILE     "/mnt/app/root/mibflow_small_pos"
#endif
static int mibflow_small_pos(void)
{
    char buf[16];
    ssize_t n;
    int fd = open(MIBFLOW_SMALL_POS_FILE, O_RDONLY);
    if (fd < 0) return 1;
    n = read(fd, buf, sizeof(buf) - 1);
    close(fd);
    if (n <= 0) return 1;
    buf[n] = 0;
    buf[strcspn(buf, "\r\n")] = 0;
    if (!strcmp(buf, "left")) return 2;
    if (!strcmp(buf, "right")) return 3;
    return 1;
}

/* 0 = top (default), 1 = plain, 2 = luka */
static int mibflow_map_only_variant(void)
{
    char buf[16];
    ssize_t n;
    int fd = open(MIBFLOW_MAP_ONLY_URL, O_RDONLY);
    if (fd < 0) return 0;
    n = read(fd, buf, sizeof(buf) - 1);
    close(fd);
    if (n <= 0) return 0;
    buf[n] = 0;
    buf[strcspn(buf, "\r\n")] = 0;
    if (!strcmp(buf, "plain")) return 1;
    if (!strcmp(buf, "luka")) return 2;
    return 0;
}

static const char *mibflow_map_only_url(void)
{
    switch (mibflow_map_only_variant()) {
    case 1: return MIBFLOW_URL_MAP_PLAIN;
    case 2: return ALT_CLUSTER_URL_RGI_ON;
    default: return MIBFLOW_URL_MAP_TOP;
    }
}

/* 2.1.2: Apple Maps re-centres the car marker into the new view area only when the scene is
 * shown again.  LuKa re-sends showUI after a View change only when the URL differs (never
 * with the centred card layout), so the Sport view showed a piece of map without the car.
 * Default ON; GEM can switch it off (marker) if a navigation app restarts on every View. */
static int mibflow_view_refresh(void)
{
    return access(MIBFLOW_VIEW_REFRESH_OFF, F_OK) != 0;
}

/* 2.2.2: the re-centre showUI above is shipped at the updateViewArea ack, i.e. while the phone
 * still animates the 250 ms view change.  In the car (2.2.1 logs 030) the fullscreen card then
 * came back RIGHT-aligned although the URL said topAligned (MMI/Quick Menu: centre).  Show the
 * scene once more after the animation, so Maps lays the card out in the final view area.
 * Only the newest request fires (a second View press cancels the first). */
/* 2.2.3: 2.2.2 did not help in the car - Maps ignores a showUI whose URL equals the one it
 * already shows, and after a view-area change it falls back to its own (right) justification.
 * A URL CHANGE re-applies the scene settings (seen: Quick Menu centre -> card centred at once).
 * So the late re-show sends an equivalent but different URL: the same one + "&showCompass=no"
 * (absent key = disabled, so nothing changes on screen).  The next View then sees a different
 * shown URL and LuKa's own "viewArea-ack" path sends the plain URL - also a change. */
static pthread_mutex_t g_mf_url_lock = PTHREAD_MUTEX_INITIALIZER;
static struct { const char *base; char *alt; } g_mf_url_alt[12];

static const char *mibflow_url_variant(const char *base)
{
    const char *res = base;
    int i;
    if (strstr(base, "showCompass=")) return base;    /* beta3: compass chosen in GEM -> no second key */
    pthread_mutex_lock(&g_mf_url_lock);
    for (i = 0; i < 12; i++) {
        if (g_mf_url_alt[i].base == base) { res = g_mf_url_alt[i].alt; break; }
        if (!g_mf_url_alt[i].base) {
            size_t n = strlen(base) + sizeof("&showCompass=no");
            char *a = malloc(n);
            if (a) {
                snprintf(a, n, "%s%s", base, strchr(base, '?') ? "&showCompass=no" : "?showCompass=no");
                g_mf_url_alt[i].base = base;
                g_mf_url_alt[i].alt = a;
                res = a;
            }
            break;
        }
    }
    pthread_mutex_unlock(&g_mf_url_lock);
    return res;
}

/* 2.2.4: the URL "flavour" is STICKY.  2.2.3 sent the plain URL again on the next rgi-edge /
 * suggestUI (every few seconds while driving), which was a real URL change -> Maps rebuilt the
 * scene and showed an EMPTY green card for a moment.  Now only the late re-show after View flips
 * the flavour; every other showUI keeps the flavour that is on screen, so its URL is identical
 * and nothing is rebuilt. */
static volatile int g_mf_url_flavour;     /* 0 = plain URL, 1 = + "&showCompass=no" */

/* 2.5.1: 2.2.3 (equivalent URL + "&showCompass=no") did NOT help in the car either: after
 * small view -> fullscreen the card stays where the small view had it although the URL says
 * centre.  The one thing SEEN to fix it is a real change of the card justification (Quick Menu
 * side -> centre: the card moves at once).  So the late re-show now does exactly that by
 * itself: first a URL with ANOTHER justification ("nudge"), then, a moment later, the user's. */
static const char *volatile g_mf_nudge_url;

static const char *mibflow_nudge_url(const char *want)
{
    int eta, centre;
    if (!want || strncmp(want, "maps:/car/instrumentcluster?", 28) != 0)
        return NULL;                             /* map-only: there is no card to move */
    eta = strstr(want, "showETA=yes") != NULL;
    centre = strstr(want, "maneuverLayout=topAligned") != NULL;
    if (centre) return eta ? ALT_CLUSTER_URL_RGI_OFF_LEFT : ALT_CLUSTER_URL_NOETA_LEFT;
    return eta ? ALT_CLUSTER_URL_RGI_OFF_CENTER : ALT_CLUSTER_URL_NOETA_CENTER;
}

static const char *mibflow_url_for_reason(const char *url, const char *reason)
{
    int f;
    if (reason && !strcmp(reason, "mibflow-view-nudge")) {
        const char *n = __atomic_load_n(&g_mf_nudge_url, __ATOMIC_ACQUIRE);
        return n ? n : url;
    }
    if (reason && !strcmp(reason, "mibflow-view-recenter-late"))
        f = __atomic_xor_fetch(&g_mf_url_flavour, 1, __ATOMIC_ACQ_REL);
    else
        f = __atomic_load_n(&g_mf_url_flavour, __ATOMIC_ACQUIRE);
    return f ? mibflow_url_variant(url) : url;
}

#define MIBFLOW_RECENTER_LATE_MS 500
#define MIBFLOW_NUDGE_MS 220
static volatile uint32_t g_mf_recenter_seq;
struct mf_recenter_arg { uint32_t gen; int mode; uint32_t seq; };

static void *mf_recenter_late_main(void *a)
{
    struct mf_recenter_arg r = *(struct mf_recenter_arg *)a;
    struct timespec ts = { MIBFLOW_RECENTER_LATE_MS / 1000, (MIBFLOW_RECENTER_LATE_MS % 1000) * 1000000L };
    free(a);
    nanosleep(&ts, NULL);
    if (__atomic_load_n(&g_mf_recenter_seq, __ATOMIC_ACQUIRE) != r.seq) return NULL;
    if (!alt_generation_is_current(r.gen) || alt_zone_mode_get() != r.mode) return NULL;
    if (__atomic_load_n(&g_alt_shown_ui_gen, __ATOMIC_ACQUIRE) != r.gen) return NULL;
    {
        const char *nudge = mibflow_nudge_url(alt_cluster_url_for_mode(r.mode));
        if (nudge) {
            struct timespec t2 = { 0, MIBFLOW_NUDGE_MS * 1000000L };
            __atomic_store_n(&g_mf_nudge_url, nudge, __ATOMIC_RELEASE);
            LOG_WARN(LOG_MODULE, "MIBFlow view: nudge the card justification mode=%d", r.mode);
            (void)alt_show_ui_for_mode(r.gen, r.mode, "mibflow-view-nudge");
            nanosleep(&t2, NULL);
            /* a newer View press owns the scene now; its own ack path sends the wanted URL
             * because the shown one (the nudge) differs */
            if (__atomic_load_n(&g_mf_recenter_seq, __ATOMIC_ACQUIRE) != r.seq) return NULL;
            if (!alt_generation_is_current(r.gen) || alt_zone_mode_get() != r.mode) return NULL;
        }
    }
    LOG_WARN(LOG_MODULE, "MIBFlow view: late re-show after the view animation mode=%d", r.mode);
    (void)alt_show_ui_for_mode(r.gen, r.mode, "mibflow-view-recenter-late");
    return NULL;
}

static void mibflow_view_recenter_late(uint32_t gen, int mode)
{
    pthread_t t;
    pthread_attr_t at;
    struct mf_recenter_arg *a = malloc(sizeof(*a));
    if (!a) return;
    if (mode != ALT_ZONE_FULLSCREEN) { free(a); return; }   /* 2.2.3: the right-aligned card is a fullscreen issue */
    a->gen = gen; a->mode = mode;
    a->seq = __atomic_add_fetch(&g_mf_recenter_seq, 1, __ATOMIC_ACQ_REL);
    pthread_attr_init(&at);
    pthread_attr_setdetachstate(&at, PTHREAD_CREATE_DETACHED);
    if (pthread_create(&t, &at, mf_recenter_late_main, a) != 0) free(a);
    pthread_attr_destroy(&at);
}
