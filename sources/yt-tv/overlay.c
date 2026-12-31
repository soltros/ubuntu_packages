// SPDX-License-Identifier: MIT
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/Xatom.h>
#include <X11/cursorfont.h>
#include <cairo/cairo-xlib.h>
#include <poll.h>
#include <strings.h>
#include <time.h>
#include <unistd.h>

enum { W = 304, H = 48, EDGE = 9, HIDE_MS = 2400 };
static Display *d;
static Window root, panel;
static Atom active, clients, state, fullscreen;
static cairo_surface_t *surface;

static long long now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (long long)t.tv_sec * 1000 + t.tv_nsec / 1000000;
}

// A browser window can disappear between querying the WM and reading its properties.
static int xerror(Display *display, XErrorEvent *e) {
    (void)display;
    if (e->error_code != BadWindow && e->error_code != BadDrawable) _exit(1);
    return 0;
}

static unsigned long *property(Window w, Atom key, Atom type, unsigned long *count) {
    Atom actual;
    int format;
    unsigned long left;
    unsigned char *data = NULL;
    *count = 0;
    if (XGetWindowProperty(d, w, key, 0, 4096, False, type, &actual, &format,
                           count, &left, &data) != Success || format != 32 || actual != type) {
        XFree(data);
        *count = 0;
        return NULL;
    }
    return (unsigned long *)data;
}

static int is_tv(Window w) {
    XClassHint hint = {0};
    if (!w || !XGetClassHint(d, w, &hint)) return 0;
    int ok = hint.res_class && !strcasecmp(hint.res_class, "yt-tv");
    XFree(hint.res_name);
    XFree(hint.res_class);
    return ok;
}

static int any_tv(void) {
    unsigned long n;
    Window *windows = property(root, clients, XA_WINDOW, &n);
    int found = 0;
    for (unsigned long i = 0; i < n && !found; i++) found = is_tv(windows[i]);
    XFree(windows);
    return found;
}

static Window current(void) {
    unsigned long n;
    Window *list = property(root, active, XA_WINDOW, &n);
    Window w = n ? list[0] : None;
    XFree(list);
    return w;
}

static int is_full(Window w) {
    unsigned long n;
    Atom *atoms = property(w, state, XA_ATOM, &n);
    int full = 0;
    for (unsigned long i = 0; i < n; i++) full |= atoms[i] == fullscreen;
    XFree(atoms);
    return full;
}

static void toggle(Window w) {
    XEvent ev = {0};
    ev.xclient.type = ClientMessage;
    ev.xclient.window = w;
    ev.xclient.message_type = state;
    ev.xclient.format = 32;
    ev.xclient.data.l[0] = 2; // _NET_WM_STATE_TOGGLE
    ev.xclient.data.l[1] = fullscreen;
    ev.xclient.data.l[3] = 1;
    XSendEvent(d, root, False, SubstructureRedirectMask | SubstructureNotifyMask, &ev);
}

static void draw(int full, int hover) {
    cairo_t *c = cairo_create(surface);
    cairo_set_source_rgb(c, .09, .08, .14);
    cairo_paint(c);
    cairo_set_source_rgb(c, hover ? 1 : .91, .27, .32);
    cairo_set_line_width(c, 2);
    cairo_rectangle(c, 1, 1, W-2, H-2);
    cairo_stroke(c);
    for (int i = 0; i < 4; i++) {
        int sx = (i & 1) ? 1 : -1, sy = (i & 2) ? 1 : -1;
        int x = 25 + sx*(full ? 4 : 10), y = 24 + sy*(full ? 4 : 10);
        int len = full ? 6 : -6;
        cairo_move_to(c, x+sx*len, y);
        cairo_line_to(c, x, y);
        cairo_line_to(c, x, y+sy*len);
    }
    cairo_stroke(c);
    cairo_select_font_face(c, "Sans", CAIRO_FONT_SLANT_NORMAL, CAIRO_FONT_WEIGHT_BOLD);
    cairo_set_font_size(c, 15);
    cairo_set_source_rgb(c, 1, 1, 1);
    cairo_move_to(c, 46, 30);
    cairo_show_text(c, full ? "Exit fullscreen" : "Go fullscreen");
    cairo_set_source_rgb(c, 1, .45, .48);
    cairo_set_font_size(c, 14);
    cairo_move_to(c, 181, 30);
    cairo_show_text(c, "SponsorBlock");
    cairo_move_to(c, 168, 10);
    cairo_line_to(c, 168, 38);
    cairo_stroke(c);
    cairo_destroy(c);
    cairo_surface_flush(surface);
}

