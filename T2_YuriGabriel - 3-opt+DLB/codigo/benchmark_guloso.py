#!/usr/bin/env python3

import csv
import subprocess
import sys

from pathlib import Path
from statistics import mean, median


# ============================================================
# CONFIGURAÇÃO
# ============================================================

PASTA_CODIGO = Path(__file__).resolve().parent
PASTA_PROJETO = PASTA_CODIGO.parent

EXECUTAVEL = (
    PASTA_CODIGO /
    "atsp_busca_local.exe"
)

PASTA_INSTANCIAS = (
    PASTA_PROJETO /
    "atsp"
)

ARQUIVO_SAIDA = (
    PASTA_PROJETO /
    "benchmark_busca_local.csv"
)

REPETICOES = 1


# ============================================================
# ÓTIMOS CONHECIDOS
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

    return (
        (custo - otimo)
        / otimo
    ) * 100.0


def calcular_melhoria(
    custo_guloso,
    custo_busca
):

    return (
        (custo_guloso - custo_busca)
        / custo_guloso
    ) * 100.0


# ============================================================
# EXECUTA UMA VEZ
# ============================================================

def executar_instancia(arquivo):

    resultado = subprocess.run(
        [
            str(EXECUTAVEL),
            str(arquivo)
        ],
        capture_output=True,
        text=True
    )

    if resultado.returncode != 0:

        raise RuntimeError(
            f"Erro ao executar {arquivo}:\n"
            f"{resultado.stderr}"
        )


    linha = resultado.stdout.strip()

    partes = linha.split(",")


    if len(partes) != 8:

        raise RuntimeError(
            f"Saída inesperada:\n{linha}"
        )


    return {

        "nome":
            partes[0],

        "N":
            int(partes[1]),

        "custo_guloso":
            int(partes[2]),

        "custo_busca":
            int(partes[3]),

        "tempo_guloso_ms":
            float(partes[4]),

        "tempo_busca_ms":
            float(partes[5]),

        "tempo_total_ms":
            float(partes[6]),

        "movimentos":
            int(partes[7])
    }


# ============================================================
# BENCHMARK
# ============================================================

def benchmark_instancia(arquivo):

    tempos_guloso = []
    tempos_busca = []
    tempos_total = []

    referencia = None


    for _ in range(REPETICOES):

        resultado = executar_instancia(arquivo)


        if referencia is None:

            referencia = resultado


        else:

            # O algoritmo é determinístico.
            if (
                resultado["custo_guloso"]
                != referencia["custo_guloso"]

                or

                resultado["custo_busca"]
                != referencia["custo_busca"]
            ):

                raise RuntimeError(
                    "Custos diferentes "
                    "entre execuções."
                )


        tempos_guloso.append(
            resultado[
                "tempo_guloso_ms"
            ]
        )

        tempos_busca.append(
            resultado[
                "tempo_busca_ms"
            ]
        )

        tempos_total.append(
            resultado[
                "tempo_total_ms"
            ]
        )


    chave = arquivo.stem.lower()


    otimo = OTIMOS.get(chave)


    gap_guloso = None
    gap_busca = None


    if otimo is not None:

        gap_guloso = calcular_gap(
                referencia["custo_guloso"],
                otimo
            )

        gap_busca = calcular_gap(
                referencia["custo_busca"],
                otimo
            )


    melhoria = calcular_melhoria(
            referencia["custo_guloso"],
            referencia["custo_busca"]
        )


    return {

        "Instancia":
            chave,

        "N":
            referencia["N"],

        "Melhor solucao conhecida":
            otimo
            if otimo is not None
            else "N/A",

        "Solucao gulosa":
            referencia["custo_guloso"],

        "Gap guloso (%)":
            f"{gap_guloso:.2f}"
            if gap_guloso is not None
            else "N/A",

        "Solucao busca local":
            referencia["custo_busca"],

        "Gap busca local (%)":
            f"{gap_busca:.2f}"
            if gap_busca is not None
            else "N/A",

        "Melhoria sobre guloso (%)":
            f"{melhoria:.2f}",

        "Tempo guloso (s)":
            f"{median(tempos_guloso) / 1000.0:.9f}",

        "Tempo busca local (s)":
            f"{median(tempos_busca) / 1000.0:.9f}",

        "Tempo total (s)":
            f"{median(tempos_total) / 1000.0:.9f}",

        "Movimentos aceitos":
            referencia["movimentos"],

        "_tempo_medio":
            mean(tempos_total),

        "_tempo_min":
            min(tempos_total)
    }


# ============================================================
# MAIN
# ============================================================

def main():

    if not EXECUTAVEL.exists():

        print(
            f"Executável não encontrado: "
            f"{EXECUTAVEL}",
            file=sys.stderr
        )

        return 1


    arquivos = sorted(
        PASTA_INSTANCIAS.glob(
            "*.atsp"
        )
    )


    resultados = []


    print(
        f"{len(arquivos)} "
        f"instância(s) encontrada(s)."
    )

    print(
        f"Repetições: {REPETICOES}\n"
    )


    for indice, arquivo in enumerate(
        arquivos,
        start=1
    ):

        print(
            f"[{indice:>2}/"
            f"{len(arquivos)}] "
            f"{arquivo.name}...",
            end=" "
        )


        try:

            resultado = benchmark_instancia(
                    arquivo
                )

            resultados.append(
                resultado
            )


            print(

                f"guloso="
                f"{resultado['Solucao gulosa']} | "

                f"3-opt="
                f"{resultado['Solucao busca local']} | "

                f"gap="
                f"{resultado['Gap busca local (%)']}% | "

                f"melhoria="
                f"{resultado['Melhoria sobre guloso (%)']}% | "

                f"tempo="
                f"{resultado['Tempo total (s)']} s"
            )


        except (
            RuntimeError,
            ValueError
        ) as erro:

            print("ERRO")

            print(
                f"    {erro}"
            )


    campos = [
        "Instancia",
        "N",
        "Melhor solucao conhecida",
        "Solucao gulosa",
        "Gap guloso (%)",
        "Tempo guloso (s)",
        "Solucao busca local",
        "Gap busca local (%)",
        "Tempo busca local (s)",
        "Melhoria sobre guloso (%)",
        "Tempo total (s)",
        "Movimentos aceitos"
    ]


    with ARQUIVO_SAIDA.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as arquivo_csv:

        escritor = csv.DictWriter(
                arquivo_csv,
                fieldnames=campos,
                extrasaction="ignore"
            )

        escritor.writeheader()

        escritor.writerows(
            resultados
        )


    print(
        "\nBenchmark concluído."
    )

    print(
        f"Arquivo: {ARQUIVO_SAIDA}"
    )


    return 0


if __name__ == "__main__":

    raise SystemExit(
        main()
    )