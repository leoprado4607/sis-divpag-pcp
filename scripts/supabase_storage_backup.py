#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Baixa todos os arquivos de um bucket do Supabase Storage (recursivo) para uma pasta.

Usado pela Action supabase-manter-ativo.yml no backup do painel-ea (bucket
"documentos"). Só a biblioteca padrão.

    SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=... \\
      python scripts/supabase_storage_backup.py <bucket> <destino>
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request


def req(metodo, caminho, corpo=None):
    url = os.environ["SUPABASE_URL"].rstrip("/")
    key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    h = {"Authorization": "Bearer " + key, "apikey": key}
    if corpo is not None:
        h["Content-Type"] = "application/json"
        corpo = json.dumps(corpo).encode()
    r = urllib.request.Request(url + caminho, data=corpo, method=metodo, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        sys.exit("ERRO %s %s: HTTP %s %s" % (metodo, caminho, e.code, e.read()[:200]))


def listar(bucket, prefixo=""):
    off = 0
    while True:
        itens = json.loads(req("POST", "/storage/v1/object/list/" + bucket, {
            "prefix": prefixo, "limit": 1000, "offset": off,
            "sortBy": {"column": "name", "order": "asc"}}))
        for it in itens:
            nome = (prefixo + "/" + it["name"]) if prefixo else it["name"]
            if it.get("id") is None:  # pasta
                yield from listar(bucket, nome)
            else:
                yield nome
        if len(itens) < 1000:
            return
        off += 1000


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    bucket, destino = sys.argv[1], sys.argv[2]
    n = total = 0
    for nome in listar(bucket):
        b = req("GET", "/storage/v1/object/%s/%s" % (bucket, urllib.parse.quote(nome)))
        alvo = os.path.join(destino, *nome.split("/"))
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        with open(alvo, "wb") as f:
            f.write(b)
        n += 1
        total += len(b)
    print("storage %s: %d arquivos, %d bytes" % (bucket, n, total))


if __name__ == "__main__":
    main()
