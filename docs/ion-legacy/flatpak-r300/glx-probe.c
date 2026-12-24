/* SPDX-License-Identifier: GPL-2.0-only */
#include <stdio.h>
#include <X11/Xlib.h>
#include <GL/glx.h>

int main(void)
{
    Display *d = XOpenDisplay(NULL);
    if (!d) { fprintf(stderr, "Cannot open display\n"); return 1; }
    int screen = DefaultScreen(d), op, event, err;
    printf("DRI2=%d DRI3=%d\n", XQueryExtension(d, "DRI2", &op, &event, &err),
           XQueryExtension(d, "DRI3", &op, &event, &err));
    int attrs[] = { GLX_RGBA, GLX_RED_SIZE, 1, GLX_GREEN_SIZE, 1, GLX_BLUE_SIZE, 1, None };
    XVisualInfo *v = glXChooseVisual(d, screen, attrs);
    if (!v) { fprintf(stderr, "No GLX visual\n"); XCloseDisplay(d); return 1; }
    Colormap cm = XCreateColormap(d, RootWindow(d, screen), v->visual, AllocNone);
    XSetWindowAttributes wa = { .colormap = cm, .border_pixel = 0 };
    Window w = XCreateWindow(d, RootWindow(d, screen), 0, 0, 64, 64, 0,
                            v->depth, InputOutput, v->visual, CWColormap | CWBorderPixel, &wa);
    GLXContext c = glXCreateContext(d, v, NULL, True);
    int rc = 1;
    if (c && glXMakeCurrent(d, w, c)) {
        printf("Direct rendering: %s\n", glXIsDirect(d, c) ? "yes" : "no");
        printf("GL_VENDOR=%s\nGL_RENDERER=%s\nGL_VERSION=%s\n",
               glGetString(GL_VENDOR), glGetString(GL_RENDERER), glGetString(GL_VERSION));
        glClearColor(0, 0, 0, 1);
        glClear(GL_COLOR_BUFFER_BIT);
        glFinish();
        printf("GL_ERROR=0x%x\n", glGetError());
        rc = 0;
        glXMakeCurrent(d, None, NULL);
    } else {
        fprintf(stderr, "GLX context creation failed\n");
    }
    if (c) glXDestroyContext(d, c);
    XDestroyWindow(d, w);
    XFreeColormap(d, cm);
    XFree(v);
    XCloseDisplay(d);
    return rc;
}
