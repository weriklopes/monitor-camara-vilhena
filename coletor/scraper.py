import requests
import json
import os
from datetime import datetime

BASE_URL = "https://sapl.vilhena.ro.leg.br/api"
ANO_ATUAL = datetime.now().year

def buscar_partido_atual(parlamentar_id):
    """Procura a filiação partidária mais recente do vereador."""
    try:
        url = f"{BASE_URL}/parlamentares/filiacao/?parlamentar={parlamentar_id}&ordering=-data"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            resultados = resp.json().get("results", [])
            if resultados:
                partido_id = resultados[0].get("partido")
                if partido_id:
                    resp_partido = requests.get(f"{BASE_URL}/parlamentares/partido/{partido_id}/", timeout=10)
                    if resp_partido.status_code == 200:
                        dados_p = resp_partido.json()
                        return dados_p.get("sigla") or dados_p.get("nome") or "N/I"
    except Exception:
        pass
    return "N/I"

def buscar_materias_por_parlamentar(parlamentar_id):
    """Retorna o total de matérias e uma lista com as 5 mais recentes."""
    try:
        url_autor = f"{BASE_URL}/base/autor/?tipo__descricao=Parlamentar&object_id={parlamentar_id}"
        resp_autor = requests.get(url_autor, timeout=10)
        
        if resp_autor.status_code != 200:
            return 0, []
            
        resultados_autor = resp_autor.json().get("results", [])
        if not resultados_autor:
            url_autor_alt = f"{BASE_URL}/base/autor/?object_id={parlamentar_id}"
            resp_alt = requests.get(url_autor_alt, timeout=10)
            if resp_alt.status_code == 200:
                resultados_autor = resp_alt.json().get("results", [])
        
        if not resultados_autor:
            return 0, []

        autor_id = resultados_autor[0].get("id")

        # Busca as 5 matérias mais recentes (e aproveita o pagination.total_entries)
        url_materias = f"{BASE_URL}/materia/materialegislativa/?autores={autor_id}&ordering=-data_apresentacao&page_size=5"
        resp_materias = requests.get(url_materias, timeout=10)
        
        if resp_materias.status_code == 200:
            dados_mat = resp_materias.json()
            total = dados_mat.get("pagination", {}).get("total_entries", 0)
            ultimos = []
            for m in dados_mat.get("results", []):
                mat_id = m.get("id")
                ultimos.append({
                    "titulo": m.get("__str__") or f"Matéria {m.get('numero')}/{m.get('ano')}",
                    "data": m.get("data_apresentacao") or "",
                    "ementa": (m.get("ementa") or "Sem ementa registrada.").strip(),
                    "link": f"https://sapl.vilhena.ro.leg.br/materia/{mat_id}/"
                })
            return total, ultimos
            
    except Exception as e:
        print(f"   ⚠️ Erro ao buscar matérias do parlamentar {parlamentar_id}: {e}")
    
    return 0

def contar_total_sessoes_ano(ano):
    """Retorna o total de sessões plenárias registradas no ano."""
    try:
        url = f"{BASE_URL}/sessao/sessaoplenaria/?data_inicio__year={ano}&page_size=1"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            return resp.json().get("pagination", {}).get("total_entries", 0)
    except Exception:
        pass
    return 0

def calcular_presenca(parlamentar_id, total_sessoes, ano):
    """Calcula a porcentagem de presença do vereador nas sessões do ano."""
    if total_sessoes == 0:
        return "Sem sessões"
    try:
        url = f"{BASE_URL}/sessao/sessaoplenariapresenca/?parlamentar={parlamentar_id}&sessao_plenaria__data_inicio__year={ano}&page_size=1"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            presencas = resp.json().get("pagination", {}).get("total_entries", 0)
            presencas_exibidas = min(presencas, total_sessoes)
            pct = round((presencas_exibidas / total_sessoes) * 100)
            return f"{pct}% ({presencas_exibidas}/{total_sessoes})"
    except Exception:
        pass
    return "N/D"

def buscar_parlamentares():
    print(f"🔄 Buscando vereadores em exercício e sessões de {ANO_ATUAL}...")
    total_sessoes = contar_total_sessoes_ano(ANO_ATUAL)
    print(f"📅 Total de sessões plenárias encontradas em {ANO_ATUAL}: {total_sessoes}")

    try:
        resposta = requests.get(f"{BASE_URL}/parlamentares/parlamentar/?ativo=True", timeout=10)
        if resposta.status_code != 200:
            print(f"⚠️ API retornou status {resposta.status_code}.")
            return None

        dados_api = resposta.json()
        lista_vereadores = []
        resultados = dados_api.get("results", [])
        total = len(resultados)

        for idx, p in enumerate(resultados, start=1):
            p_id = p.get("id")
            nome = p.get("nome_parlamentar") or p.get("nome_completo")
            print(f"   [{idx}/{total}] Coletando dados completos de {nome}...")

            partido = buscar_partido_atual(p_id)
            total_projetos, ultimos_projetos = buscar_materias_por_parlamentar(p_id)
            presenca = calcular_presenca(p_id, total_sessoes, ANO_ATUAL)

            lista_vereadores.append({
             "id": p_id,
             "nome": nome,
             "partido": partido,
             "foto": p.get("fotografia") or "https://via.placeholder.com/150?text=Foto",
             "ativo": p.get("ativo", True),
             "link_oficial": f"https://sapl.vilhena.ro.leg.br/parlamentar/{p_id}/",
             "projetos_apresentados": total_projetos,
             "ultimos_projetos": ultimos_projetos,
             "presenca_sessoes": presenca
         })

        lista_vereadores.sort(key=lambda v: v["projetos_apresentados"], reverse=True)
        return lista_vereadores

    except Exception as e:
        print(f"⚠️ Não foi possível conectar à API ({e}).")
        return None

def salvar_dados(vereadores):
    os.makedirs("dados", exist_ok=True)
    
    payload = {
        "ultima_atualizacao": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "fonte": "Câmara Municipal de Vilhena - SAPL / Portal da Transparência",
        "vereadores": vereadores
    }
    
    with open("dados/vereadores.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=4)
    
    print("✅ Arquivo dados/vereadores.json atualizado com partidos, projetos e presenças reais!")

if __name__ == "__main__":
    vereadores = buscar_parlamentares()
    if vereadores:
        salvar_dados(vereadores)
    else:
        print("❌ Nenhum dado foi atualizado.")