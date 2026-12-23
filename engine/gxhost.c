/* gxhost: a minimal offline LV2 host for one mono plugin, with the features lv2file lacks (URID map and unmap, the worker run
   synchronously between blocks, options, bounded block length), so Guitarix's gx_amp and its convolvers run.
   Raw float32 mono in and out. Port indices come from the caller (guitar4.py reads them from the plugin's TTL).
   usage: gxhost <plugin.so> <uri> <in.f32> <out.f32> <audio_in> <audio_out> [a<idx> atom in] [n<idx> atom out] [d<idx> dummy out]
                 [<idx>=<value> control] ... ; preroll: 2 s of silence first (convolvers load), not written out
   build: gcc -O2 gxhost.c -o packs/tools/bin/gxhost -ldl */
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef void *LV2_Handle;
typedef struct { const char *URI; void *data; } LV2_Feature;
typedef struct LV2_Descriptor {
    const char *URI;
    LV2_Handle (*instantiate)(const struct LV2_Descriptor *, double, const char *, const LV2_Feature *const *);
    void (*connect_port)(LV2_Handle, uint32_t, void *);
    void (*activate)(LV2_Handle);
    void (*run)(LV2_Handle, uint32_t);
    void (*deactivate)(LV2_Handle);
    void (*cleanup)(LV2_Handle);
    const void *(*extension_data)(const char *);
} LV2_Descriptor;
typedef uint32_t LV2_URID;
typedef struct { void *handle; LV2_URID (*map)(void *, const char *); } LV2_URID_Map;
typedef struct { void *handle; const char *(*unmap)(void *, LV2_URID); } LV2_URID_Unmap;
typedef int LV2_Worker_Status;
typedef void *LV2_Worker_Respond_Handle;
typedef LV2_Worker_Status (*LV2_Worker_Respond_Function)(LV2_Worker_Respond_Handle, uint32_t, const void *);
typedef struct {
    LV2_Worker_Status (*work)(LV2_Handle, LV2_Worker_Respond_Function, LV2_Worker_Respond_Handle, uint32_t, const void *);
    LV2_Worker_Status (*work_response)(LV2_Handle, uint32_t, const void *);
    LV2_Worker_Status (*end_run)(LV2_Handle);
} LV2_Worker_Interface;
typedef struct { void *handle; LV2_Worker_Status (*schedule_work)(void *, uint32_t, const void *); } LV2_Worker_Schedule;
typedef struct { uint32_t context; uint32_t subject; LV2_URID key; uint32_t size; LV2_URID type; const void *value; } LV2_Options_Option;

static char *uris[1024]; static int nuris = 0;
static LV2_URID map(void *h, const char *u) {
    (void)h;
    for (int i = 0; i < nuris; i++) if (!strcmp(uris[i], u)) return i + 1;
    uris[nuris] = strdup(u); return ++nuris;
}
static const char *unmap(void *h, LV2_URID id) { (void)h; return (id >= 1 && (int)id <= nuris) ? uris[id - 1] : NULL; }

#define QMAX 64
typedef struct { uint32_t size; void *data; } Msg;
static Msg reqs[QMAX], resps[QMAX]; static int nreq = 0, nresp = 0;
static LV2_Worker_Status schedule(void *h, uint32_t size, const void *data) {
    (void)h; if (nreq >= QMAX) return 1;
    reqs[nreq].data = malloc(size); memcpy(reqs[nreq].data, data, size); reqs[nreq++].size = size; return 0;
}
static LV2_Worker_Status respond(LV2_Worker_Respond_Handle h, uint32_t size, const void *data) {
    (void)h; if (nresp >= QMAX) return 1;
    resps[nresp].data = malloc(size); memcpy(resps[nresp].data, data, size); resps[nresp++].size = size; return 0;
}

