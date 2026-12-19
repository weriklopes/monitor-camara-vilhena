import csv
import json
from datetime import datetime
from pathlib import Path
import requests

ANO_ATUAL = datetime.now().year
MES_ATUAL = datetime.now().month

URL_DIARIAS_CSV = (
    f"https://vilhena.oxy.elotech.com.br/portaltransparencia-api/api/diarias/report"
    f"?entidade=14&exercicio={ANO_ATUAL}"
    f"&dataInicial={ANO_ATUAL}-01-01&dataFinal={ANO_ATUAL}-12-31"
    f"&exportType=csv"
)

URL_SERVIDORES_CSV = (
    f"https://vilhena.oxy.elotech.com.br/portaltransparencia-api/api/servidores/report"
    f"?&entidade=14&exercicio={ANO_ATUAL}&mesCompetencia={MES_ATUAL}"
    f"&estagioVigente=true&admissaoExcepcional=false&exportType=csv"
)

CAMINHO_DIARIAS = Path("dados/diarias.csv")
CAMINHO_SERVIDORES = Path("dados/servidores.csv")
CAMINHO_JSON = Path("dados/gastos.json")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


def baixar_arquivo(url, destino, nome_desc):
    print(f"🌐 Baixando {nome_desc}...")
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        destino.parent.mkdir(parents=True, exist_ok=True)
        with open(destino, mode="wb") as f:
            f.write(resp.content)
        print(f"✅ {nome_desc} salvo em {destino}")
    except Exception as erro:
        print(f"⚠️ Erro ao baixar {nome_desc} ({erro}). Usando arquivo local se existir...")


def limpar_valor(texto):
    """Converte '11.400,0' ou 'R$ 1.234,56' em float."""
    if not texto:
        return 0.0
    limpo = (
        str(texto)
        .replace("R$", "")
        .replace(" ", "")
        .replace(".", "")
        .replace(",", ".")
        .strip()
    )
    try:
        return float(limpo)
    except ValueError:
        return 0.0


def ler_diarias():
    totais = {}
    detalhes = {}
    registos = 0
    if not CAMINHO_DIARIAS.exists():
        return totais, detalhes, registos

    for enc in ("utf-8-sig", "latin-1"):
        try:
            with open(CAMINHO_DIARIAS, mode="r", encoding=enc, newline="") as f:
                leitor = csv.reader(f, delimiter=";")
                for linha in leitor:
                    if len(linha) < 10 or not linha[0].strip().isdigit():
                        continue
                    nome = linha[2].strip().title()
                    if not nome:
                        continue

                    processo = linha[1].strip() if len(linha) > 1 else ""
                    objetivo = linha[3].strip() if len(linha) > 3 else ""
                    data_saida = linha[4].strip() if len(linha) > 4 else ""
                    data_retorno = linha[5].strip() if len(linha) > 5 else ""
                    destino = linha[6].strip() if len(linha) > 6 else ""
                    qtd_diarias = limpar_valor(linha[7]) if len(linha) > 7 else 0.0
                    valor_unit = limpar_valor(linha[8]) if len(linha) > 8 else 0.0
                    valor_total = limpar_valor(linha[9]) if len(linha) > 9 else 0.0
                    devolucao = limpar_valor(linha[10]) if len(linha) > 10 else 0.0

                    totais[nome] = totais.get(nome, 0.0) + valor_total
                    detalhes.setdefault(nome, []).append({
                        "processo": processo,
                        "data_saida": data_saida,
                        "data_retorno": data_retorno,
                        "destino": destino,
                        "quantidade": qtd_diarias,
                        "valor_unitario": round(valor_unit, 2),
                        "valor_total": round(valor_total, 2),
                        "devolucao": round(devolucao, 2),
                        "objetivo": objetivo[:300]
                    })
                    registos += 1
                break
        except UnicodeDecodeError:
            continue
    return totais, detalhes, registos


