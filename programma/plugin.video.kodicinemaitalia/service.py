"""Porta d'ingresso della ricerca continua."""
import importlib
import sys

if __name__ == '__main__':
    while True:
        from resources.lib import sorveglia
        if not sorveglia.avvia():
            break
        # Il programma si è appena aggiornato: riparte con il codice nuovo senza chiudere Kodi.
        del sorveglia
        for modulo in [m for m in sys.modules if m == 'resources' or m.startswith('resources.')]:
            del sys.modules[modulo]
        importlib.invalidate_caches()
