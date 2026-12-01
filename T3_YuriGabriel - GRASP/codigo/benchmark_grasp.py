#!/usr/bin/env python3

import csv
import subprocess
from pathlib import Path
from statistics import mean, stdev


# ============================================================
# CONFIGURACAO
# ============================================================

PASTA_CODIGO = Path(__file__).resolve().parent
PASTA_PROJETO = PASTA_CODIGO.parent

EXECUTAVEL = PASTA_CODIGO / "atsp_grasp.exe"
PASTA_INSTANCIAS = PASTA_PROJETO / "atsp"

ARQUIVO_DETALHADO = PASTA_PROJETO / "benchmark_grasp_detalhado.csv"
ARQUIVO_RESUMO = PASTA_PROJETO / "benchmark_grasp_resumo.csv"
ARQUIVO_CALIBRACAO = PASTA_PROJETO / "benchmark_grasp_calibracao.csv"

ALPHAS =  [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0] #[i / 100 for i in range(0, 101, 5)] #[0.0, 0.01, 0.025, 0.05, 0.10, 0.15, 0.25, 0.50, 0.75, 1.0]
ITERACOES = [10, 100, 1000]
REPETICOES = 30
SEMENTE_BASE = 12345

# Exemplo: INSTANCIAS = ["br17", "ftv70"]
INSTANCIAS = [
    "br17",
    "ft53",
    "ft70",
    "ftv33",
    "ftv35",
    "ftv38",
    "ftv44",
    "ftv47",
    "ftv55",
    "ftv64",
    "ftv70",
    "ftv170",
    "kro124p",
    "p43",
    "rbg323",
    "rbg358",
    "rbg403",
    "rbg443",
    "ry48p",
]

# ============================================================
# SOLUCOES DE REFERENCIA 
# ============================================================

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

def calcular_gap(custo, otimo):
    return abs(custo - otimo) / abs(otimo) * 100.0

def calcular_melhoria(referencia, custo):
    if referencia == 0:
        return "N/A"
    return (referencia - custo) / referencia * 100.0


# ============================================================
# EXECUTA UMA VEZ
# ============================================================


def executar_instancia(arquivo, iteracoes, alpha, semente):
    comando = [str(EXECUTAVEL), str(arquivo), str(iteracoes), str(alpha), str(semente)]
    resultado = subprocess.run(comando, capture_output=True, text=True)

    if resultado.returncode != 0:
        raise RuntimeError(f"Erro em {arquivo.name}, alpha={alpha}, iteracoes={iteracoes}, semente={semente}:\n{resultado.stderr}\n{resultado.stdout}")

    partes = resultado.stdout.strip().split(",")

    if len(partes) != 21:
        raise RuntimeError(f"Esperados 21 campos na saida do C:\n{resultado.stdout}")

    dados = {
        "instancia": partes[0].lower(),
        "N": int(partes[1]),
        "custo_guloso": int(partes[2]),
        "custo_3opt": int(partes[3]),
        "tempo_guloso_s": float(partes[4]) / 1000.0,
        "tempo_busca_t2_s": float(partes[5]) / 1000.0,
        "tempo_total_t2_s": float(partes[6]) / 1000.0,
        "movimentos_t2": int(partes[7]),
        "iteracoes": int(partes[8]),
        "alpha": float(partes[9]),
        "semente": int(partes[10]),
        "custo_construcao": int(partes[11]),
        "custo_refinado": int(partes[12]),
        "tempo_construcao_s": float(partes[13]) / 1000.0,
        "tempo_busca_grasp_s": float(partes[14]) / 1000.0,
        "tempo_total_grasp_s": float(partes[15]) / 1000.0,
        "tempo_melhor_construcao_s": float(partes[16]) / 1000.0,
        "tempo_melhor_refinado_s": float(partes[17]) / 1000.0,
        "iteracao_melhor_construcao": int(partes[18]),
        "iteracao_melhor_refinado": int(partes[19]),
        "movimentos_grasp": int(partes[20]),
    }

    if dados["instancia"] != arquivo.stem.lower() or dados["iteracoes"] != iteracoes or abs(dados["alpha"] - alpha) > 0.0000005 or dados["semente"] != semente:
        raise RuntimeError("Parametros retornados pelo C diferentes dos solicitados.")

    if dados["custo_refinado"] > dados["custo_construcao"] or dados["custo_3opt"] > dados["custo_guloso"]:
        raise RuntimeError("Busca local retornou um custo maior que a construcao.")

    otimo = OTIMOS.get(dados["instancia"])

    if otimo is None or otimo == 0:
        raise RuntimeError(f"Referencia nao cadastrada ou nula: {arquivo.name}")

    dados["referencia"] = otimo

    for metodo in ["guloso", "3opt", "construcao", "refinado"]:
        custo = dados[f"custo_{metodo}"]
        if custo < otimo:
            raise RuntimeError(f"Custo inferior a referencia em {arquivo.name}: {metodo}={custo}, referencia={otimo}. Verifique a rota e a referencia.")
        dados[f"gap_{metodo}_pct"] = calcular_gap(custo, otimo)

    dados["melhoria_refinamento_pct"] = calcular_melhoria(dados["custo_construcao"], dados["custo_refinado"])
    dados["melhoria_grasp_vs_t2_pct"] = calcular_melhoria(dados["custo_3opt"], dados["custo_refinado"])

    return dados