#define BLOCK 256
int main(int argc, char **argv) {
    if (argc < 7) { fprintf(stderr, "usage: see source\n"); return 2; }
    void *so = dlopen(argv[1], RTLD_NOW);
    if (!so) { fprintf(stderr, "dlopen: %s\n", dlerror()); return 1; }
    const LV2_Descriptor *(*ld)(uint32_t) = (const LV2_Descriptor *(*)(uint32_t))dlsym(so, "lv2_descriptor");
    const LV2_Descriptor *d = NULL;
    for (uint32_t i = 0; ld && (d = ld(i)); i++) if (!strcmp(d->URI, argv[2])) break;
    if (!d) { fprintf(stderr, "plugin %s not found\n", argv[2]); return 1; }

    LV2_URID_Map um = {NULL, map}; LV2_URID_Unmap uu = {NULL, unmap}; LV2_Worker_Schedule ws = {NULL, schedule};
    int32_t blk = BLOCK, minblk = 64, maxblk = 8192; float srate = 48000;
    LV2_URID tInt = map(NULL, "http://lv2plug.in/ns/ext/atom#Int"), tFloat = map(NULL, "http://lv2plug.in/ns/ext/atom#Float");
    LV2_Options_Option opts[] = {
        {0, 0, map(NULL, "http://lv2plug.in/ns/ext/buf-size#nominalBlockLength"), 4, tInt, &blk},
        {0, 0, map(NULL, "http://lv2plug.in/ns/ext/buf-size#minBlockLength"), 4, tInt, &minblk},
        {0, 0, map(NULL, "http://lv2plug.in/ns/ext/buf-size#maxBlockLength"), 4, tInt, &maxblk},
        {0, 0, map(NULL, "http://lv2plug.in/ns/ext/parameters#sampleRate"), 4, tFloat, &srate},
        {0, 0, 0, 0, 0, NULL}};
    LV2_Feature fm = {"http://lv2plug.in/ns/ext/urid#map", &um}, fu = {"http://lv2plug.in/ns/ext/urid#unmap", &uu},
                fw = {"http://lv2plug.in/ns/ext/worker#schedule", &ws}, fo = {"http://lv2plug.in/ns/ext/options#options", opts},
                fb = {"http://lv2plug.in/ns/ext/buf-size#boundedBlockLength", NULL}, fr = {"http://lv2plug.in/ns/lv2core#hardRTCapable", NULL};
    const LV2_Feature *feats[] = {&fm, &fu, &fw, &fo, &fb, &fr, NULL};
    char bundle[4096]; strncpy(bundle, argv[1], sizeof bundle - 2); char *sl = strrchr(bundle, '/'); if (sl) sl[1] = 0;
    LV2_Handle h = d->instantiate(d, 48000.0, bundle, feats);
    if (!h) { fprintf(stderr, "instantiate failed\n"); return 1; }
    const LV2_Worker_Interface *wi = d->extension_data ? (const LV2_Worker_Interface *)d->extension_data("http://lv2plug.in/ns/ext/worker#interface") : NULL;

    int ain = atoi(argv[5]), aout = atoi(argv[6]);
    static float inb[BLOCK], outb[BLOCK], ctl[256], dummy[256];
    LV2_URID tSeq = map(NULL, "http://lv2plug.in/ns/ext/atom#Sequence"), tChunk = map(NULL, "http://lv2plug.in/ns/ext/atom#Chunk");
    static uint32_t atomin[64][4], atomout[64][1024]; int nai = 0, nao = 0; int aiidx[64], aoidx[64];
    for (int i = 7; i < argc; i++) {
        char *a = argv[i];
        if (a[0] == 'a') { aiidx[nai] = atoi(a + 1); d->connect_port(h, aiidx[nai], atomin[nai]); nai++; }
        else if (a[0] == 'n') { aoidx[nao] = atoi(a + 1); d->connect_port(h, aoidx[nao], atomout[nao]); nao++; }
        else if (a[0] == 'd') { int k = atoi(a + 1); d->connect_port(h, k, &dummy[k]); }
        else { char *eq = strchr(a, '='); int k = atoi(a); ctl[k] = (float)atof(eq + 1); d->connect_port(h, k, &ctl[k]); }
    }
    d->connect_port(h, ain, inb); d->connect_port(h, aout, outb);
    FILE *fi = fopen(argv[3], "rb"), *fo2 = fopen(argv[4], "wb");
    if (!fi || !fo2) { fprintf(stderr, "files\n"); return 1; }
    if (d->activate) d->activate(h);
    long pre = 2 * 48000 / BLOCK; size_t n;
    for (long b = 0;; b++) {
        if (b < pre) { memset(inb, 0, sizeof inb); n = BLOCK; }
        else { n = fread(inb, sizeof(float), BLOCK, fi); if (n == 0) break; if (n < BLOCK) memset(inb + n, 0, (BLOCK - n) * sizeof(float)); }
        for (int k = 0; k < nai; k++) { atomin[k][0] = 8; atomin[k][1] = tSeq; atomin[k][2] = 0; atomin[k][3] = 0; }
        for (int k = 0; k < nao; k++) { atomout[k][0] = sizeof(atomout[k]) - 8; atomout[k][1] = tChunk; }
        d->run(h, BLOCK);
        if (wi) {
            for (int r = 0; r < nreq; r++) { wi->work(h, respond, NULL, reqs[r].size, reqs[r].data); free(reqs[r].data); }
            nreq = 0;
            for (int r = 0; r < nresp; r++) { wi->work_response(h, resps[r].size, resps[r].data); free(resps[r].data); }
            nresp = 0;
            if (wi->end_run) wi->end_run(h);
        }
        if (b >= pre) fwrite(outb, sizeof(float), n, fo2);
    }
    fclose(fi); fclose(fo2);
    if (d->deactivate) d->deactivate(h);
    d->cleanup(h); return 0;
}
