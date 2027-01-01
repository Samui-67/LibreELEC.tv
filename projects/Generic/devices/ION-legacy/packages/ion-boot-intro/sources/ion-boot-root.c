// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * Keep the last picture of the boot animation on the X root window until Kodi
 * has its own splash up, and hide the pointer meanwhile. Works on the root
 * window only, so it can never cover anything or take the input focus. Kodi
 * takes the picture from the property for its own window, see the Kodi patch.
 */
#define _GNU_SOURCE
#include <X11/Xlib.h>
#include <X11/Xatom.h>
#include <X11/Xutil.h>
#include <X11/cursorfont.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>

#include "libavcodec/avcodec.h"

#define PICTURE "/usr/share/ion-boot-intro/final.h264"
#ifndef READY
#define READY "/run/ion-boot-intro/xorg"
#endif

static double now(void)
{
	struct timespec t;

	clock_gettime(CLOCK_MONOTONIC, &t);
	return t.tv_sec + t.tv_nsec / 1e9;
}

/* A window can vanish between two requests, that is no reason to stop. */
static int ignore(Display *d, XErrorEvent *e)
{
	(void)d;
	(void)e;
	return 0;
}

static AVFrame *load(const char *path)
{
	const AVCodec *codec = avcodec_find_decoder(AV_CODEC_ID_H264);
	AVCodecContext *c = codec ? avcodec_alloc_context3(codec) : NULL;
	AVPacket *p = av_packet_alloc();
	AVFrame *f = av_frame_alloc();
	FILE *in = fopen(path, "rb");
	long len;

	if (!c || !p || !f || !in || fseek(in, 0, SEEK_END) || (len = ftell(in)) <= 0)
		return NULL;
	rewind(in);
	c->thread_count = 1;
	if (av_new_packet(p, len) || fread(p->data, 1, len, in) != (size_t)len ||
	    avcodec_open2(c, codec, NULL) || avcodec_send_packet(c, p))
		return NULL;
	avcodec_send_packet(c, NULL);
	fclose(in);
	return avcodec_receive_frame(c, f) || f->format != AV_PIX_FMT_YUV420P ? NULL : f;
}

static int clamp8(int v)
{
	return v < 0 ? 0 : v > 255 ? 255 : v;
}

static int sample(const uint8_t *p, int stride, int w, int h, int x, int y)
{
	int x0 = x >> 8, y0 = y >> 8, fx = x & 255, fy = y & 255;
	int x1 = x0 + 1 < w ? x0 + 1 : x0, y1 = y0 + 1 < h ? y0 + 1 : y0;
	int a = p[y0 * stride + x0] * (256 - fx) + p[y0 * stride + x1] * fx;
	int b = p[y1 * stride + x0] * (256 - fx) + p[y1 * stride + x1] * fx;

	return (a * (256 - fy) + b * fy + 32768) >> 16;
}

static uint32_t *render(const AVFrame *f, int w, int h)
{
	uint32_t *data;

	/* A root window across two screens would only stretch the picture. */
	if (w < 320 || h < 200 || w * 10 > h * 24)
		return NULL;
	data = malloc((size_t)w * h * 4);
	for (int y = 0; data && y < h; y++) {
		uint32_t *o = data + (size_t)y * w;
		int sy = (int)((int64_t)y * f->height * 256 / h);

		for (int x = 0; x < w; x++) {
			int sx = (int)((int64_t)x * f->width * 256 / w);
			int l = 298 * (sample(f->data[0], f->linesize[0], f->width, f->height, sx, sy) - 16) + 128;
			int u = f->data[1][(sy >> 9) * f->linesize[1] + (sx >> 9)] - 128;
			int v = f->data[2][(sy >> 9) * f->linesize[2] + (sx >> 9)] - 128;

			o[x] = clamp8((l + 459 * v) >> 8) << 16 |
			       clamp8((l - 55 * u - 136 * v) >> 8) << 8 | clamp8((l + 541 * u) >> 8);
		}
	}
	return data;
}

static Pixmap upload(Display *d, uint32_t *data, int w, int h)
{
	int s = DefaultScreen(d), depth = DefaultDepth(d, s);
	XImage *img;
	Pixmap pm;

	if (!data || depth < 24)
		return None;
	img = XCreateImage(d, DefaultVisual(d, s), depth, ZPixmap, 0, (char *)data, w, h, 32, w * 4);
	if (!img)
		return None;
	if (img->bits_per_pixel != 32 || img->red_mask != 0xff0000) {
		img->data = NULL;
		XDestroyImage(img);
		return None;
	}
	pm = XCreatePixmap(d, DefaultRootWindow(d), w, h, depth);
	XPutImage(d, pm, DefaultGC(d, s), img, 0, 0, 0, 0, w, h);
	img->data = NULL;
	XDestroyImage(img);
	return pm;
}