def ler_salarios():
    salarios = {}
    if not CAMINHO_SERVIDORES.exists():
        return salarios

    for enc in ("utf-8-sig", "latin-1"):
        try:
            with open(CAMINHO_SERVIDORES, mode="r", encoding=enc, newline="") as f:
                leitor = csv.reader(f, delimiter=";")
                for linha in leitor:
                    if len(linha) < 11:
                        continue
                    nome = linha[0].strip().title()
                    matricula = linha[1].strip()
                    if not nome or not matricula.isdigit():
                        continue

                    situacao = linha[2].strip() if len(linha) > 2 else ""
                    admissao = linha[3].strip() if len(linha) > 3 else ""
                    cargo = linha[5].strip() if len(linha) > 5 else ""
                    carga_horaria = linha[6].strip() if len(linha) > 6 else ""
                    categoria = linha[7].strip() if len(linha) > 7 else ""
                    regime = linha[8].strip() if len(linha) > 8 else ""
                    lotacao = linha[9].strip() if len(linha) > 9 else ""
                    valor_salario = limpar_valor(linha[10])

                    salarios[nome] = {
                        "matricula": matricula,
                        "situacao": situacao,
                        "admissao": admissao,
                        "cargo": cargo or categoria or "Não informado",
                        "carga_horaria": carga_horaria,
                        "categoria": categoria,
                        "regime": regime,
                        "lotacao": lotacao,
                        "salario_bruto": round(valor_salario, 2)
                    }
                break
        except UnicodeDecodeError:
            continue
    return salarios


def importar_tudo():
    baixar_arquivo(URL_DIARIAS_CSV, CAMINHO_DIARIAS, f"Diárias {ANO_ATUAL}")
    baixar_arquivo(URL_SERVIDORES_CSV, CAMINHO_SERVIDORES, f"Salários {MES_ATUAL:02d}/{ANO_ATUAL}")

    diarias, detalhes_diarias, qtd_diarias = ler_diarias()
    salarios = ler_salarios()

    existentes = {}
    if CAMINHO_JSON.exists():
        try:
            with open(CAMINHO_JSON, mode="r", encoding="utf-8") as f:
                antigo = json.load(f)
                for item in antigo.get("gastos", []):
                    chave = item.get("vereador", "").strip().lower()
                    if chave:
                        existentes[chave] = item
        except Exception:
            pass

    todos_nomes = set(diarias.keys()) | set(salarios.keys())
    lista_gastos = []

    for nome in sorted(
        todos_nomes,
        key=lambda n: (salarios.get(n, {}).get("salario_bruto", 0.0) + diarias.get(n, 0.0)),
        reverse=True
    ):
        info_sal = salarios.get(nome, {})
        ant = existentes.get(nome.lower(), {})
        lista_diarias = detalhes_diarias.get(nome, [])

        lista_gastos.append({
            "vereador": nome,
            "cargo": info_sal.get("cargo", ant.get("cargo", "Função não informada no CSV")),
            "lotacao": info_sal.get("lotacao", ""),
            "matricula": info_sal.get("matricula", ""),
            "situacao": info_sal.get("situacao", ""),
            "salario_bruto": round(info_sal.get("salario_bruto", ant.get("salario_bruto", 0.0)), 2),
            "salario_liquido": round(ant.get("salario_liquido", 0.0), 2),
            "diarias_ano": round(diarias.get(nome, 0.0), 2),
            "qtd_diarias": len(lista_diarias),
            "detalhes_diarias": lista_diarias,
            "gastos_gabinete": round(ant.get("gastos_gabinete", 0.0), 2),
            "mes_referencia": f"{MES_ATUAL:02d}/{ANO_ATUAL}",
            "link_oficial": ant.get("link_oficial", "https://vilhena.ro.leg.br/")
        })

    resultado = {
        "ultima_atualizacao": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "gastos": lista_gastos
    }

    with open(CAMINHO_JSON, mode="w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=4)

    print("✅ Importação concluída!")
    print(f"   • Registos de diárias: {qtd_diarias}")
    print(f"   • Servidores/Vereadores com cargo e salário: {len(salarios)}")
    print(f"   • Total de pessoas no JSON: {len(lista_gastos)}")
    print(f"   • Guardado em: {CAMINHO_JSON}")


if __name__ == "__main__":
    importar_tudo()