// Enregistre, active et sélectionne le clavier Maohi sans fermer la session (API Text Input Sources).
//
//   osascript -l JavaScript activer.js enable  <ID> <fichier.keylayout> [<fichier.keylayout> …]
//   osascript -l JavaScript activer.js disable <ID> [<ID> …]
//
// Résultat écrit sur la sortie :
//   OK          enregistré, activé et sélectionné (vérifié dans la liste des sources actives)
//   REGISTERED  enregistré : il apparaît dans Réglages Système, mais macOS a refusé l'activation automatique
//   FAIL: …     échec ; l'installateur affiche les étapes manuelles
//
// Notes vérifiées sous macOS 27 :
//   - les sources se passent telles quelles aux fonctions TIS (ObjC.castObjectToRef est refusé) ;
//   - les clés de propriété sont des chaînes (« TISPropertyInputSourceID ») ;
//   - l'état « activé » se vérifie avec la liste des sources actives (includeAllInstalled = false),
//     car la lecture du booléen TISPropertyInputSourceIsEnabled ne passe pas le pont JavaScript.
ObjC.import('Foundation');
ObjC.import('Carbon');

function sources(includeAllInstalled) {
    var arr = ObjC.castRefToObject($.TISCreateInputSourceList(null, includeAllInstalled));
    var list = [];
    for (var i = 0; i < arr.count; i++) list.push(arr.objectAtIndex(i));
    return list;
}

function idOf(src) {
    return ObjC.castRefToObject($.TISGetInputSourceProperty(src, $('TISPropertyInputSourceID'))).js;
}

function find(id, includeAllInstalled) {
    var list = sources(includeAllInstalled);
    for (var i = 0; i < list.length; i++) if (idOf(list[i]) === id) return list[i];
    return null;
}

function waitFor(id, includeAllInstalled, tries) {
    for (var t = 0; t < tries; t++) {
        var s = find(id, includeAllInstalled);
        if (s) return s;
        $.NSThread.sleepForTimeInterval(0.25);
    }
    return null;
}

function run(argv) {
    var mode = argv[0];
    try {
        if (mode === 'enable') {
            var id = argv[1];
            for (var j = 2; j < argv.length; j++) $.TISRegisterInputSource($.NSURL.fileURLWithPath(argv[j]));
            var src = waitFor(id, true, 20);
            if (!src) return 'FAIL: source introuvable après enregistrement';
            $.TISEnableInputSource(src);
            if (!waitFor(id, false, 8)) return 'REGISTERED';
            $.TISSelectInputSource(src);
            return 'OK';
        }
        if (mode === 'disable') {
            for (var k = 1; k < argv.length; k++) {
                var s = find(argv[k], false);
                if (s) $.TISDisableInputSource(s);
            }
            return 'OK';
        }
        return 'FAIL: mode inconnu';
    } catch (e) {
        return 'FAIL: ' + e;
    }
}