/* Xorg most likely uses the size the screen has now, turned if it is upright. */
static void guess_size(int *w, int *h)
{
	FILE *f = fopen("/sys/class/graphics/fb0/virtual_size", "r");
	int t;

	if (f && fscanf(f, "%d,%d", w, h) == 2 && *w < *h) {
		t = *w;
		*w = *h;
		*h = t;
	}
	if (f)
		fclose(f);
}

static int covered(Display *d, Window root, int w, int h)
{
	Window r, parent, *kids = NULL;
	XWindowAttributes a;
	unsigned int n = 0;
	int hit = 0;

	if (!XQueryTree(d, root, &r, &parent, &kids, &n))
		return 0;
	while (n-- && !hit)
		hit = XGetWindowAttributes(d, kids[n], &a) && a.map_state == IsViewable &&
		      a.class == InputOutput && a.width * 10 >= w * 8 && a.height * 10 >= h * 8;
	if (kids)
		XFree(kids);
	return hit;
}

int main(int argc, char **argv)
{
	double start = now(), seen = 0;
	int w = 0, h = 0, rw = 0, rh = 0;
	uint32_t *data = NULL;
	Pixmap pm = None, dot;
	Cursor blank;
	XColor c = { 0 };
	Display *d;
	AVFrame *f;
	Window root;
	Atom prop;

	av_log_set_level(AV_LOG_QUIET);
	f = load(argc > 1 ? argv[1] : PICTURE);
	if (!f)
		return 1;
	/* Started together with Xorg, to have the picture ready in time. */
	guess_size(&rw, &rh);
	if (rw > 0 && rh > 0)
		data = render(f, rw, rh);
	/* Xorg never answers a connection that comes before it is ready. */
	while (access(READY, F_OK) || !(d = XOpenDisplay(NULL))) {
		if (now() - start > 90)
			return 1;
		usleep(5000);
	}
	start = now();
	unlink("/run/ion-boot-intro/picture");
	XSetErrorHandler(ignore);
	root = DefaultRootWindow(d);
	prop = XInternAtom(d, "_ION_SPLASH_PIXMAP", False);
	dot = XCreateBitmapFromData(d, root, "\0", 1, 1);
	blank = XCreatePixmapCursor(d, dot, dot, &c, &c, 0, 0);

	while (now() - start < 60 && (!seen || now() - seen < 5)) {
		XWindowAttributes a;

		if (!XGetWindowAttributes(d, root, &a))
			return 1;
		if (a.width != w || a.height != h) {
			if (pm)
				XFreePixmap(d, pm);
			w = a.width;
			h = a.height;
			if (w != rw || h != rh) {
				free(data);
				data = render(f, w, h);
				rw = w;
				rh = h;
			}
			pm = upload(d, data, w, h);
			if (pm)
				XChangeProperty(d, root, prop, XA_PIXMAP, 32, PropModeReplace,
						(unsigned char *)&pm, 1);
			else
				XDeleteProperty(d, root, prop);
		}
		if (!seen) {
			/* The window manager paints the root black and sets a pointer. */
			if (pm) {
				XSetWindowBackgroundPixmap(d, root, pm);
				XClearWindow(d, root);
			}
			XDefineCursor(d, root, blank);
			if (covered(d, root, w, h))
				seen = now();
		}
		XSync(d, False);
		/* Quick enough that the black of the window manager is never seen. */
		usleep(seen ? 200000 : now() - start < 10 ? 15000 : 60000);
	}
	XDeleteProperty(d, root, prop);
	/* Back to the usual look, which is what shows between programs later on. */
	XSetWindowBackground(d, root, BlackPixel(d, DefaultScreen(d)));
	XClearWindow(d, root);
	XDefineCursor(d, root, XCreateFontCursor(d, XC_left_ptr));
	XCloseDisplay(d);
	/* People switch PCs off hard. Keep the learned boot time anyway. */
	w = open("/storage/.cache/ion-boot-intro", O_RDONLY | O_DIRECTORY);
	if (w >= 0)
		syncfs(w);
	return 0;
}
