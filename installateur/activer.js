// Enregistre, active et sélectionne le clavier Maohi sans fermer la session (API Text Input Sources).
//
// Usage : osascript -l JavaScript activer.js enable  <ID> <chemin du .keylayout>
//         osascript -l JavaScript activer.js disable <ID> [<ID> …]
//         osascript -l JavaScript activer.js status  <ID>
//
// enable écrit :
//   OK         la disposition est activée (vérifié dans la liste des claviers actifs) et sélectionnée ;
//   REGISTERED macOS la connaît, mais il faut l'ajouter dans Réglages Système ;
//   FAIL: …    macOS ne la voit pas encore (il faudra peut-être fermer la session).
// Les objets sont passés tels quels aux fonctions TIS (ObjC.castObjectToRef échoue avec
// « Ref has incompatible type » sur les versions récentes de macOS).
ObjC.import('Foundation');
ObjC.import('Carbon');

var K_ID = 'TISPropertyInputSourceID';

function sources(includeAll) {
    var arr = ObjC.castRefToObject($.TISCreateInputSourceList(null, includeAll));
    var out = [];
    if (arr === undefined || arr === null || arr.isNil()) return out;
    for (var i = 0; i < arr.count; i++) out.push(arr.objectAtIndex(i));
    return out;
}

function idOf(src) {
    var r = $.TISGetInputSourceProperty(src, $(K_ID));
    var o = ObjC.castRefToObject(r);
    return (o === undefined || o === null || o.isNil()) ? null : ObjC.unwrap(o);
}

// Source dont l'identifiant est exactement `id` (jamais une autre), parmi les sources actives
// (includeAll = false) ou parmi toutes les sources installées (includeAll = true).
function find(id, includeAll) {
    var list = sources(includeAll);
    for (var i = 0; i < list.length; i++) if (idOf(list[i]) === id) return list[i];
    return null;
}

function waitFor(id, includeAll, tries) {
    for (var t = 0; t < tries; t++) {
        var s = find(id, includeAll);
        if (s) return s;
        $.NSThread.sleepForTimeInterval(0.25);
    }
    return null;
}

function run(argv) {
    var mode = argv[0];
    try {
        if (mode === 'enable') {
            var id = argv[1], path = argv[2];
            if (path) $.TISRegisterInputSource($.NSURL.fileURLWithPath(path));
            var src = waitFor(id, true, 20);            // l'enregistrement peut prendre un instant
            if (!src) return 'FAIL: source introuvable';
            if (!find(id, false)) $.TISEnableInputSource(src);
            var on = waitFor(id, false, 8);             // l'activation n'est pas toujours acceptée par macOS
            if (!on) return 'REGISTERED';
            $.TISSelectInputSource(on);
            return 'OK';
        }
        if (mode === 'disable') {
            for (var j = 1; j < argv.length; j++) {
                var s = find(argv[j], true);
                if (s) $.TISDisableInputSource(s);
            }
            return 'OK';
        }
        if (mode === 'status') {
            var known = !!find(argv[1], true), enabled = !!find(argv[1], false);
            return (known ? 'installée' : 'inconnue') + (enabled ? ', activée' : ', non activée');
        }
        return 'FAIL: mode inconnu';
    } catch (e) {
        return 'FAIL: ' + e;
    }
}
