// SPDX-License-Identifier: MIT
#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static const char agent[] =
    "--user-agent=Mozilla/5.0 (SMART-TV; Linux; Tizen 9.0) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.6099.291 TV Safari/537.36";

int main(int argc, char **argv) {
    int windowed = argc == 2 && !strcmp(argv[1], "--windowed");
    if (argc > 1 && !windowed) {
        puts("Usage: yt-tv [--windowed]\nOpen YouTube for TV. Alt+F4 closes the app.");
        return argc == 2 && !strcmp(argv[1], "--help") ? 0 : 2;
    }
    const char *home = getenv("HOME");
    if (!home || *home != '/') {
        fputs("YT TV needs an absolute home directory.\n", stderr);
        return 1;
    }
    const char *display = getenv("DISPLAY");
    int x11 = display && *display;
    if (x11 && !access("/usr/lib/yt-tv/overlay", X_OK) && fork() == 0) {
        execl("/usr/lib/yt-tv/overlay", "yt-tv-overlay", (char *)NULL);
        _exit(1);
    }
    const char *browsers[] = {"google-chrome-stable", "google-chrome", "brave-browser",
                              "chromium-browser", "chromium", NULL};
    for (int i = 0; browsers[i]; ++i) {
        // Ubuntu's confined Chromium can only persist profiles inside its snap data.
        int snap = !strncmp(browsers[i], "chromium", 8) && !access("/snap/bin/chromium", X_OK);
        char *profile;
        if (asprintf(&profile, "--user-data-dir=%s/%s", home,
                     snap ? "snap/chromium/common/soltros-yt-tv" :
                     i == 2 ? ".config/soltros-yt-tv/brave" :
                     i >= 3 ? ".config/soltros-yt-tv/chromium" : ".config/soltros-yt-tv/chrome") < 0)
            return 1;
        execlp(browsers[i], browsers[i], profile, agent, "--no-first-run",
               "--no-default-browser-check", "--disable-background-mode",
               x11 ? "--ozone-platform=x11" : "--ozone-platform=auto",
               "--class=yt-tv", "--app=https://www.youtube.com/tv",
               windowed ? "--window-size=1280,720" : "--start-fullscreen", (char *)NULL);
        int reason = errno;
        free(profile);
        if (reason != ENOENT) {
            fprintf(stderr, "%s: %s\n", browsers[i], strerror(reason));
            return 1;
        }
    }
    fputs("Install Google Chrome, Brave or Chromium to run YT TV.\n", stderr);
    return 1;
}
