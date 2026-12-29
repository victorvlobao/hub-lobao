#!/usr/bin/env python3
"""Cofre do Hub (v2): app criptografado com uma chave de conteúdo, embrulhada por usuário.

  HUB_USUARIOS='{"usuario":"senha", ...}' python tools/cofre.py fechar app.html hub.enc
  HUB_USUARIOS='{"usuario":"senha"}'      python tools/cofre.py abrir  hub.enc app.html

- O app é criptografado com AES-256-GCM usando uma chave de conteúdo K (aleatória).
- Para cada usuário, K é embrulhada com uma chave derivada da senha dele (PBKDF2-SHA256).
- As senhas nunca ficam no repositório; só as chaves embrulhadas.
- Ao fechar de novo, K e o sal de cada usuário são reaproveitados (quem marcou
  "manter conectado" continua entrando depois das atualizações).
- Para remover um usuário, rode "fechar" sem ele em HUB_USUARIOS e com --remover-ausentes.
"""
import base64, gzip, json, os, sys
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

ITER = 310000
b64 = lambda b: base64.b64encode(b).decode()
unb64 = base64.b64decode
NOMES = {'victor.lobao': 'Victor Lobão', 'rafael.dorfler': 'Rafael Dorfler', 'joao.vmedeiros': 'João Medeiros', 'fabricio.londe': 'Fabrício Londe', 'ester.prado': 'Ester Prado'}


def derivar(senha, sal, it):
    return PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=sal, iterations=it).derive(senha.encode('utf-8'))


def abrir_k(cofre, usuarios):
    for u, s in usuarios.items():
        e = cofre.get('usuarios', {}).get(u)
        if e:
            try:
                return AESGCM(derivar(s, unb64(e['sal']), cofre['iter'])).decrypt(unb64(e['iv']), unb64(e['k']), None)
            except Exception:
                pass
    return None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 3 or args[0] not in ('fechar', 'abrir'):
        sys.exit(__doc__)
    try:
        usuarios = json.loads(os.environ['HUB_USUARIOS'])
    except Exception:
        sys.exit('Defina HUB_USUARIOS como JSON {"usuario":"senha"}.')
    modo, ent, sai = args
    if modo == 'fechar':
        ant = json.load(open(sai)) if os.path.exists(sai) else {}
        K = abrir_k(ant, usuarios) if ant.get('v') == 2 else None
        if K is None:
            K = os.urandom(32)
            ant = {}
        iv = os.urandom(12)
        dados = AESGCM(K).encrypt(iv, gzip.compress(open(ent, 'rb').read(), 9), None)
        us = {} if '--remover-ausentes' in sys.argv else {k: v for k, v in ant.get('usuarios', {}).items()}
        for u, s in usuarios.items():
            sal = unb64(ant['usuarios'][u]['sal']) if u in ant.get('usuarios', {}) else os.urandom(16)
            iv2 = os.urandom(12)
            us[u] = {'nome': NOMES.get(u, u), 'sal': b64(sal), 'iv': b64(iv2), 'k': b64(AESGCM(derivar(s, sal, ITER)).encrypt(iv2, K, None))}
        json.dump({'v': 2, 'iter': ITER, 'iv': b64(iv), 'dados': b64(dados), 'usuarios': us}, open(sai, 'w'))
        print(f'{sai}: {os.path.getsize(sai) // 1024} KB · usuários: {", ".join(sorted(us))}')
    else:
        c = json.load(open(ent))
        K = abrir_k(c, usuarios)
        if K is None:
            sys.exit('Usuário ou senha não conferem.')
        open(sai, 'wb').write(gzip.decompress(AESGCM(K).decrypt(unb64(c['iv']), unb64(c['dados']), None)))
        print(f'{sai}: aberto')


if __name__ == '__main__':
    main()