static int clamp(int v, int max) { return v < 0 ? 0 : v > max ? max : v; }

int main(void) {
    d = XOpenDisplay(NULL);
    if (!d) return 0;
    XSetErrorHandler(xerror);
    root = DefaultRootWindow(d);
    int screen = DefaultScreen(d);
    active = XInternAtom(d, "_NET_ACTIVE_WINDOW", False);
    clients = XInternAtom(d, "_NET_CLIENT_LIST", False);
    state = XInternAtom(d, "_NET_WM_STATE", False);
    fullscreen = XInternAtom(d, "_NET_WM_STATE_FULLSCREEN", False);
    Atom owner = XInternAtom(d, "_SOLTROS_YT_TV_OVERLAY", False);
    XSetWindowAttributes attr = {.override_redirect=True, .event_mask=ExposureMask | ButtonPressMask,
        .cursor=XCreateFontCursor(d, XC_hand2)};
    panel = XCreateWindow(d, root, 0, 0, W, H, 0, CopyFromParent, InputOutput,
                          CopyFromParent, CWOverrideRedirect|CWEventMask|CWCursor, &attr);
    XStoreName(d, panel, "YT TV fullscreen control");
    XGrabServer(d);
    if (XGetSelectionOwner(d, owner) != None) { XCloseDisplay(d); return 0; }
    XSetSelectionOwner(d, owner, panel, CurrentTime);
    XUngrabServer(d);
    surface = cairo_xlib_surface_create(d, panel, DefaultVisual(d, screen), W, H);
    Window target = None;
    int px=0, py=0, lastx=-1, lasty=-1, visible=0, full=0, hover=0;
    long long until=0, cooldown=0, quit=now()+60000, scan=0;
    for (;;) {
        long long t = now();
        int repaint = 0;
        while (XPending(d)) {
            XEvent e;
            XNextEvent(d, &e);
            if (e.type == SelectionClear) goto done;
            if (e.type == Expose) repaint = 1;
            if (visible && e.type == ButtonPress && e.xbutton.button == Button1 &&
                current() == target && is_tv(target)) {
                if (e.xbutton.x < 168) toggle(target);
                else if (write(STDOUT_FILENO, "settings\n", 9) < 0) goto done;
                cooldown = t+600;
                until = 0;
            }
        }
        Window w = current();
        if (w != target) {
            target = is_tv(w) ? w : None;
            until = 0;
        }
        if (t >= scan) {
            if (target || any_tv()) quit = t+3000;
            scan = t+1000;
            if (t >= quit) break;
        }
        Window child, rr;
        XWindowAttributes a;
        int x,y,rx,ry;
        unsigned mask;
        int valid = target && XGetWindowAttributes(d,target,&a) && a.map_state == IsViewable &&
            a.width >= W && a.height >= H &&
            XQueryPointer(d,target,&rr,&child,&rx,&ry,&x,&y,&mask);
        if (valid) {
            int inside = x>=0 && x<a.width && y>=0 && y<a.height;
            int over = visible && rx>=px && rx<px+W && ry>=py && ry<py+H;
            int edge = x<EDGE || y<EDGE || x>=a.width-EDGE || y>=a.height-EDGE;
            if (t >= cooldown && inside && edge && !over && !(mask & Button1Mask) &&
                (rx!=lastx || ry!=lasty)) {
                if (!visible) {
                    px = rx-x + clamp(x-W/2, a.width-W);
                    py = ry-y + clamp(y-H/2, a.height-H);
                    XMoveWindow(d, panel, px, py);
                    XMapRaised(d,panel);
                    visible = repaint = 1;
                }
                until = t+HIDE_MS;
            }
            if (visible && t >= cooldown && over && (rx!=lastx || ry!=lasty)) until = t+HIDE_MS;
            lastx=rx; lasty=ry;
            if (visible) {
                int f = is_full(target);
                if (repaint || f!=full || over!=hover) draw(f,over);
                full=f; hover=over;
            }
        }
        if (visible && (!valid || t>=until)) {
            XUnmapWindow(d,panel);
            visible=0;
        }
        XFlush(d);
        struct pollfd fd = {ConnectionNumber(d), POLLIN, 0};
        poll(&fd,1,target ? 50 : 350);
    }
done:
    cairo_surface_destroy(surface);
    XCloseDisplay(d);
    return 0;
}
