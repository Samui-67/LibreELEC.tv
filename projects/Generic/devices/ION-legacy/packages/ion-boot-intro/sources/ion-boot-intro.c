// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * Animated boot splash.
 *
 *   ion-boot-intro --start      initramfs: draw the first picture, carry on in the background
 *   ion-boot-intro --continue   systemd: take over from the initramfs instance
 *   ion-boot-intro --finish     draw the last picture, remember the boot time, end
 *   ion-boot-intro --stop       end at once, something else needs the screen
 *
 * The screen is written with pwrite(), not mmap(): once a graphics driver has
 * replaced the firmware framebuffer, the kernel refuses the write. A mapping
 * would still reach video memory that belongs to the new driver.
 */
#include <emmintrin.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/fb.h>
#include <linux/kd.h>
#include <limits.h>
#include <pthread.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

#include "libavcodec/avcodec.h"

#define FPS 30.0
#define RUN_LIMIT 90.0		/* never draw for longer than this */
#define RUN_OUT 0.6		/* show what is left in this time at the end */
#define WAIT_DRIVER 5.0		/* begin after the graphics driver if it comes this early */
#define WAIT_DARK 15.0		/* the same if the screen goes dark then */
#define SETTLE 1.7		/* a TV needs this long to show the new mode */
#define SHOW (862 / FPS)		/* all of it at its own speed, Kodi waits for that */
#define HOLD 0.6		/* show the last picture this long before Kodi */

static const char *run_dir = "/run/ion-boot-intro";
static const char *store_dir = "/storage/.cache/ion-boot-intro";
static const char *data_dir = "/splash";
static const char *fb_path = "/dev/fb0";
static const char *fb_link = "/sys/class/graphics/fb0";

struct state {
	volatile int32_t pid;
	volatile int32_t ended;
	volatile double start;	/* CLOCK_BOOTTIME of the first picture */
	volatile double pos;	/* position in the animation, in pictures */
	volatile int32_t rotate;
	volatile int32_t small;	/* which of the two sizes is played */
	volatile int32_t slow;	/* this PC cannot keep up with the large one */
	/* What was on the screen when, to find out why a PC does not play smoothly. */
	volatile int32_t shown;
	struct {
		float at, work;
		int32_t picture;
	} log[3000];
	/*
	 * A TV goes dark for a moment when the graphics driver sets its mode. The
	 * animation begins after that, or pauses if the driver comes late.
	 */
	volatile int32_t hold;		/* 1 waiting for the driver, 2 no more */
	volatile double changed;	/* when the driver came */
	volatile double settle;		/* how long the screen was dark then */
	volatile double begin, until;	/* the animation runs from here to there */
};

static struct state *st;
static volatile sig_atomic_t want_finish, want_stop;
static volatile double finish_at;

static double now(void);

static void on_signal(int sig)
{
	if (sig == SIGUSR1) {
		if (!want_finish)
			finish_at = now();
		want_finish = 1;
	} else
		want_stop = 1;
}

static double now(void)
{
	struct timespec t;

	clock_gettime(CLOCK_BOOTTIME, &t);
	return t.tv_sec + t.tv_nsec / 1e9;
}

static void nap(double s)
{
	struct timespec t;

	if (s <= 0)
		return;
	t.tv_sec = s;
	t.tv_nsec = (s - t.tv_sec) * 1e9;
	nanosleep(&t, NULL);
}

static const char *in_dir(const char *dir, const char *name)
{
	static char buf[4][512];
	static int n;

	n = (n + 1) % 4;
	snprintf(buf[n], sizeof(buf[n]), "%s/%s", dir, name);
	return buf[n];
}

static uint8_t *load(const char *path, size_t *len)
{
	uint8_t *p = NULL;
	struct stat s;
	FILE *f = fopen(path, "rb");

	if (!f)
		return NULL;
	if (!fstat(fileno(f), &s) && s.st_size > 0 &&
	    (p = calloc(1, s.st_size + AV_INPUT_BUFFER_PADDING_SIZE)) &&
	    fread(p, 1, s.st_size, f) != (size_t)s.st_size) {
		free(p);
		p = NULL;
	}
	*len = s.st_size;
	fclose(f);
	return p;
}

