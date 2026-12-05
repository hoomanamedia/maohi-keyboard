/*
 * Lanceur de « Installer Maohi ».
 *
 * macOS ne notarise correctement une application que si son exécutable principal est un
 * vrai programme (Mach-O) signé avec le « hardened runtime ». Ce petit programme joue ce rôle :
 * il exécute simplement Contents/Resources/installer-maohi.sh avec /bin/bash.
 * Le script, scellé dans la signature de l'application, ne peut pas être modifié sans
 * invalider celle-ci.
 *
 * Compilation (universel Intel + Apple Silicon) :
 *   clang -Os -arch arm64 -arch x86_64 -mmacosx-version-min=10.13 -o installer-maohi lanceur.c
 */
#include <limits.h>
#include <mach-o/dyld.h>
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(void) {
    char exe[PATH_MAX], real[PATH_MAX], script[PATH_MAX];
    uint32_t size = sizeof(exe);
    if (_NSGetExecutablePath(exe, &size) != 0 || realpath(exe, real) == NULL) {
        fprintf(stderr, "Installer Maohi : chemin de l'application introuvable\n");
        return 1;
    }
    /* .../Installer Maohi.app/Contents/MacOS/installer-maohi -> .../Contents/Resources/installer-maohi.sh */
    char *slash = strrchr(real, '/');
    if (slash == NULL) return 1;
    *slash = '\0';
    if (snprintf(script, sizeof(script), "%s/../Resources/installer-maohi.sh", real) >= (int)sizeof(script))
        return 1;
    char *const args[] = { "/bin/bash", script, NULL };
    execv("/bin/bash", args);
    perror("Installer Maohi : execv");
    return 1;
}
