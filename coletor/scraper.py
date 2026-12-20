import json
from datetime import datetime
from pathlib import Path
import requests

BASE_URL = "https://sapl.vilhena.ro.leg.br/api"
CAMINHO_SAIDA = Path("dados/vereadores.json")
HEADERS = {"User-Agent": "Mozilla/5.0"}


def get_paginado(url, max_paginas=5):
    resultados = []
    pagina_url = url
    contador = 0
    while pagina_url and contador < max_paginas:
        resp = requests.get(pagina_url, headers=HEADERS, timeout=25)
        resp.raise_for_status()
        dados = resp.json()
        if isinstance(dados, list):
            return dados
        resultados.extend(dados.get("results", []))
        pagina_url = (
            dados.get("pagination", {}).get("links", {}).get("next")
            or dados.get("next")
        )
        contador += 1
    return resultados


def buscar_parlamentares():
    try:
        lista = get_paginado(
            f"{BASE_URL}/parlamentares/parlamentar/?page_size=100",
            max_paginas=3
        )
        # Filtra em Python apenas quem está ativo (caso o campo exista)
        ativos = [p for p in lista if p.get("ativo") is not False]
        return ativos if ativos else lista
    except Exception as e:
        print(f"Erro ao buscar parlamentares: {e}")
        return []


def mapear_autores():
    """No SAPL, projetos ficam vinculados a um 'autor_id' diferente do 'parlamentar_id'."""
    mapa_por_nome = {}
    try:
        autores = get_paginado(
            f"{BASE_URL}/base/autor/?page_size=100",
            max_paginas=10
        )
        for a in autores:
            nome = (a.get("nome") or "").strip().lower()
            if nome:
                mapa_por_nome[nome] = a.get("id")
    except Exception as e:
        print(f"Aviso ao mapear autores: {e}")
    return mapa_por_nome


def calcular_presencas(max_sessoes=30):
    """Calcula a percentagem de presença nas sessões plenárias mais recentes."""
    contagem = {}
    total_sessoes = 0
    try:
        sessoes = get_paginado(
            f"{BASE_URL}/sessao/sessaoplenaria/?ordering=-data_inicio&page_size={max_sessoes}",
            max_paginas=1
        )
        for s in sessoes:
            sid = s.get("id")
            if not sid:
                continue
            try:
                resp = requests.get(
                    f"{BASE_URL}/sessao/sessaoplenariapresenca/?sessao_plenaria={sid}&page_size=100",
                    headers=HEADERS,
                    timeout=20
                )
                if resp.status_code != 200:
                    continue
                dados = resp.json()
                registros = dados.get("results", dados if isinstance(dados, list) else [])
                if not registros:
                    continue
                total_sessoes += 1
                presentes_na_sessao = set()
                for r in registros:
                    pid = r.get("parlamentar")
                    if isinstance(pid, dict):
                        pid = pid.get("id")
                    if pid is not None:
                        presentes_na_sessao.add(pid)
                for pid in presentes_na_sessao:
                    contagem[pid] = contagem.get(pid, 0) + 1
            except Exception:
                continue
    except Exception as e:
        print(f"Aviso ao calcular presenças: {e}")
    return contagem, total_sessoes


def buscar_projetos_do_autor(autor_id, limite_ultimos=5):
    if not autor_id:
        return 0, []
    try:
        url = (
            f"{BASE_URL}/materia/materialegislativa/"
            f"?autores={autor_id}&ordering=-data_apresentacao&page_size=20"
        )
        resp = requests.get(url, headers=HEADERS, timeout=25)
        resp.raise_for_status()
        dados = resp.json()

        total = (
            dados.get("pagination", {}).get("total_entries")
            or dados.get("count")
            or 0
        )
        itens = dados.get("results", [])

        ultimos = []
        for m in itens[:limite_ultimos]:
            mid = m.get("id")
            titulo = (m.get("__str__") or f"Matéria #{mid}").strip()
            ementa = (m.get("ementa") or "").strip()
            data_ap = m.get("data_apresentacao") or ""
            ultimos.append({
                "titulo": f"{titulo} ({data_ap})" if data_ap else titulo,
                "ementa": ementa,
                "link": (
                    f"https://sapl.vilhena.ro.leg.br/materia/{mid}"
                    if mid else "https://sapl.vilhena.ro.leg.br/"
                )
            })
        return total, ultimos
    except Exception as e:
        print(f"   Erro ao buscar matérias do autor {autor_id}: {e}")
        return 0, []


def main():
    print("Buscando vereadores no SAPL de Vilhena...")
    parlamentares = buscar_parlamentares()
    mapa_autores = mapear_autores()

    print("Calculando presença nas sessões plenárias recentes...")
    contagem_presenca, total_sessoes = calcular_presencas(max_sessoes=30)
    print(f" • Sessões analisadas com lista de presença: {total_sessoes}")

    vereadores = []
    for p in parlamentares:
        pid = p.get("id")
        nome = (p.get("nome_parlamentar") or p.get("nome_completo") or "").strip()
        if not nome:
            continue

        partido = p.get("partido") or "N/I"
        if isinstance(partido, dict):
            partido = partido.get("sigla") or partido.get("nome") or "N/I"

        foto = p.get("fotografia") or ""
        autor_id = (
            mapa_autores.get(nome.lower())
            or mapa_autores.get((p.get("nome_completo") or "").strip().lower())
        )

        if total_sessoes > 0:
            pct = round((contagem_presenca.get(pid, 0) / total_sessoes) * 100)
            presenca_str = f"{pct}%"
        else:
            presenca_str = "N/D"

        print(f" • {nome} (autor_id={autor_id} | presença={presenca_str})...")
        total_projetos, ultimos_projetos = buscar_projetos_do_autor(autor_id)

        vereadores.append({
            "id": pid,
            "nome": nome,
            "partido": partido,
            "foto": foto,
            "total_projetos": total_projetos,
            "presenca": presenca_str,
            "link_sapl": f"https://sapl.vilhena.ro.leg.br/parlamentar/{pid}",
            "ultimos_projetos": ultimos_projetos
        })

    saida = {
        "ultima_atualizacao": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "vereadores": vereadores
    }

    CAMINHO_SAIDA.parent.mkdir(parents=True, exist_ok=True)
    with open(CAMINHO_SAIDA, "w", encoding="utf-8") as f:
        json.dump(saida, f, ensure_ascii=False, indent=4)

    print(f"Concluído! {len(vereadores)} vereadores salvos em {CAMINHO_SAIDA}.")


if __name__ == "__main__":
    main()