# ============================================================
# RESUMO DE UMA CONFIGURACAO (instancia, alpha, iteracoes)
# ============================================================


def resumir_configuracao(resultados):
    primeiro = resultados[0]
    resumo = {
        "instancia": primeiro["instancia"],
        "N": primeiro["N"],
        "referencia": primeiro["referencia"],
        "alpha": primeiro["alpha"],
        "iteracoes": primeiro["iteracoes"],
        "repeticoes": len(resultados),
        "custo_guloso": primeiro["custo_guloso"],
        "custo_3opt": primeiro["custo_3opt"],
        "gap_guloso_pct": primeiro["gap_guloso_pct"],
        "gap_3opt_pct": primeiro["gap_3opt_pct"],
        "tempo_medio_guloso_s": mean(r["tempo_guloso_s"] for r in resultados),
        "tempo_medio_total_t2_s": mean(r["tempo_total_t2_s"] for r in resultados),
    }

    # Calcula as mesmas metricas para as duas variantes.
    for metodo, campo_tempo in [("construcao", "tempo_construcao_s"), ("refinado", "tempo_total_grasp_s")]:
        custos = [r[f"custo_{metodo}"] for r in resultados]
        melhor = min(resultados, key=lambda r: (r[f"custo_{metodo}"], r[f"tempo_melhor_{metodo}_s"], r["semente"]))

        resumo[f"melhor_custo_{metodo}"] = melhor[f"custo_{metodo}"]
        resumo[f"custo_medio_{metodo}"] = mean(custos)
        resumo[f"pior_custo_{metodo}"] = max(custos)
        resumo[f"desvio_custo_{metodo}"] = stdev(custos) if len(custos) > 1 else "N/A"
        resumo[f"gap_melhor_{metodo}_pct"] = melhor[f"gap_{metodo}_pct"]
        resumo[f"gap_medio_{metodo}_pct"] = mean(r[f"gap_{metodo}_pct"] for r in resultados)
        resumo[f"tempo_medio_{metodo}_s"] = mean(r[campo_tempo] for r in resultados)
        resumo[f"tempo_ate_melhor_{metodo}_s"] = melhor[f"tempo_melhor_{metodo}_s"]
        resumo[f"tempo_total_execucao_melhor_{metodo}_s"] = melhor[campo_tempo]
        resumo[f"semente_melhor_{metodo}"] = melhor["semente"]
        resumo[f"iteracao_melhor_{metodo}"] = melhor[f"iteracao_melhor_{metodo}"]
        resumo[f"taxa_referencia_{metodo}_pct"] = sum(c == primeiro["referencia"] for c in custos) / len(custos) * 100.0

    resumo["tempo_medio_busca_grasp_s"] = mean(r["tempo_busca_grasp_s"] for r in resultados)
    resumo["movimentos_medios_grasp"] = mean(r["movimentos_grasp"] for r in resultados)
    resumo["melhoria_media_refinamento_pct"] = mean(r["melhoria_refinamento_pct"] for r in resultados)
    resumo["melhoria_media_grasp_vs_t2_pct"] = mean(r["melhoria_grasp_vs_t2_pct"] for r in resultados)

    tempo_construcao = resumo["tempo_medio_construcao_s"]
    resumo["razao_tempo_refinado_construcao"] = resumo["tempo_medio_refinado_s"] / tempo_construcao if tempo_construcao > 0 else "N/A"

    return resumo


# ============================================================
# CALIBRACAO GLOBAL: media dos gaps entre instancias
# ============================================================


