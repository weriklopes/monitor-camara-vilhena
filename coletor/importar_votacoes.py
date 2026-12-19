import json
from datetime import datetime
from pathlib import Path
import requests

BASE_URL = "https://sapl.vilhena.ro.leg.br/api"
CAMINHO_JSON = Path("dados/votacoes.json")
ANO_ATUAL = datetime.now().year

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


def traduzir_voto(voto_api):
    v = str(voto_api or "").strip().lower()
    if v in ("sim", "a favor", "favoravel", "favorável"):
        return "A favor"
    if v in ("nao", "não", "contra", "contrario", "contrário"):
        return "Contra"
    if "absten" in v:
        return "Abstenção"
    if "ausen" in v:
        return "Ausente"
    return voto_api or "Ausente"


def buscar_mapa_parlamentares():
    mapa = {}
    url = f"{BASE_URL}/parlamentares/parlamentar/?page_size=200"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=20)
        if resp.status_code == 200:
            for p in resp.json().get("results", []):
                pid = p.get("id")
                nome = p.get("nome_parlamentar") or p.get("nome_completo") or "Parlamentar"
                if pid:
                    mapa[pid] = nome
    except Exception:
        pass
    return mapa


def importar_votacoes():
    print(f"🌐 Buscando votações mais recentes no SAPL de Vilhena ({ANO_ATUAL})...")
    mapa_parlamentares = buscar_mapa_parlamentares()
    votacoes_formatadas = []

    try:
        # Tenta ordenar pela data mais recente
        url = f"{BASE_URL}/sessao/registrovotacao/?ordering=-data_hora&page_size=15"
        resp = requests.get(url, headers=HEADERS, timeout=25)
        resp.raise_for_status()
        registros = resp.json().get("results", [])

        for reg in registros:
            reg_id = reg.get("id")
            materia_id = reg.get("materia")
            tipo_resultado = str(reg.get("tipo_resultado_votacao") or "")
            observacao = (reg.get("observacao") or "").strip()
            data_str = reg.get("data_hora") or ""
            data_formatada = data_str[:10] if data_str else "N/I"

            titulo = f"Votação #{reg_id}"
            resumo = observacao or "Votação registrada no SAPL da Câmara Municipal de Vilhena."
            link_oficial = "https://sapl.vilhena.ro.leg.br/"

            if materia_id:
                try:
                    rm = requests.get(f"{BASE_URL}/materia/materialegislativa/{materia_id}/", headers=HEADERS, timeout=15)
                    if rm.status_code == 200:
                        m = rm.json()
                        titulo = m.get("__str__") or f"Matéria #{materia_id}"
                        resumo = (m.get("ementa") or resumo).strip()
                        link_oficial = f"https://sapl.vilhena.ro.leg.br/materia/{materia_id}"
                except Exception:
                    pass

            votos_lista = []
            try:
                rv = requests.get(f"{BASE_URL}/sessao/votoparlamentar/?votacao={reg_id}&page_size=50", headers=HEADERS, timeout=15)
                if rv.status_code == 200:
                    for vp in rv.json().get("results", []):
                        pid = vp.get("parlamentar")
                        nome_v = mapa_parlamentares.get(pid, f"Parlamentar #{pid}")
                        votos_lista.append({
                            "vereador": nome_v,
                            "partido": "",
                            "voto": traduzir_voto(vp.get("voto"))
                        })
            except Exception:
                pass

            sim_total = reg.get("numero_votos_sim") or 0
            nao_total = reg.get("numero_votos_nao") or 0
            abs_total = reg.get("numero_abstencoes") or 0

            # Se não houver votos nominais individuais, adiciona o placar resumido no resumo
            if not votos_lista and (sim_total > 0 or nao_total > 0 or abs_total > 0):
                resumo = f"{resumo} (Placar registrado: {sim_total} Sim, {nao_total} Não, {abs_total} Abstenções)"

            status = "Registrada"
            if "aprov" in tipo_resultado.lower() or sim_total > nao_total:
                status = "Aprovado"
            elif "rejeit" in tipo_resultado.lower() or nao_total > sim_total:
                status = "Rejeitado"

            votacoes_formatadas.append({
                "id": reg_id,
                "titulo": titulo,
                "data": data_formatada,
                "status": status,
                "resumo": resumo[:400],
                "link_oficial": link_oficial,
                "votos": votos_lista
            })

    except Exception as erro:
        print(f"⚠️ Erro ao consultar API do SAPL ({erro}).")
        return

    resultado = {
        "ultima_atualizacao": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "votacoes": votacoes_formatadas
    }

    CAMINHO_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(CAMINHO_JSON, mode="w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=4)

    print("✅ Votações importadas com sucesso!")
    print(f"   • Total de votações salvas: {len(votacoes_formatadas)}")
    print(f"   • Guardado em: {CAMINHO_JSON}")


if __name__ == "__main__":
    importar_votacoes()