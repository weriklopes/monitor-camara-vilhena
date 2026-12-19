import requests
from datetime import datetime
from pathlib import Path

ANO = datetime.now().year
MES = datetime.now().month

URL_SERVIDORES = (
    f"https://vilhena.oxy.elotech.com.br/portaltransparencia-api/api/servidores/report"
    f"?&entidade=14&exercicio={ANO}&mesCompetencia={MES}"
    f"&estagioVigente=true&admissaoExcepcional=false&exportType=csv"
)

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

print(f"🌐 Baixando CSV de servidores ({MES:02d}/{ANO})...")
resp = requests.get(URL_SERVIDORES, headers=headers, timeout=30)
resp.raise_for_status()

caminho = Path("dados/servidores.csv")
caminho.parent.mkdir(parents=True, exist_ok=True)
with open(caminho, "wb") as f:
    f.write(resp.content)

print("✅ Salvo em dados/servidores.csv\n")

for enc in ("utf-8-sig", "latin-1"):
    try:
        with open(caminho, "r", encoding=enc) as f:
            print(f"--- Lendo com encoding={enc} ---")
            for i in range(15):
                linha = f.readline()
                if not linha:
                    break
                print(f"Linha {i+1}: {linha.strip()}")
            break
    except UnicodeDecodeError:
        continue