def resumir_calibracao(resumos):
    calibracao = []

    for iteracoes in ITERACOES:
        for alpha in ALPHAS:
            grupo = [r for r in resumos if r["iteracoes"] == iteracoes and r["alpha"] == round(alpha, 6)]

            linha = {
                "alpha": alpha,
                "iteracoes": iteracoes,
                "instancias": len(grupo),
                "repeticoes": REPETICOES,
                "gap_medio_construcao_pct": mean(r["gap_medio_construcao_pct"] for r in grupo),
                "gap_medio_refinado_pct": mean(r["gap_medio_refinado_pct"] for r in grupo),
                "tempo_medio_construcao_s": mean(r["tempo_medio_construcao_s"] for r in grupo),
                "tempo_medio_refinado_s": mean(r["tempo_medio_refinado_s"] for r in grupo),
            }
            calibracao.append(linha)

    # Identifica o melhor alpha para cada quantidade de iteracoes.
    for iteracoes in ITERACOES:
        grupo = [r for r in calibracao if r["iteracoes"] == iteracoes]

        for metodo in ["construcao", "refinado"]:
            melhor = min(grupo, key=lambda r: (r[f"gap_medio_{metodo}_pct"], r[f"tempo_medio_{metodo}_s"], r["alpha"]))

            for r in grupo:
                r[f"melhor_alpha_{metodo}"] = int(r is melhor)

            print(f"Iteracoes={iteracoes} | {metodo}: alpha={melhor['alpha']} | gap medio={melhor[f'gap_medio_{metodo}_pct']:.4f}%")

    return calibracao


# ============================================================
# CSV
# ============================================================


def salvar_csv(arquivo, resultados):
    with arquivo.open("w", newline="", encoding="utf-8") as csv_file:
        escritor = csv.DictWriter(csv_file, fieldnames=list(resultados[0]))
        escritor.writeheader()
        escritor.writerows(resultados)


# ============================================================
# MAIN
# ============================================================


def main():
    if not EXECUTAVEL.exists():
        print(f"Executavel nao encontrado: {EXECUTAVEL}")
        return 1

    arquivos = sorted(PASTA_INSTANCIAS.glob("*.atsp"))

    if INSTANCIAS:
        arquivos = [a for a in arquivos if a.stem.lower() in INSTANCIAS]
        if {a.stem.lower() for a in arquivos} != set(INSTANCIAS):
            print("Nem todas as instancias selecionadas foram encontradas.")
            return 1

    if not arquivos:
        print("Nenhuma instancia encontrada.")
        return 1

    if not ALPHAS or len(set(round(a, 6) for a in ALPHAS)) != len(ALPHAS) or any(not 0 <= a <= 1 or a != round(a, 6) for a in ALPHAS) or not ITERACOES or len(set(ITERACOES)) != len(ITERACOES) or any(i <= 0 for i in ITERACOES) or REPETICOES <= 0 or SEMENTE_BASE < 0 or SEMENTE_BASE + REPETICOES - 1 > 2147483647:
        print("Configuracao experimental invalida.")
        return 1

    total = len(arquivos) * len(ALPHAS) * len(ITERACOES) * REPETICOES
    print(f"Instancias: {len(arquivos)} | Execucoes: {total}")

    resumos = []
    contador = 0

    # Remove resumos antigos para nao confundir uma execucao incompleta.
    ARQUIVO_RESUMO.unlink(missing_ok=True)
    ARQUIVO_CALIBRACAO.unlink(missing_ok=True)

    try:
        with ARQUIVO_DETALHADO.open("w", newline="", encoding="utf-8") as csv_file:
            escritor = None

            for arquivo in arquivos:
                baseline = None

                for iteracoes in ITERACOES:
                    for alpha in ALPHAS:
                        resultados = []

                        for r in range(REPETICOES):
                            semente = SEMENTE_BASE + r
                            resultado = executar_instancia(arquivo, iteracoes, alpha, semente)
                            referencia = (resultado["N"], resultado["custo_guloso"], resultado["custo_3opt"])

                            if baseline is None:
                                baseline = referencia
                            elif baseline != referencia:
                                raise RuntimeError(f"Baseline nao deterministico: {arquivo.name}")

                            resultado["repeticao"] = r + 1
                            resultados.append(resultado)

                            if escritor is None:
                                escritor = csv.DictWriter(csv_file, fieldnames=list(resultado))
                                escritor.writeheader()

                            escritor.writerow(resultado)
                            csv_file.flush()
                            contador += 1

                        resumo = resumir_configuracao(resultados)
                        resumos.append(resumo)

                        print(f"[{contador}/{total}] {arquivo.stem} | it={iteracoes} | alpha={alpha:.3f} | construcao={resumo['gap_medio_construcao_pct']:.2f}% | refinado={resumo['gap_medio_refinado_pct']:.2f}%", flush=True)

        salvar_csv(ARQUIVO_RESUMO, resumos)
        calibracao = resumir_calibracao(resumos)
        salvar_csv(ARQUIVO_CALIBRACAO, calibracao)

    except (RuntimeError, ValueError, OSError) as erro:
        print(f"ERRO: {erro}")
        print("Os resultados individuais ja gravados permanecem no CSV detalhado.")
        return 1

    print("\nBenchmark concluido.")
    print(f"Detalhado: {ARQUIVO_DETALHADO}")
    print(f"Resumo: {ARQUIVO_RESUMO}")
    print(f"Calibracao: {ARQUIVO_CALIBRACAO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
