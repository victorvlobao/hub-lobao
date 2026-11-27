#!/usr/bin/env python3
"""Cofre do Hub: criptografa o app (AES-256-GCM, chave derivada da senha com PBKDF2-SHA256).

  HUB_SENHA='...' python tools/cofre.py fechar app.html hub.enc
  HUB_SENHA='...' python tools/cofre.py abrir  hub.enc app.html

O app.html (código aberto) NÃO deve ser commitado; só o hub.enc.
Ao fechar de novo, o sal do hub.enc existente é reaproveitado, para quem marcou
"manter conectado" continuar entrando sem digitar a senha após cada atualização.
"""
import base64, gzip, json, os, sys
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ITER = 310000
b64 = lambda b: base64.b64encode(b).decode()


def chave(senha, sal, it):
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sal, iterations=it).derive(senha.encode('utf-8'))


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in ('fechar', 'abrir'):
        sys.exit(__doc__)
    senha = os.environ.get('HUB_SENHA')
    if not senha:
        sys.exit('Defina a senha na variável HUB_SENHA.')
    modo, ent, sai = sys.argv[1:]
    if modo == 'fechar':
        sal, it = os.urandom(16), ITER
        if os.path.exists(sai):
            try:
                ant = json.load(open(sai))
                sal, it = base64.b64decode(ant['sal']), ant['iter']
            except Exception:
                pass
        iv = os.urandom(12)
        ct = AESGCM(chave(senha, sal, it)).encrypt(iv, gzip.compress(open(ent, 'rb').read(), 9), None)
        json.dump({'v': 1, 'iter': it, 'sal': b64(sal), 'iv': b64(iv), 'dados': b64(ct)}, open(sai, 'w'))
        print(f'{sai}: {os.path.getsize(sai) // 1024} KB')
    else:
        j = json.load(open(ent))
        pt = AESGCM(chave(senha, base64.b64decode(j['sal']), j['iter'])).decrypt(base64.b64decode(j['iv']), base64.b64decode(j['dados']), None)
        open(sai, 'wb').write(gzip.decompress(pt))
        print(f'{sai}: aberto')


if __name__ == '__main__':
    main()
