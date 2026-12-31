// SPDX-License-Identifier: MIT
#include <stdio.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (argc > 2 || (argc == 2 && !strcmp(argv[1], "--help"))) {
        puts("Usage: plasma-mediacenter-setup [layout.js]\n"
             "Add Media Center and the system tray to the current activity's desktops.");
        return argc > 2 ? 2 : 0;
    }
    const char *path = argc == 2 ? argv[1] :
        "/usr/share/plasma-mediacenter/scripts/plasma-mediacenter-layout.js";
    FILE *file = fopen(path, "r");
    if (!file) {
        perror(path);
        return 1;
    }
    // Keep the script within Linux's single-argument size limit.
    char script[131072];
    size_t size = fread(script, 1, sizeof script, file);
    int failed = ferror(file);
    fclose(file);
    if (failed || !size || size == sizeof script || memchr(script, 0, size)) {
        fprintf(stderr, "Cannot read valid layout text from %s\n", path);
        return 1;
    }
    script[size] = 0;
    execl("/usr/bin/busctl", "busctl", "--user", "call", "org.kde.plasmashell",
          "/PlasmaShell", "org.kde.PlasmaShell", "evaluateScript", "s", script, (char *)NULL);
    perror("busctl");
    return 1;
}
