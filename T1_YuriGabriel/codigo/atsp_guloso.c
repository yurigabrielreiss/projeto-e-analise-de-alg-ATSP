/*
 * ATSP Guloso -> matriz de custo é assimétrica -> c(u, v) != c(v, u)
 *
 * 1. percorre todos os vértices não visitados;
 * 2. escolhe o vértice com menor custo;
 * 3. marca como visitado;
 * 4. torna ele o atual;
 * 5. volta ao vértice inicial.
 */

#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <limits.h>
#include <string.h>
#include <windows.h>


#include "tsplib.h"

static long long guloso_atsp(const ATSPInstance *inst, int inicio, int *rota, bool *visitado) {
    int n = inst->dimension;
    long long custo_total = 0;
    
    int atual = inicio;
    rota[0] = inicio;
    visitado[inicio] = true;

    for (int k = 1; k < n; k++) {
        int menor = INT_MAX;
        int prox = -1;

        for (int j = 0; j < n; j++) {
            if (!visitado[j] && inst->custo[atual * n + j] < menor) {
                menor = inst->custo[atual * n + j];
                prox = j;
            }
        }

        if (prox == -1) {
            return -1; // não há vértices candidatos
        }

        visitado[prox] = true;
        rota[k] = prox;
        custo_total += menor;
        atual = prox;
    }

    // volta ao vértice inicial
    custo_total += inst->custo[atual * n + inicio];
    rota[n] = inicio;

    return custo_total;
}

int main(int argc, char *argv[]) {
    if (argc != 2) {
        fprintf(stderr, "Uso: %s instancia.atsp\n", argv[0]);
        return 1;
    }

    const char *arquivo = argv[1];
    ATSPInstance instancia;

    if (!tsplib_read_atsp(arquivo, &instancia)) {
        return 1;
    }

    int n = instancia.dimension;
    int *rota = malloc((n + 1) * sizeof(int));
    bool *visitado = calloc(n, sizeof(bool)); // já inicializa como false

    if (rota == NULL || visitado == NULL) {
        fprintf(stderr, "Erro ao alocar memoria.\n");
        free(rota);
        free(visitado);
        tsplib_free(&instancia);
        return 1;
    }

    double tempo_s = 0.0;

    // MEDIÇÃO DO TEMPO
    LARGE_INTEGER frequencia, inicio, fim;
    QueryPerformanceFrequency(&frequencia);
    QueryPerformanceCounter(&inicio);
    
    long long custo = guloso_atsp(&instancia, 0, rota, visitado);
    
    QueryPerformanceCounter(&fim);
    tempo_s = (double)(fim.QuadPart - inicio.QuadPart) / (double)frequencia.QuadPart;

    // Saída para o Python -> nome, N, custo, tempo_s
    printf("%s,%d,%lld,%.9f\n", instancia.nome, n, custo, tempo_s);

    free(rota);
    free(visitado);
    tsplib_free(&instancia);

    return 0;
}