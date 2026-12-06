/*
 * Lanceur de l'application « Installer Maohi ».
 * macOS exige un vrai exécutable dans Contents/MacOS pour signer et notariser une application :
 * ce petit programme lance simplement le script Contents/Resources/installer-maohi.sh avec /bin/bash.
 *
 * Compilation (universelle Apple Silicon + Intel) :
 *   clang -arch arm64 -arch x86_64 -mmacosx-version-min=10.13 -O2 -o installer-maohi lanceur.c
 * (la partie Apple Silicon demande au minimum macOS 11 ; la partie Intel fonctionne dès macOS 10.13)
 */
#include <limits.h>
#include <mach-o/dyld.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(void) {
    char exe[PATH_MAX], real[PATH_MAX], script[PATH_MAX + 64];
    uint32_t size = sizeof(exe);
    if (_NSGetExecutablePath(exe, &size) != 0 || realpath(exe, real) == NULL) {
        fprintf(stderr, "installer-maohi : chemin de l'application introuvable\n");
        return 1;
    }
    char *slash = strrchr(real, '/');                 /* .../Contents/MacOS/installer-maohi */
    if (slash == NULL) return 1;
    *slash = '\0';                                    /* .../Contents/MacOS */
    snprintf(script, sizeof(script), "%s/../Resources/installer-maohi.sh", real);
    char *const args[] = {"/bin/bash", script, NULL};
    execv("/bin/bash", args);
    perror("installer-maohi : /bin/bash");
    return 1;
}