static int map_state(int create)
{
	int fd;

	if (create)
		mkdir(run_dir, 0755);
	fd = open(in_dir(run_dir, "state"), O_RDWR | O_CLOEXEC | (create ? O_CREAT : 0), 0644);
	if (fd < 0)
		return -1;
	if (create && ftruncate(fd, sizeof(*st))) {
		close(fd);
		return -1;
	}
	st = mmap(NULL, sizeof(*st), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
	close(fd);
	return st == MAP_FAILED ? -1 : 0;
}

/* One stick runs in many PCs, so every PC gets its own entry. */
static const char *store_file(void)
{
	static const char *src[] = {
		"/sys/class/dmi/id/board_vendor", "/sys/class/dmi/id/board_name",
		"/sys/class/dmi/id/product_name", "/sys/class/dmi/id/bios_version",
	};
	static char path[600];
	uint64_t h = 1469598103934665603ULL;
	char line[256];
	unsigned i;
	FILE *f;

	if (path[0])
		return path;
	for (i = 0; i < 5; i++) {
		f = fopen(i < 4 ? src[i] : "/proc/cpuinfo", "r");
		if (!f)
			continue;
		while (fgets(line, sizeof(line), f)) {
			if (i == 4 && strncmp(line, "model name", 10))
				continue;
			for (char *c = line; *c; c++)
				h = (h ^ (uint8_t)*c) * 1099511628211ULL;
			break;
		}
		fclose(f);
	}
	snprintf(path, sizeof(path), "%s/%016llx", store_dir, (unsigned long long)h);
	return path;
}

static const char *movie(void)
{
	return st->small ? "intro-small.h264" : "intro.h264";
}

/*
 * Boot time, when the graphics driver came (0: it did not or is not known) and
 * how long the screen was dark then.
 */
static double read_time(double *changed, double *settle)
{
	double t = 0;
	char path[640];
	FILE *f = fopen(store_file(), "r");

	*changed = *settle = 0;
	if (!f) {
		/* Still in the initramfs. */
		snprintf(path, sizeof(path), "/sysroot%s", store_file());
		f = fopen(path, "r");
	}
	if (!f)
		return 0;
	if (fscanf(f, "%lf %lf %lf", &t, changed, settle) < 1 || t < 1 || t > RUN_LIMIT)
		t = 0;
	if (!(*changed > 0 && *changed < t))
		*changed = 0;
	fclose(f);
	return t;
}

static int same(double a, double b)
{
	return a > b - 0.3 && a < b + 0.3;
}

static void write_time(double t, double changed, double settle)
{
	char tmp[640];
	double old_changed, old_settle, old = read_time(&old_changed, &old_settle);
	FILE *f;

	/* A disk check or an update says nothing about the next boot. */
	if (t < 1 || t > RUN_LIMIT || (same(old, t) && same(old_changed, changed) && same(old_settle, settle)))
		return;
	mkdir("/storage/.cache", 0755);
	mkdir(store_dir, 0755);
	/* Never leave an empty file behind when the power is cut. */
	snprintf(tmp, sizeof(tmp), "%s.new", store_file());
	f = fopen(tmp, "w");
	if (!f)
		return;
	fprintf(f, "%.1f %.1f %.1f\n", t, changed, settle);
	if (fclose(f) || rename(tmp, store_file()))
		unlink(tmp);
}

/* ---- H.264 elementary stream: one access unit starts at each delimiter ---- */

struct stream {
	uint8_t *data;
	size_t *off;
	uint8_t *key;
	int count, next;
	AVCodecContext *ctx;
	AVPacket *pkt;
	AVFrame *frame;
};

static int stream_open(struct stream *s, const char *path)
{
	const AVCodec *codec = avcodec_find_decoder(AV_CODEC_ID_H264);
	size_t len, i;
	int cap = 0;

	memset(s, 0, sizeof(*s));
	s->data = load(path, &len);
	if (!s->data || !codec)
		return -1;
	for (i = 0; i + 4 < len; i++) {
		if (s->data[i] || s->data[i + 1] || s->data[i + 2] != 1)
			continue;
		int type = s->data[i + 3] & 31;
		if (type == 9) {
			if (s->count + 2 > cap) {
				cap = cap ? cap * 2 : 1024;
				s->off = realloc(s->off, cap * sizeof(*s->off));
				s->key = realloc(s->key, cap);
				if (!s->off || !s->key)
					return -1;
			}
			s->key[s->count] = 0;
			s->off[s->count++] = i;
		} else if (type == 5 && s->count) {
			s->key[s->count - 1] = 1;
		}
		i += 3;
	}
	if (!s->count || !s->key[0])
		return -1;
	s->off[s->count] = len;
	s->ctx = avcodec_alloc_context3(codec);
	s->pkt = av_packet_alloc();
	s->frame = av_frame_alloc();
	if (!s->ctx || !s->pkt || !s->frame)
		return -1;
	s->ctx->thread_count = 1;
	/* No B pictures in the stream: every packet gives its picture at once. */
	s->ctx->flags |= AV_CODEC_FLAG_LOW_DELAY;
	return avcodec_open2(s->ctx, codec, NULL);
}

static void stream_close(struct stream *s)
{
	avcodec_free_context(&s->ctx);
	av_packet_free(&s->pkt);
	av_frame_free(&s->frame);
	free(s->data);
	free(s->off);
	free(s->key);
}

/*
 * A quick PC shows only every third picture or fewer. Blend in the ones that
 * are left out, like a camera does, or fast movements look choppy.
 */
static struct {
	int from;		/* first picture to blend, INT_MAX: none */
	int count, w, h;
	uint16_t *sum;
	AVFrame *out;
} blend = { .from = INT_MAX };

static void mix_add(const AVFrame *f)
{
	const __m128i zero = _mm_setzero_si128();
	uint16_t *d;

	if (f->format != AV_PIX_FMT_YUV420P || f->width % 16 || blend.count >= 16)
		return;
	if (!blend.sum || blend.w != f->width || blend.h != f->height) {
		free(blend.sum);
		blend.w = f->width;
		blend.h = f->height;
		blend.count = 0;
		blend.sum = malloc((size_t)blend.w * (blend.h + 2) * 3);
		if (!blend.sum)
			return;
	}
	d = blend.sum;
	for (int p = 0; p < 3; p++) {
		const int w = p ? blend.w / 2 : blend.w, h = p ? (blend.h + 1) / 2 : blend.h;

		for (int y = 0; y < h; y++, d += w) {
			const uint8_t *a = f->data[p] + y * f->linesize[p];

			for (int x = 0; x < w; x += 8) {
				__m128i v = _mm_unpacklo_epi8(_mm_loadl_epi64((const __m128i *)(a + x)), zero);

				if (blend.count)
					v = _mm_add_epi16(v, _mm_loadu_si128((const __m128i *)(d + x)));
				_mm_storeu_si128((__m128i *)(d + x), v);
			}
		}
	}
	blend.count++;
}

/* The average of what was added, or the picture itself if it was only one. */
static AVFrame *mix_result(AVFrame *f)
{
	const int n = blend.count;
	const uint16_t *s = blend.sum;

	if (!f || n < 2 || blend.w != f->width || blend.h != f->height)
		return f;
	if (!blend.out)
		blend.out = av_frame_alloc();
	if (!blend.out)
		return f;
	av_frame_unref(blend.out);
	blend.out->format = f->format;
	blend.out->width = f->width;
	blend.out->height = f->height;
	if (av_frame_get_buffer(blend.out, 32) < 0)
		return f;
	const __m128i half = _mm_set1_epi16(n / 2), part = _mm_set1_epi16(65536 / n + 1);

	for (int p = 0; p < 3; p++) {
		const int w = p ? blend.w / 2 : blend.w, h = p ? (blend.h + 1) / 2 : blend.h;

		for (int y = 0; y < h; y++, s += w)
			for (int x = 0; x < w; x += 8) {
				__m128i v = _mm_loadu_si128((const __m128i *)(s + x));

				v = _mm_mulhi_epu16(_mm_add_epi16(v, half), part);
				_mm_storel_epi64((__m128i *)(blend.out->data[p] + y * blend.out->linesize[p] + x),
						 _mm_packus_epi16(v, v));
			}
	}
	return blend.out;
}

/* Decode up to picture n. Jumps over whole groups when the PC is behind. */
static AVFrame *stream_get(struct stream *s, int n)
{
	int i, k, got = 0;

	blend.count = 0;

	if (n >= s->count)
		n = s->count - 1;
	for (k = n; k > 0 && !s->key[k]; k--)
		;
	if (n < s->next || k > s->next) {
		avcodec_flush_buffers(s->ctx);
		s->next = k;
	}
	for (i = s->next; i <= n; i++) {
		if (want_stop)
			return NULL;
		s->pkt->data = s->data + s->off[i];
		s->pkt->size = s->off[i + 1] - s->off[i];
		if (avcodec_send_packet(s->ctx, s->pkt) < 0)
			break;
		got = !avcodec_receive_frame(s->ctx, s->frame);
		if (got && i >= blend.from && i <= n)
			mix_add(s->frame);
	}
	s->next = i;
	return got ? s->frame : NULL;
}

/*
 * Decode on another core while pictures are drawn. Once a second there is a
 * whole picture that takes three times as long, a small stock hides that.
 * FFmpeg is built without threads: only call it from here while the helper is
 * idle.
 */
#define STOCK 8
static struct {
	struct stream *s;
	pthread_mutex_t lock;
	pthread_cond_t cond;
	int running;		/* there is a helper */
	int go, working;	/* it should work, it does */
	int next, from, fast;	/* fast: only "next", blended since "from" */
	int count;
	int num[STOCK];
	AVFrame *q[STOCK], *cur;
} ahead = { .lock = PTHREAD_MUTEX_INITIALIZER, .cond = PTHREAD_COND_INITIALIZER };

static AVFrame *get_mixed(struct stream *s, int from, int n)
{
	blend.from = from < n ? from : INT_MAX;
	return mix_result(stream_get(s, n));
}

/* Called with the lock held. */
static void ahead_drop(int n)
{
	AVFrame *f = ahead.q[0];

	if (!n)
		return;
	av_frame_unref(f);
	memmove(ahead.q, ahead.q + 1, (STOCK - 1) * sizeof(f));
	memmove(ahead.num, ahead.num + 1, (STOCK - 1) * sizeof(int));
	ahead.q[STOCK - 1] = f;
	ahead.count--;
	ahead_drop(n - 1);
}

static void *ahead_run(void *arg)
{
	pthread_mutex_lock(&ahead.lock);
	for (;;) {
		const int n = ahead.next;
		AVFrame *f;

		if (!ahead.go || ahead.count >= STOCK || n >= ahead.s->count) {
			pthread_cond_wait(&ahead.cond, &ahead.lock);
			continue;
		}
		ahead.working = 1;
		pthread_mutex_unlock(&ahead.lock);
		f = get_mixed(ahead.s, ahead.fast ? ahead.from : INT_MAX, n);
		pthread_mutex_lock(&ahead.lock);
		ahead.working = 0;
		if (f && av_frame_ref(ahead.q[ahead.count], f) >= 0)
			ahead.num[ahead.count++] = n;
		else
			ahead.go = 0;
		if (ahead.fast)
			ahead.go = 0;
		if (ahead.next == n)
			ahead.next = n + 1;
		pthread_cond_broadcast(&ahead.cond);
	}
	return arg;
}

static void ahead_start(struct stream *s)
{
	pthread_t id;
	sigset_t all, old;

	ahead.s = s;
	ahead.cur = av_frame_alloc();
	for (int i = 0; i < STOCK; i++)
		if (!(ahead.q[i] = av_frame_alloc()))
			return;
	sigfillset(&all);
	pthread_sigmask(SIG_SETMASK, &all, &old);
	ahead.running = !pthread_create(&id, NULL, ahead_run, NULL);
	pthread_sigmask(SIG_SETMASK, &old, NULL);
}

static void ahead_idle(void)
{
	if (!ahead.running)
		return;
	pthread_mutex_lock(&ahead.lock);
	ahead.go = 0;
	while (ahead.working)
		pthread_cond_wait(&ahead.cond, &ahead.lock);
	ahead_drop(ahead.count);
	pthread_mutex_unlock(&ahead.lock);
}

static void ahead_order(int n, int from, int fast)
{
	pthread_mutex_lock(&ahead.lock);
	ahead.next = n;
	ahead.from = from;
	ahead.fast = fast;
	ahead.go = 1;
	pthread_cond_broadcast(&ahead.cond);
	pthread_mutex_unlock(&ahead.lock);
}

/* Take picture n from the stock. Waits if it is being decoded. */
static int ahead_take(int *n, int last, int fast)
{
	int ok = 0;

	pthread_mutex_lock(&ahead.lock);
	if (ahead.fast == fast)
		for (;;) {
			/* The screen sets the beat: one picture more or less is not visible. */
			if (fast && ahead.count && abs(ahead.num[0] - *n) <= 1 && ahead.num[0] > last)
				*n = ahead.num[0];
			while (ahead.count && ahead.num[0] < *n)
				ahead_drop(1);
			if (ahead.count) {
				ok = ahead.num[0] == *n;
				break;
			}
			if (!ahead.working && (!ahead.go || ahead.next > *n))
				break;
			if (!fast && ahead.next < *n && !ahead.working)
				ahead.next = *n;
			pthread_cond_wait(&ahead.cond, &ahead.lock);
		}
	if (ok) {
		av_frame_unref(ahead.cur);
		ok = av_frame_ref(ahead.cur, ahead.q[0]) >= 0;
		ahead_drop(1);
		pthread_cond_broadcast(&ahead.cond);
	}
	pthread_mutex_unlock(&ahead.lock);
	return ok;
}

/* Get picture *n and prepare what comes next. Fast: the one at position "then". */
static AVFrame *ahead_get(int *n, int last, int fast, double then)
{
	struct stream *s = ahead.s;
	AVFrame *f;
	int next;

	if (!ahead.cur)
		return NULL;
	if (!ahead.running || !ahead_take(n, last, fast)) {
		ahead_idle();
		f = get_mixed(s, fast && last >= 0 ? last + 1 : INT_MAX, *n);
		if (!f)
			return NULL;
		av_frame_unref(ahead.cur);
		if (av_frame_ref(ahead.cur, f) < 0)
			return NULL;
		if (ahead.running && !fast)
			ahead_order(*n + 1, 0, 0);
	}
	next = then > *n + 1 ? then : *n + 1;
	if (ahead.running && fast && next < s->count)
		ahead_order(next, *n + 1, 1);
	return ahead.cur;
}

/* ---- screen ---- */

static struct {
	int fd, w, h, bpp, stride, lw, lh;
	int rot;		/* 1 clockwise, 2 counterclockwise */
	off_t base;
	struct fb_var_screeninfo v;
	char dev[256];
	uint32_t *rgb;		/* picture in its own size */
	uint8_t *seen;		/* luma that is on the screen now */
	int sw, sh, full;
	double refresh;		/* seconds between two of them, 0: not measured yet */
	int sync;		/* the driver tells when the screen shows a new picture */
	uint32_t *line;		/* scaled picture */
	uint8_t *out;
	int *xi, *xf;
} fb = { .fd = -1 };

static void screen_close(void)
{
	if (fb.fd >= 0)
		close(fb.fd);
	fb.fd = -1;
	free(fb.line);
	free(fb.out);
	free(fb.xi);
	free(fb.xf);
	fb.line = NULL;
	fb.out = NULL;
	fb.xi = fb.xf = NULL;
}

static int screen_open(int takeover)
{
	struct fb_fix_screeninfo fix;
	ssize_t n;

	screen_close();
	n = readlink(fb_link, fb.dev, sizeof(fb.dev) - 1);
	fb.dev[n > 0 ? n : 0] = 0;
	fb.fd = open(fb_path, O_RDWR | O_CLOEXEC);
	if (fb.fd < 0)
		return -1;
	if (ioctl(fb.fd, FBIOGET_VSCREENINFO, &fb.v) || ioctl(fb.fd, FBIOGET_FSCREENINFO, &fix))
		goto fail;
	if (takeover) {
		/* The console is mapped away, so nobody has switched the new driver on. */
		struct fb_var_screeninfo v = fb.v;

		v.activate = FB_ACTIVATE_NOW | FB_ACTIVATE_FORCE;
		if (!ioctl(fb.fd, FBIOPUT_VSCREENINFO, &v)) {
			ioctl(fb.fd, FBIOBLANK, FB_BLANK_UNBLANK);
			if (ioctl(fb.fd, FBIOGET_VSCREENINFO, &fb.v) ||
			    ioctl(fb.fd, FBIOGET_FSCREENINFO, &fix))
				goto fail;
		}
	}
	fb.w = fb.v.xres;
	fb.h = fb.v.yres;
	fb.bpp = fb.v.bits_per_pixel;
	fb.stride = fix.line_length;
	fb.base = (off_t)fb.v.yoffset * fb.stride + fb.v.xoffset * (fb.bpp / 8);
	if (fb.w < 320 || fb.h < 200 || fb.w > 8192 || fb.h > 8192 ||
	    (fb.bpp != 32 && fb.bpp != 24 && fb.bpp != 16) || fb.stride < fb.w * fb.bpp / 8)
		goto fail;
	/*
	 * The firmware of the PiPO X8 turns the picture by 180 degrees in the
	 * display hardware, i915 does not: the same panel needs the other side up.
	 */
	fb.rot = !st->rotate || fb.w >= fb.h ? 0 : strncmp(fix.id, "i915", 4) ? 1 : 2;
	fb.lw = fb.rot ? fb.h : fb.w;
	fb.lh = fb.rot ? fb.w : fb.h;
	fb.line = malloc((size_t)fb.lw * fb.lh * 4 + 16);
	fb.out = malloc((size_t)fb.stride * fb.h);
	fb.xi = malloc(fb.lw * sizeof(int));
	fb.xf = malloc(fb.lw * sizeof(int));
	if (!fb.line || !fb.out || !fb.xi || !fb.xf)
		goto fail;
	fb.full = 1;
	fb.sync = 1;
	fb.refresh = 0;
	return 0;
fail:
	screen_close();
	return -1;
}

/* Wait for the beat of the screen, 50 Hz on many TVs. */
static int screen_sync(void)
{
	uint32_t crtc = 0;
	double t = now();

	if (fb.fd < 0 || !fb.sync)
		return -1;
	fb.sync = !ioctl(fb.fd, FBIO_WAITFORVSYNC, &crtc) && now() - t < 0.06;
	return fb.sync ? 0 : -1;
}

static void screen_measure(void)
{
	double t;

	if (screen_sync())
		return;
	t = now();
	for (int i = 0; i < 4; i++)
		if (screen_sync())
			return;
	fb.refresh = (now() - t) / 4;
	if (fb.refresh < 0.006 || fb.refresh > 0.03)
		fb.sync = 0;
}

static int wants_small(void)
{
	return st->slow || fb.lw * fb.lh <= 1366 * 800;
}

static int screen_changed(void)
{
	char dev[256];
	ssize_t n = readlink(fb_link, dev, sizeof(dev) - 1);

	/*
	 * The initramfs moves /sys away before it starts the real system. If the
	 * screen itself is gone, writing to it fails and that is noticed as well.
	 */
	if (n <= 0)
		return 0;
	dev[n] = 0;
	return strcmp(dev, fb.dev) != 0;
}

static inline int clamp8(int v)
{
	return v < 0 ? 0 : v > 255 ? 255 : v;
}

static void convert_row(const AVFrame *f, int y)
{
	const uint8_t *Y = f->data[0] + y * f->linesize[0];
	const uint8_t *U = f->data[1] + (y / 2) * f->linesize[1];
	const uint8_t *V = f->data[2] + (y / 2) * f->linesize[2];
	uint32_t *d = fb.rgb + (size_t)y * fb.sw;

	int x = 0;

#define K(k) _mm_set1_epi16(k)
	/* Same formula, 4 fractional bits. */
	for (; x + 16 <= fb.sw; x += 16) {
		const __m128i zero = _mm_setzero_si128();
		__m128i yy = _mm_loadu_si128((const __m128i *)(Y + x));
		__m128i uu = _mm_unpacklo_epi8(_mm_loadl_epi64((const __m128i *)(U + x / 2)), zero);
		__m128i vv = _mm_unpacklo_epi8(_mm_loadl_epi64((const __m128i *)(V + x / 2)), zero);

		uu = _mm_slli_epi16(_mm_sub_epi16(uu, K(128)), 7);
		vv = _mm_slli_epi16(_mm_sub_epi16(vv, K(128)), 7);
		__m128i rv = _mm_mulhi_epi16(vv, K(14688)), bu = _mm_mulhi_epi16(uu, K(17312));
		__m128i gc = _mm_add_epi16(_mm_mulhi_epi16(uu, K(1760)), _mm_mulhi_epi16(vv, K(4352)));

		for (int i = 0; i < 2; i++) {
			__m128i l = i ? _mm_unpackhi_epi8(yy, zero) : _mm_unpacklo_epi8(yy, zero);
#define HALF(c) (i ? _mm_unpackhi_epi16(c, c) : _mm_unpacklo_epi16(c, c))
			l = _mm_slli_epi16(_mm_sub_epi16(l, K(16)), 6);
			l = _mm_add_epi16(_mm_mulhi_epi16(l, K(19072)), K(8));
			__m128i r = _mm_srai_epi16(_mm_add_epi16(l, HALF(rv)), 4);
			__m128i g = _mm_srai_epi16(_mm_sub_epi16(l, HALF(gc)), 4);
			__m128i b = _mm_srai_epi16(_mm_add_epi16(l, HALF(bu)), 4);
#undef HALF
			b = _mm_unpacklo_epi8(_mm_packus_epi16(b, b), _mm_packus_epi16(g, g));
			r = _mm_unpacklo_epi8(_mm_packus_epi16(r, r), zero);
			_mm_storeu_si128((__m128i *)(d + x + i * 8), _mm_unpacklo_epi16(b, r));
			_mm_storeu_si128((__m128i *)(d + x + i * 8 + 4), _mm_unpackhi_epi16(b, r));
		}
	}
#undef K
	for (; x < fb.sw; x++) {
		int l = 298 * (Y[x] - 16) + 128, u = U[x / 2] - 128, v = V[x / 2] - 128;

		d[x] = clamp8((l + 459 * v) >> 8) << 16 |
		       clamp8((l - 55 * u - 136 * v) >> 8) << 8 |
		       clamp8((l + 541 * u) >> 8);
	}
}

static inline __m128i mix(__m128i a, __m128i b, int f)
{
	/* a + (b - a) * f / 128, two pixels of 16 bit channels */
	return _mm_add_epi16(a, _mm_srai_epi16(_mm_mullo_epi16(_mm_sub_epi16(b, a),
							   _mm_set1_epi16(f)), 7));
}

static void scale_row(int y)
{
	const __m128i zero = _mm_setzero_si128();
	int sy = (int)(((2LL * y + 1) * fb.sh * 64) / fb.lh) - 64;
	uint32_t *d = fb.line + (size_t)y * fb.lw;
	const uint32_t *a, *b;
	int fy;

	if (sy < 0)
		sy = 0;
	fy = sy & 127;
	sy >>= 7;
	a = fb.rgb + (size_t)sy * fb.sw;
	if (fb.lw == fb.sw && fb.lh == fb.sh) {
		memcpy(d, a, fb.lw * 4);
		return;
	}
	b = sy + 1 < fb.sh ? a + fb.sw : a;
	for (int x = 0; x < fb.lw; x++) {
		int i = fb.xi[x];
		__m128i p = _mm_unpacklo_epi8(_mm_loadl_epi64((const __m128i *)(a + i)), zero);
		__m128i q = _mm_unpacklo_epi8(_mm_loadl_epi64((const __m128i *)(b + i)), zero);

		p = mix(p, q, fy);
		p = mix(p, _mm_unpackhi_epi64(p, p), fb.xf[x]);
		d[x] = _mm_cvtsi128_si32(_mm_packus_epi16(p, p));
	}
}

static void put_pixels(uint8_t *o, const uint32_t *s, int n, int step)
{
	const struct fb_var_screeninfo *v = &fb.v;

	if (fb.bpp == 32 && v->red.offset == 16 && v->blue.offset == 0) {
		uint32_t *d = (uint32_t *)o;

		if (step == 1)
			memcpy(d, s, n * 4);
		else
			for (int i = 0; i < n; i++, s += step)
				d[i] = *s;
		return;
	}
	for (int i = 0; i < n; i++, s += step) {
		uint32_t c = *s, p;

		p = (c >> 16 & 255) >> (8 - v->red.length) << v->red.offset |
		    (c >> 8 & 255) >> (8 - v->green.length) << v->green.offset |
		    (c & 255) >> (8 - v->blue.length) << v->blue.offset;
		memcpy(o + i * (fb.bpp / 8), &p, fb.bpp / 8);
	}
}

/* Small blocks, as every step across the picture is a new cache line. */
static void put_turned(void)
{
	const int cw = fb.rot == 1, step = cw ? -fb.lw : fb.lw;

	for (int y = 0; y < fb.h; y += 16)
		for (int x = 0; x < fb.w; x += 16)
			for (int j = y; j < y + 16 && j < fb.h; j++) {
				int n = fb.w - x < 16 ? fb.w - x : 16;
				int row = cw ? fb.lh - 1 - x : x, col = cw ? j : fb.lw - 1 - j;

				put_pixels(fb.out + (size_t)j * fb.stride + x * (fb.bpp / 8),
					   fb.line + (size_t)row * fb.lw + col, n, step);
			}
}

static inline __m128i *at(uint32_t *p)
{
	return (__m128i *)p;
}

/* The same for the usual pixel format, 4x4 pixels at a time. */
static void put_turned_sse(void)
{
	const int cw = fb.rot == 1, px = fb.stride / 4;

	for (int y = 0; y < fb.h; y += 16)
		for (int x = 0; x < fb.w; x += 4) {
			const int step = cw ? -fb.lw : fb.lw;
			uint32_t *in = fb.line + (size_t)(cw ? fb.lh - 1 - x : x) * fb.lw;
			uint32_t *out = (uint32_t *)fb.out + (size_t)y * px + x;

			for (int j = 0; j < 16; j += 4) {
				uint32_t *i = in + (cw ? y + j : fb.lw - 4 - y - j);
				uint32_t *o = out + (size_t)(cw ? j : j + 3) * px;
				const int down = cw ? px : -px;
				__m128i a = _mm_loadu_si128(at(i)), b = _mm_loadu_si128(at(i + step));
				__m128i c = _mm_loadu_si128(at(i + 2 * step)), d = _mm_loadu_si128(at(i + 3 * step));
				__m128i ab = _mm_unpacklo_epi32(a, b), cd = _mm_unpacklo_epi32(c, d);
				__m128i AB = _mm_unpackhi_epi32(a, b), CD = _mm_unpackhi_epi32(c, d);

				_mm_storeu_si128(at(o), _mm_unpacklo_epi64(ab, cd));
				_mm_storeu_si128(at(o + down), _mm_unpackhi_epi64(ab, cd));
				_mm_storeu_si128(at(o + 2 * down), _mm_unpacklo_epi64(AB, CD));
				_mm_storeu_si128(at(o + 3 * down), _mm_unpackhi_epi64(AB, CD));
			}
		}
}

static int put_rows(int from, int to)
{
	size_t len = (size_t)(to - from) * fb.stride - (fb.stride - fb.w * (fb.bpp / 8));
	off_t at = fb.base + (off_t)from * fb.stride;
	size_t done = 0;

	while (done < len) {
		ssize_t n = pwrite(fb.fd, fb.out + (size_t)from * fb.stride + done, len - done, at + done);

		if (n < 0 && errno == EINTR)
			continue;
		if (n <= 0)
			return -1;
		done += n;
	}
	return 0;
}

static int row_differs(const uint8_t *a, const uint8_t *b, int n)
{
	const __m128i lim = _mm_set1_epi8(1);
	int x;

	for (x = 0; x + 16 <= n; x += 16) {
		__m128i p = _mm_loadu_si128((const __m128i *)(a + x));
		__m128i q = _mm_loadu_si128((const __m128i *)(b + x));
		__m128i d = _mm_or_si128(_mm_subs_epu8(p, q), _mm_subs_epu8(q, p));

		if (_mm_movemask_epi8(_mm_cmpeq_epi8(_mm_subs_epu8(d, lim), _mm_setzero_si128())) != 0xffff)
			return 1;
	}
	return 0;
}

/* Two processors share the rows of a picture, if there are enough of them. */
static struct {
	pthread_mutex_t lock;
	pthread_cond_t cond;
	int running, busy, from, to;
	void (*work)(int from, int to);
} half = { .lock = PTHREAD_MUTEX_INITIALIZER, .cond = PTHREAD_COND_INITIALIZER };

static void *half_run(void *arg)
{
	pthread_mutex_lock(&half.lock);
	for (;;) {
		while (!half.busy)
			pthread_cond_wait(&half.cond, &half.lock);
		pthread_mutex_unlock(&half.lock);
		half.work(half.from, half.to);
		pthread_mutex_lock(&half.lock);
		half.busy = 0;
		pthread_cond_broadcast(&half.cond);
	}
	return arg;
}

static void half_start(void)
{
	pthread_t id;
	sigset_t all, old;

	sigfillset(&all);
	pthread_sigmask(SIG_SETMASK, &all, &old);
	half.running = !pthread_create(&id, NULL, half_run, NULL);
	pthread_sigmask(SIG_SETMASK, &old, NULL);
}

static void share_rows(void (*work)(int from, int to), int rows)
{
	const int mid = half.running ? rows / 2 : rows;

	if (mid < rows) {
		pthread_mutex_lock(&half.lock);
		half.work = work;
		half.from = mid;
		half.to = rows;
		half.busy = 1;
		pthread_cond_broadcast(&half.cond);
		pthread_mutex_unlock(&half.lock);
	}
	work(0, mid);
	if (mid < rows) {
		pthread_mutex_lock(&half.lock);
		while (half.busy)
			pthread_cond_wait(&half.cond, &half.lock);
		pthread_mutex_unlock(&half.lock);
	}
}

static const AVFrame *draw_frame;
static uint8_t *draw_dirty;

static void convert_rows(int from, int to)
{
	const AVFrame *f = draw_frame;

	for (int y = from; y < to; y++) {
		const uint8_t *s = f->data[0] + y * f->linesize[0];

		if (!fb.full && !row_differs(s, fb.seen + (size_t)y * fb.sw, fb.sw))
			continue;
		memcpy(fb.seen + (size_t)y * fb.sw, s, fb.sw);
		convert_row(f, y);
		draw_dirty[y] = 1;
	}
}

static int row_dirty(int y)
{
	int sy = (int)(((2LL * y + 1) * fb.sh * 64) / fb.lh) - 64;

	sy = sy < 0 ? 0 : sy >> 7;
	return draw_dirty[sy] || draw_dirty[sy + 1];
}

static void scale_rows(int from, int to)
{
	for (int y = from; y < to; y++) {
		if (!row_dirty(y))
			continue;
		scale_row(y);
		if (!fb.rot)
			put_pixels(fb.out + (size_t)y * fb.stride, fb.line + (size_t)y * fb.lw, fb.lw, 1);
	}
}

/* Draw the rows that changed. Returns -1 if the screen is gone. */
static int screen_draw(const AVFrame *f)
{
	int y, run, any = 0;
	uint8_t *dirty;

	if (f->width < 64 || f->height < 64 || f->format != AV_PIX_FMT_YUV420P)
		return -1;
	if (f->width != fb.sw || f->height != fb.sh || !fb.rgb) {
		free(fb.rgb);
		free(fb.seen);
		fb.sw = f->width;
		fb.sh = f->height;
		fb.rgb = calloc((size_t)fb.sw * (fb.sh + 1) + 4, 4);
		fb.seen = calloc(fb.sw, fb.sh);
		if (!fb.rgb || !fb.seen) {
			free(fb.rgb);
			free(fb.seen);
			fb.rgb = NULL;
			fb.seen = NULL;
			fb.sw = 0;
			return -1;
		}
		fb.full = 1;
	}
	if (fb.full)
		for (int x = 0; x < fb.lw; x++) {
			int p = (int)(((2LL * x + 1) * fb.sw * 64) / fb.lw) - 64;

			if (p < 0)
				p = 0;
			if (p > (fb.sw - 1) * 128 - 1)
				p = (fb.sw - 1) * 128 - 1;
			fb.xi[x] = p >> 7;
			fb.xf[x] = p & 127;
		}
	dirty = calloc(1, fb.sh + 1);
	if (!dirty)
		return -1;
	draw_frame = f;
	draw_dirty = dirty;
	share_rows(convert_rows, fb.sh);
	share_rows(scale_rows, fb.lh);
	for (y = 0, run = -1; y <= fb.lh; y++) {
		if (y < fb.lh && row_dirty(y)) {
			if (run < 0)
				run = y;
			any = 1;
		} else if (run >= 0) {
			if (!fb.rot && put_rows(run, y))
				goto gone;
			run = -1;
		}
	}
	if (fb.rot && any) {
		if (fb.bpp == 32 && fb.v.red.offset == 16 && !fb.v.blue.offset &&
		    !(fb.w % 4) && !(fb.h % 16) && !(fb.stride % 4))
			put_turned_sse();
		else
			put_turned();
		if (put_rows(0, fb.h))
			goto gone;
	}
	fb.full = 0;
	free(dirty);
	return 0;
gone:
	free(dirty);
	return -1;
}

/* For the X server, which shows it until Kodi is there. */
static void save_picture(void)
{
	const uint32_t head[3] = { 0x504e4f49, fb.sw, fb.sh };
	size_t n = (size_t)fb.sw * fb.sh;
	FILE *f;

	if (!fb.rgb || !access(in_dir(run_dir, "picture"), F_OK))
		return;
	f = fopen(in_dir(run_dir, "picture.new"), "wb");
	if (!f)
		return;
	if (fwrite(head, 4, 3, f) == 3 && fwrite(fb.rgb, 4, n, f) == n && !fclose(f))
		rename(in_dir(run_dir, "picture.new"), in_dir(run_dir, "picture"));
	else
		unlink(in_dir(run_dir, "picture.new"));
}

static void draw_final(const char *dir)
{
	struct stream s;
	AVFrame *f;

	if (stream_open(&s, in_dir(dir, "final.h264")) < 0)
		return;
	f = stream_get(&s, 0);
	if (f && (screen_changed() || fb.fd < 0 || screen_draw(f)) && !screen_open(1))
		screen_draw(f);
	if (f && f->width == fb.sw && f->height == fb.sh)
		save_picture();
	stream_close(&s);
}

/*
 * The text console wipes the screen when a graphics driver takes over. In
 * graphics mode it keeps its hands off, and Xorg stays in that mode.
 */
static void console_mode(int mode)
{
	int fd = getenv("ION_INTRO_ROOT") ? -1 : open("/dev/tty0", O_RDWR | O_NOCTTY | O_CLOEXEC);

	if (fd < 0)
		return;
	ioctl(fd, KDSETMODE, mode);
	close(fd);
}

static int copy_file(const char *from, const char *to)
{
	size_t len;
	uint8_t *p = load(from, &len);
	FILE *f = p ? fopen(to, "wb") : NULL;
	int ok = f && fwrite(p, 1, len, f) == len;

	if (f && fclose(f))
		ok = 0;
	free(p);
	return ok ? 0 : -1;
}

/* Both sizes have the same pictures at the same positions. */
static int change_size(struct stream *s, const char *dir)
{
	ahead_idle();
	stream_close(s);
	st->small = !st->small;
	return stream_open(s, in_dir(dir, movie()));
}

/* The boot was quicker than expected: show the rest fast instead of jumping. */
static void run_out(struct stream *s, int end)
{
	const double start = now(), from = st->pos;
	double t;

	if (fb.fd < 0 || screen_changed())
		return;
	while (!want_stop && (t = now() - start) < RUN_OUT) {
		int n = from + (end - from) * t / RUN_OUT;
		AVFrame *f = stream_get(s, n);

		if (!f || screen_draw(f))
			return;
		st->pos = n;
		nap(start + t + 0.016 - now());
	}
}

/* Seconds for the whole animation, can be set in a file. */
static double show_time(void)
{
	double t = 0;
	FILE *f = fopen(in_dir(store_dir, "seconds"), "r");

	if (f) {
		if (fscanf(f, "%lf", &t) != 1)
			t = 0;
		fclose(f);
	}
	return t >= 2 && t <= 60 ? t : SHOW;
}

/* Panels in laptops and tablets do not go dark like a TV. */
static double settle_time(void)
{
	char path[512], name[256], line[32];
	double t = 0;
	struct dirent *e;
	DIR *d = opendir("/sys/class/drm");
	FILE *f;

	if (!d)
		return SETTLE;
	while ((e = readdir(d))) {
		if (strncmp(e->d_name, "card", 4) || !strchr(e->d_name, '-') ||
		    strstr(e->d_name, "eDP") || strstr(e->d_name, "LVDS") || strstr(e->d_name, "DSI"))
			continue;
		snprintf(name, sizeof(name), "%s", e->d_name);
		snprintf(path, sizeof(path), "/sys/class/drm/%s/status", name);
		f = fopen(path, "r");
		if (!f)
			continue;
		if (fgets(line, sizeof(line), f) && !strncmp(line, "connected", 9))
			t = SETTLE;
		fclose(f);
	}
	closedir(d);
	return t;
}

/* What is left of the animation starts at t and ends with the boot or later. */
static void begin_at(double t, double boot_end, int end)
{
	const double least = t + show_time() * (1 - st->pos / end);

	st->hold = 2;
	st->begin = t;
	st->until = boot_end > least ? boot_end : least;
}

/*
 * An Atom is busy with the boot for many seconds. Two threads that sleep
 * half of the time may go first if there are others left for the boot.
 */
static void go_first(int cores)
{
	const struct sched_param rr = { .sched_priority = 1 };

	if (cores > 2 && !getenv("ION_INTRO_ROOT"))
		sched_setscheduler(0, SCHED_RR, &rr);
}

static int play(struct stream *s, const char *dir)
{
	double last = now(), length = 0, came = 0, dark = 0, checked = 0, load = 0, t, due = last, period = 1 / FPS, beat = period / 2;
	/* A single core has to do the boot as well. */
	const int cores = sysconf(_SC_NPROCESSORS_ONLN);
	const double spare = cores > 1 ? 0.1 : 1.5;
	int shown = -1, drawn = 0, synced = 0, beats, end = s->count - 1;

	setpriority(PRIO_PROCESS, 0, cores > 1 ? -5 : 10);
	go_first(cores);
	ahead_start(s);
	if (cores > 2)
		half_start();
	while (!want_stop && (!want_finish || st->hold == 1 || (st->hold && now() < st->until + 0.3))) {
		double work, rate = 1, left, step, tick;
		AVFrame *f;
		int n;

		t = now();
		if (t - st->start > RUN_LIMIT) {
			console_mode(KD_TEXT);
			break;
		}
		if (length <= 0 && t - checked > 0.2) {
			length = read_time(&came, &dark);
			checked = t;
			if (!st->hold && came > 0 && came < (dark > 0 ? WAIT_DARK : WAIT_DRIVER) && !st->changed)
				st->hold = 1;
		}
		/* Something is different this time: do not wait forever. */
		if (st->hold == 1 && (want_finish || t > st->start + came + 3))
			begin_at(t, st->start + length - HOLD, end);
		if (!st->hold && (length > 0 || t - st->start > 1.5))
			begin_at(t, st->start + length - HOLD, end);
		if (st->hold == 2) {
			/* The boot is over: no need to play slower than normal. */
			if (want_finish) {
				left = (t > st->begin ? t : st->begin) + show_time() * (1 - st->pos / end);
				if (st->until > left + 0.3)
					st->until = left;
			}
			left = st->until - last;
			rate = (end - st->pos) / FPS / (left > 0.05 ? left : 0.05);
			if (rate < 0.4)
				rate = 0.4;
		}
		if (fb.fd < 0 || screen_changed()) {
			/* Without a screen the animation waits instead of skipping pictures. */
			if (screen_open(0)) {
				last = due = t;
				nap(0.01);
				continue;
			}
			/* Fill it before it is switched on. */
			if (ahead.cur && ahead.cur->data[0])
				screen_draw(ahead.cur);
			if (screen_open(1)) {
				last = due = t;
				nap(0.01);
				continue;
			}
			/* Redraw what was there while the next picture is prepared. */
			if (ahead.cur && ahead.cur->data[0] && screen_draw(ahead.cur))
				screen_close();
			load = drawn = 0;
			last = due = t = now();
			if (!st->changed) {
				st->changed = t;
				st->settle = settle_time();
			}
			/* If it has begun already, it pauses. */
			if (st->hold)
				begin_at(t + st->settle, st->start + length - HOLD, end);
		}
		if (fb.fd >= 0 && wants_small() != st->small) {
			if (change_size(s, dir) < 0)
				return 1;
			shown = -1;
		}
		if (st->hold == 1 || (st->hold && t < st->begin)) {
			n = st->pos;
			if (shown < 0) {
				f = ahead_get(&n, -1, 0, 0);
				if (f && fb.fd >= 0 && screen_draw(f))
					screen_close();
				shown = n;
			}
			if (st->hold == 2 && !fb.refresh)
				screen_measure();
			last = due = t;
			nap(0.01);
			continue;
		}
		/*
		 * 30 pictures a second do not fit a 50 Hz screen. Show every one
		 * for the same number of beats, that is a little slower but even.
		 */
		beats = 0;
		if (st->hold == 2 && rate > 0.8 && rate < 1.25 && (cores > 1 || want_finish)) {
			if (!fb.refresh)
				screen_measure();
			if (fb.sync && fb.refresh > 0) {
				beats = 1 / (FPS * fb.refresh) + 0.5;
				if (beats < 1)
					beats = 1;
				rate = 1 / (FPS * fb.refresh * beats);
				st->until = last + (end - st->pos) / FPS / rate;
			}
		}
		/* A steady beat: being a little late does not change what comes next. */
		tick = synced || t - due > period ? t : due;
		step = (tick - last) * FPS * rate;
		if (step > 0.9 && step < 1.1)
			step = 1;
		/* After a pause, go on where it stopped and catch up bit by bit. */
		if (step > 6 && (st->hold != 2 || st->until - t > 1))
			step = 6;
		st->pos = st->pos + step > end ? end : st->pos + step;
		last = tick;
		n = st->pos;
		/* The one shown may be a little ahead of its time. */
		if (rate > 2 && n < shown)
			n = shown;
		if (n != shown) {
			f = ahead_get(&n, shown, rate > 2, st->pos + FPS * rate * beat);
			if (f && fb.fd >= 0 && screen_draw(f))
				screen_close();
			shown = n;
		}
		if (n >= end) {
			ahead_idle();
			draw_final(dir);
			while (!want_stop && !want_finish && now() - st->start < RUN_LIMIT) {
				if (screen_changed())
					draw_final(dir);
				nap(0.1);
			}
			if (!want_stop && !want_finish)
				console_mode(KD_TEXT);
			break;
		}
		/* Leave a part of a slow processor to the boot itself. */
		work = now() - t;
		load += work;
		if (++drawn == 15) {
			if (!st->small && load / drawn > 0.045)
				st->slow = 1;
			load = drawn = 0;
		}
		if (st->shown < 3000) {
			st->log[st->shown].at = t - st->start;
			st->log[st->shown].work = work;
			st->log[st->shown++].picture = n;
		}
		/* Every picture once, as long as the screen can show that many. */
		period = rate > 2 ? 0.5 / FPS : 1 / (FPS * rate);
		due = last + period;
		synced = (rate > 2 || beats) && !screen_sync();
		if (synced && beats) {
			while (now() - tick < (beats - 0.5) * fb.refresh && !screen_sync())
				;
			continue;
		}
		if (synced) {
			/* How long a picture stays, for the one prepared now. */
			t = now();
			if (t - tick < 0.06)
				beat += (t - tick - beat) / 8;
			continue;
		}
		beat = period;
		t = now();
		nap(t + work * spare > due ? work * spare : due - t);
	}
	ahead_idle();
	if (want_stop)
		return 1;
	if (want_finish) {
		if (st->pos < end) {
			run_out(s, end);
			draw_final(dir);
		}
		write_time(finish_at - st->start, st->changed ? st->changed - st->start : 0, st->settle);
	}
	return 0;
}

/* The number in the state file may belong to another process by now. */
static int is_player(int pid)
{
	char path[64], name[32] = "";
	FILE *f;

	if (pid < 2)
		return 0;
	if (getenv("ION_INTRO_ROOT"))
		return !kill(pid, 0);
	snprintf(path, sizeof(path), "/proc/%d/comm", pid);
	f = fopen(path, "r");
	if (!f)
		return 0;
	if (!fgets(name, sizeof(name), f))
		name[0] = 0;
	fclose(f);
	return !strncmp(name, "ion-boot-intro", 14);
}

static int send_and_wait(int sig, double limit)
{
	double until;
	int pid;

	if (map_state(0))
		return 0;
	pid = st->pid;
	if (sig != SIGHUP)
		st->ended = 1;
	if (is_player(pid) && !kill(pid, sig == SIGHUP ? SIGTERM : sig)) {
		const double asked = now();

		until = asked + limit;
		while (is_player(pid) && now() < until) {
			/* On a fast PC Kodi waits for the animation. */
			if (sig == SIGUSR1 && st->until + limit > until && st->until < asked + RUN_LIMIT - 10)
				until = st->until + limit;
			nap(0.01);
		}
		if (is_player(pid))
			kill(pid, SIGKILL);
	}
	st->pid = 0;
	if (sig != SIGHUP) {
		unlink(in_dir(run_dir, "intro.h264"));
		unlink(in_dir(run_dir, "intro-small.h264"));
		unlink(in_dir(run_dir, "final.h264"));
	}
	return 0;
}

int main(int argc, char **argv)
{
	const char *mode = argc > 1 ? argv[1] : "", *e;
	struct sigaction sa = { .sa_handler = on_signal };
	struct stream s;
	AVFrame *f;
	int first;

	/* For tests on a development PC. */
	if ((e = getenv("ION_INTRO_ROOT"))) {
		run_dir = strdup(in_dir(e, "run"));
		store_dir = strdup(in_dir(e, "store"));
		data_dir = strdup(in_dir(e, "splash"));
		fb_path = strdup(in_dir(e, "fb0"));
		fb_link = strdup(in_dir(e, "fb0-link"));
	}
	av_log_set_level(AV_LOG_QUIET);
	if (!strcmp(mode, "--stop")) {
		send_and_wait(SIGTERM, 0.5);
		console_mode(KD_TEXT);
		return 0;
	}
	if (!strcmp(mode, "--finish"))
		return send_and_wait(SIGUSR1, 1.6);

	first = !strcmp(mode, "--start");
	if (!first && strcmp(mode, "--continue"))
		return 2;
	if (map_state(first))
		return 1;
	sigaction(SIGTERM, &sa, NULL);
	sigaction(SIGINT, &sa, NULL);
	sigaction(SIGUSR1, &sa, NULL);

	if (first) {
		memset(st, 0, sizeof(*st));
		st->rotate = argc > 2 && !strcmp(argv[2], "--rotate");
		if (screen_open(0))
			return 1;
		st->small = wants_small();
		if (stream_open(&s, in_dir(data_dir, movie())) < 0)
			return 1;
		f = stream_get(&s, 0);
		if (!f || screen_draw(f))
			return 1;
		st->start = now();
		first = fork();
		if (first < 0)
			return 1;
		if (first) {
			st->pid = first;
			return 0;
		}
		setsid();
		console_mode(KD_GRAPHICS);
		first = open("/dev/null", O_RDWR);
		dup2(first, 0);
		dup2(first, 1);
		dup2(first, 2);
		/* The initramfs disappears, /run stays. */
		if (copy_file(in_dir(data_dir, "intro.h264"), in_dir(run_dir, "intro.h264")) ||
		    copy_file(in_dir(data_dir, "intro-small.h264"), in_dir(run_dir, "intro-small.h264")) ||
		    copy_file(in_dir(data_dir, "final.h264"), in_dir(run_dir, "final.h264")))
			st->ended = 1;
		return play(&s, data_dir);
	}

	if (st->ended)
		return 0;
	if (stream_open(&s, in_dir(run_dir, movie())) < 0)
		return 1;
	/* Get ready first, then replace the old instance without a visible break. */
	go_first(sysconf(_SC_NPROCESSORS_ONLN));
	screen_open(0);
	/* The old instance goes on meanwhile: catch up with it. */
	first = -1;
	for (int i = 0; i < 20 && first < (int)st->pos; i++) {
		first = st->pos;
		stream_get(&s, first);
	}
	send_and_wait(SIGHUP, 0.3);
	if (st->ended)
		return 0;
	st->pid = getpid();
	console_mode(KD_GRAPHICS);
	return play(&s, run_dir);
}
