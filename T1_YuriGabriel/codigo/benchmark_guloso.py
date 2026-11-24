#!/usr/bin/env python3

import csv
import subprocess
import sys
from pathlib import Path
from statistics import mean, median

# Caminho para o executável do programa C.
EXECUTAVEL = Path("./atsp_guloso.exe")

# Pasta onde estão as instâncias .atsp.
PASTA_INSTANCIAS = Path("C:\\UTFPR\\9º Período\\Projeto de Algoritmos\\projeto\\atsp")

# Arquivo CSV que será gerado.
ARQUIVO_SAIDA = Path("benchmark_guloso.csv")

REPETICOES = 1

# DICIONÁRIO DE ÓTIMOS CONHECIDOS DAS INSTÂNCIAS ATSP DA TSPLIB95
# Fonte: Manual TSPLIB95, Tabela 2.

OTIMOS = {
    "br17": 39,
    "ft53": 6905,
    "ft70": 38673,
    "ftv33": 1286,
    "ftv35": 1473,
    "ftv38": 1530,
    "ftv44": 1613,
    "ftv47": 1776,
    "ftv55": 1608,
    "ftv64": 1839,
    "ftv70": 1950,
    "ftv90": 1579,
    "ftv100": 1788,
    "ftv110": 1958,
    "ftv120": 2166,
    "ftv130": 2307,
    "ftv140": 2420,
    "ftv150": 2611,
    "ftv160": 2683,
    "ftv170": 2755,
    "kro124p": 36230,
    "p43": 5620,
    "rbg323": 1326,
    "rbg358": 1163,
    "rbg403": 2465,
    "rbg443": 2720,
    "ry48p": 14422,
}

def executar_instancia(arquivo: Path):
    """Executa o programa C uma vez e retorna os dados."""
    try:
        resultado = subprocess.run(
            [str(EXECUTAVEL), str(arquivo)],
            capture_output=True,
            text=True,
            check=False
        )
    except OSError as erro:
        raise RuntimeError(
            f"Não foi possível executar {EXECUTAVEL}: {erro}"
        ) from erro

    if resultado.returncode != 0:
        raise RuntimeError(
            f"Erro ao executar {arquivo}:\n"
            f"{resultado.stderr.strip()}"
        )

    linha = resultado.stdout.strip()
    partes = linha.split(",")

    if len(partes) != 4:
        raise RuntimeError(
            f"Saída inesperada para {arquivo}:\n{linha}"
        )

    nome = partes[0]
    n = int(partes[1])
    custo = int(partes[2])
    tempo_s = float(partes[3]) 

    return nome, n, custo, tempo_s

def calcular_gap(custo_guloso: int, otimo: int) -> float:
    """Calcula o desvio percentual em relação ao ótimo."""
    return (((custo_guloso - otimo) / otimo) * 100.0)

def benchmark_instancia(arquivo: Path):
    """Executa uma instância várias vezes."""
    tempos = []
    nome = None
    n = None
    custo = None

    for _ in range(REPETICOES):
        nome, n, custo, tempo_s = executar_instancia(arquivo)
        tempos.append(tempo_s)

    chave = arquivo.stem.lower()
    otimo = OTIMOS.get(chave)

    if otimo is not None:
        gap = calcular_gap(custo, otimo)
    else:
        gap = None

    return {
        "Instancia": chave,
        "N": n,
        "Melhor solucao conhecida": otimo if otimo else "N/A",
        "Solucao obtida pelo metodo guloso": custo,
        "Gap percentual (%)": f"{gap:.2f}" if gap is not None else "N/A",
        "Tempo de execucao (s)": f"{min(tempos):.9f}", # só mostrar esse
        "_medio": f"{mean(tempos):.9f}",
        "_mediano": f"{median(tempos):.9f}"
    }

def main():
    if not EXECUTAVEL.exists():
        print(f"Erro: executável não encontrado: {EXECUTAVEL}", file=sys.stderr)
        return 1

    if not PASTA_INSTANCIAS.exists():
        print(f"Erro: pasta não encontrada: {PASTA_INSTANCIAS}", file=sys.stderr)
        return 1

    arquivos = sorted(PASTA_INSTANCIAS.glob("*.atsp"))

    if not arquivos:
        print(f"Nenhuma instância .atsp encontrada em {PASTA_INSTANCIAS}", file=sys.stderr)
        return 1

    print(f"{len(arquivos)} instância(s) encontrada(s).")
    print(f"Repetições por instância: {REPETICOES}\n")

    resultados = []

    for indice, arquivo in enumerate(arquivos, start=1):
        print(f"[{indice:>2}/{len(arquivos)}] {arquivo.name}...", end=" ", flush=True)

        try:
            resultado = benchmark_instancia(arquivo)
            resultados.append(resultado)
            
            gap_str = f"{resultado['Gap percentual (%)']}%" if resultado['Gap percentual (%)'] != "N/A" else "N/A"
            
            print(f"custo={resultado['Solucao obtida pelo metodo guloso']} | "
                  f"ótimo={resultado['Melhor solucao conhecida']} | "
                  f"gap={gap_str} | "
                  f"mínimo={resultado['Tempo de execucao (s)']} s | "
                  f"médio={resultado['_medio']} s | "
                  f"mediana={resultado['_mediano']} s")

        except (RuntimeError, ValueError) as erro:
            print("ERRO")
            print(f"    {erro}")

    campos = [
        "Instancia",
        "N",
        "Melhor solucao conhecida",
        "Solucao obtida pelo metodo guloso",
        "Gap percentual (%)",
        "Tempo de execucao (s)"
    ]

    with ARQUIVO_SAIDA.open("w", newline="", encoding="utf-8") as arquivo_csv:
        escritor = csv.DictWriter(arquivo_csv, fieldnames=campos, extrasaction='ignore')
        escritor.writeheader()
        escritor.writerows(resultados)

    print(f"\nBenchmark concluído. Resultados salvos em: {ARQUIVO_SAIDA}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())