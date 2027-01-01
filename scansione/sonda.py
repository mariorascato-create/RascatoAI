# sonda provvisoria: tutti i film liberi
import json
import liberi, scansiona as s
print('ELENCO' + json.dumps(liberi.leggi(s.scarica, s.insieme, s.AGENTE), ensure_ascii=False, separators=(',', ':')))
