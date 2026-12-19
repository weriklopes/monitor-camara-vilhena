import json
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
import requests

CAMINHO_VEREADORES = Path("dados/vereadores.json")
CAMINHO_SAIDA = Path("dados/noticias.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


def carregar_nomes_vereadores():
    if not CAMINHO_VEREADORES.exists():
        print(f"⚠️ Arquivo não encontrado: {CAMINHO_VEREADORES}")
        return []

    try:
        with open(CAMINHO_VEREADORES, mode="r", encoding="utf-8") as f:
            dados = json.load(f)
        lista = dados if isinstance(dados, list) else dados.get("vereadores", [])
        nomes = []
        for item in lista:
            nome = (item.get("nome") or "").strip()
            if nome:
                nomes.append(nome)
        return nomes
    except Exception as erro:
        print(f"⚠️ Erro ao ler vereadores.json: {erro}")
        return []


def formatar_data_rss(data_str):
    if not data_str:
        return "Data não informada"
    try:
        dt = parsedate_to_datetime(data_str)
        return dt.strftime("%d/%m/%Y %H:%M")
    except Exception:
        return data_str


def buscar_noticias_vereador(nome, limite=4):
    termo = f'"{nome}" Vilhena'
    query = urllib.parse.quote(termo)
    url = f"https://news.google.com/rss/search?q={query}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
    noticias = []

    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        resp.raise_for_status()
        raiz = ET.fromstring(resp.content)
        itens = raiz.findall("./channel/item")

        for item in itens[:limite]:
            titulo = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub_date = item.findtext("pubDate") or ""
            fonte_elem = item.find("source")
            fonte = fonte_elem.text.strip() if fonte_elem is not None and fonte_elem.text else "Google News"

            if titulo and link:
                noticias.append({
                    "titulo": titulo,
                    "link": link,
                    "data": formatar_data_rss(pub_date),
                    "fonte": fonte
                })
    except Exception as erro:
        print(f"   ⚠️ Falha ao buscar notícias de {nome}: {erro}")

    return noticias


def importar_noticias():
    nomes = carregar_nomes_vereadores()
    if not nomes:
        print("Nenhum vereador encontrado para pesquisar notícias.")
        return

    print(f"🌐 Buscando notícias recentes para {len(nomes)} vereador(es)...")
    resultado_por_vereador = []
    total_noticias = 0

    for nome in nomes:
        print(f"   • Pesquisando: {nome}...")
        itens = buscar_noticias_vereador(nome, limite=4)
        total_noticias += len(itens)
        resultado_por_vereador.append({
            "vereador": nome,
            "total": len(itens),
            "noticias": itens
        })

    saida = {
        "ultima_atualizacao": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "por_vereador": resultado_por_vereador
    }

    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    with open(CAMINHO_SAIDA, mode="w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, indent=4)

    print("✅ Busca de notícias concluída!")
    print(f"   • Vereadores verificados: {len(nomes)}")
    print(f"   • Total de notícias encontradas: {total_noticias}")
    print(f"   • Guardado em: {CAMINHO_SAIDA}")


if __name__ == "__main__":
    importar_noticias()