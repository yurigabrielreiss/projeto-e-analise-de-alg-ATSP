/*
 * ATSP -> matriz de custo assimetrica: c(u, v) != c(v, u)
 *
 * GRASP para ATSP
 */

#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <limits.h>
#include <string.h>
#include <windows.h>

#include "tsplib.h"

static long long calcular_custo_rota(const ATSPInstance *inst, const int *rota)
{
    int n = inst->dimension;
    long long custo_total = 0;

    for (int i = 0; i < n; i++)
    {
        custo_total += inst->custo[rota[i] * n + rota[i + 1]];
    }
    return custo_total;
}

static long long guloso_atsp(const ATSPInstance *inst, int inicio, int *rota, bool *visitado)
{
    int n = inst->dimension;
    long long custo_total = 0;

    memset(visitado, 0, n * sizeof(bool));

    int atual = inicio;
    rota[0] = inicio;
    visitado[inicio] = true;

    for (int k = 1; k < n; k++)
    {
        int menor = INT_MAX;
        int prox = -1;

        for (int j = 0; j < n; j++)
        {
            if (!visitado[j] && inst->custo[atual * n + j] < menor)
            {
                menor = inst->custo[atual * n + j];
                prox = j;
            }
        }

        if (prox == -1)
        {
            return -1;
        }

        visitado[prox] = true;
        rota[k] = prox;
        custo_total += menor;
        atual = prox;
    }

    custo_total += inst->custo[atual * n + inicio];
    rota[n] = inicio;

    return custo_total;
}

static void movimento_3opt(int *rota, int *nova_rota, int n, int i, int j, int k)
{
    int pos = 0;

    // primeiro bloco
    for (int x = 0; x < i; x++)
    {
        nova_rota[pos++] = rota[x];
    }

    // terceiro bloco (faz: A-B-C-D -> A-C-B-D)
    for (int x = j; x < k; x++)
    {
        nova_rota[pos++] = rota[x];
    }

    // segundo bloco
    for (int x = i; x < j; x++)
    {
        nova_rota[pos++] = rota[x];
    }

    // ultimo bloco
    for (int x = k; x <= n; x++)
    {
        nova_rota[pos++] = rota[x];
    }

    memcpy(rota, nova_rota, (n + 1) * sizeof(int));
}

// Busca Local 3-opt (First Improvement + Don't-Look Bits)
static long long busca_local_3opt(const ATSPInstance *inst, int *rota, long long custo_atual, int *n_movimentos)
{
    int n = inst->dimension;
    bool *dont_look = calloc(n, sizeof(bool));
    int *nova_rota = malloc((n + 1) * sizeof(int));

    if (!dont_look || !nova_rota)
    {
        fprintf(stderr, "Erro ao alocar memoria na busca local.\n");
        free(dont_look);
        free(nova_rota);
        return -1;
    }

    bool melhorou = true;
    int movimentos = 0;

    while (melhorou)
    {
        melhorou = false;

        // primeiro corte
        for (int i = 1; i < n - 1; i++)
        {
            int vertice_base = rota[i - 1];

            if (dont_look[vertice_base])
            {
                continue;
            }

            bool melhorou_vbase = false;

            // segundo corte
            for (int j = i + 1; j < n && !melhorou_vbase; j++)
            {
                // terceiro corte
                for (int k = j + 1; k <= n; k++)
                {
                    // rota inicial: A->B->C->D->E->F
                    int a = rota[i - 1];
                    int b = rota[i];

                    int c = rota[j - 1];
                    int d = rota[j];

                    int e = rota[k - 1];
                    int f = rota[k];

                    long long custo_removido = (long long)inst->custo[a * n + b] +
                                               (long long)inst->custo[c * n + d] +
                                               (long long)inst->custo[e * n + f];

                    long long custo_adicionado = (long long)inst->custo[a * n + d] +
                                                 (long long)inst->custo[e * n + b] +
                                                 (long long)inst->custo[c * n + f];

                    // first improvement
                    if (custo_adicionado < custo_removido)
                    {
                        custo_atual = custo_atual - custo_removido + custo_adicionado;

                        movimento_3opt(rota, nova_rota, n, i, j, k);
                        movimentos++;

                        // Reativa a busca para os vertices alterados
                        dont_look[a] = false;
                        dont_look[b] = false;
                        dont_look[c] = false;
                        dont_look[d] = false;
                        dont_look[e] = false;
                        dont_look[f] = false;

                        melhorou = true;
                        melhorou_vbase = true;
                        break;
                    }
                }
            }

            if (!melhorou_vbase)
            {
                dont_look[vertice_base] = true;
            }
            else
            {
                break; // first improvement -> reinicia a busca ignorando os don't-look
            }
        }
    }

    free(dont_look);
    free(nova_rota);
    *n_movimentos = movimentos;

    return custo_atual;
}

// Fase construtiva gulosa aleatorizada (RCL baseada em valor com parametro alpha)
static long long construcao_grasp_atsp(const ATSPInstance *inst, int inicio, double alpha, int *rota, bool *visitado, int *rcl)
{
    int n = inst->dimension;
    long long custo_total = 0;

    memset(visitado, 0, n * sizeof(bool));

    int atual = inicio;
    rota[0] = inicio;
    visitado[inicio] = true;

    for (int k = 1; k < n; k++)
    {
        int c_min = INT_MAX;
        int c_max = INT_MIN;

        for (int j = 0; j < n; j++)
        {
            if (!visitado[j])
            {
                int c = inst->custo[atual * n + j];
                if (c < c_min)
                {
                    c_min = c;
                }
                if (c > c_max)
                {
                    c_max = c;
                }
            }
        }

        if (c_min == INT_MAX)
        {
            return -1;
        }

        double limiar = (double)c_min + alpha * ((double)c_max - (double)c_min);
        int tam_rcl = 0;

        for (int j = 0; j < n; j++)
        {
            if (!visitado[j] && (double)inst->custo[atual * n + j] <= limiar + 1e-9)
            {
                rcl[tam_rcl++] = j;
            }
        }

        if (tam_rcl == 0)
        {
            return -1;
        }

        int prox = rcl[rand() % tam_rcl];

        visitado[prox] = true;
        rota[k] = prox;
        custo_total += inst->custo[atual * n + prox];
        atual = prox;
    }

    custo_total += inst->custo[atual * n + inicio];
    rota[n] = inicio;

    return custo_total;
}

typedef struct
{
    // Melhores custos encontrados
    long long melhor_construcao;
    long long melhor_refinado;

    // Tempos acumulados de execucao
    double tempo_construcao_ms;
    double tempo_busca_ms;
    double tempo_total_ms;

    // Tempo ate encontrar a melhor solucao
    double tempo_melhor_construcao_ms;
    double tempo_melhor_refinado_ms;

    // Iteracao em que a melhor solucao foi encontrada
    int iteracao_melhor_construcao;
    int iteracao_melhor_refinado;

    // Movimentos 3-opt
    long long movimentos_total;

} ResultadoGRASP;

static double calcular_tempo_ms(LARGE_INTEGER inicio, LARGE_INTEGER fim, LARGE_INTEGER frequencia)
{
    return 1000.0 * (double)(fim.QuadPart - inicio.QuadPart) / (double)frequencia.QuadPart;
}

// GRASP: construcao gulosa aleatorizada + busca local 3-opt
static long long grasp_atsp(const ATSPInstance *inst, int inicio, int iteracoes, double alpha, int semente, int *rota, bool *visitado, ResultadoGRASP *resultado, LARGE_INTEGER frequencia)
{
    int n = inst->dimension;

    int *rcl = malloc(n * sizeof(int));
    int *melhor_rota = malloc((n + 1) * sizeof(int));

    if (!rcl || !melhor_rota)
    {
        fprintf(stderr, "Erro ao alocar memoria no GRASP.\n");
        free(rcl);
        free(melhor_rota);
        return -1;
    }

    memset(resultado, 0, sizeof(ResultadoGRASP));
    resultado->melhor_construcao = LLONG_MAX;
    resultado->melhor_refinado = LLONG_MAX;

    srand((unsigned int)semente);

    LARGE_INTEGER inicio_construcao;
    LARGE_INTEGER fim_construcao;
    LARGE_INTEGER inicio_busca;
    LARGE_INTEGER fim_busca;

    for (int it = 0; it < iteracoes; it++)
    {
        // Fase construtiva
        QueryPerformanceCounter(&inicio_construcao);
        long long custo_construcao = construcao_grasp_atsp(inst, inicio, alpha, rota, visitado, rcl);
        QueryPerformanceCounter(&fim_construcao);

        if (custo_construcao < 0)
        {
            free(rcl);
            free(melhor_rota);
            return -1;
        }

        resultado->tempo_construcao_ms += calcular_tempo_ms(inicio_construcao, fim_construcao, frequencia);

        if (custo_construcao < resultado->melhor_construcao)
        {
            resultado->melhor_construcao = custo_construcao;
            resultado->tempo_melhor_construcao_ms = resultado->tempo_construcao_ms;
            resultado->iteracao_melhor_construcao = it + 1;
        }

        // Fase de refinamento
        int movimentos = 0;

        QueryPerformanceCounter(&inicio_busca);
        long long custo_refinado = busca_local_3opt(inst, rota, custo_construcao, &movimentos);
        QueryPerformanceCounter(&fim_busca);

        if (custo_refinado < 0 || custo_refinado > custo_construcao)
        {
            free(rcl);
            free(melhor_rota);
            return -1;
        }

        resultado->tempo_busca_ms += calcular_tempo_ms(inicio_busca, fim_busca, frequencia);
        resultado->tempo_total_ms = resultado->tempo_construcao_ms + resultado->tempo_busca_ms;
        resultado->movimentos_total += movimentos;

        if (custo_refinado < resultado->melhor_refinado)
        {
            resultado->melhor_refinado = custo_refinado;
            resultado->tempo_melhor_refinado_ms = resultado->tempo_total_ms;
            resultado->iteracao_melhor_refinado = it + 1;

            memcpy(melhor_rota, rota, (n + 1) * sizeof(int));
        }
    }

    memcpy(rota, melhor_rota, (n + 1) * sizeof(int));

    free(rcl);
    free(melhor_rota);

    return resultado->melhor_refinado;
}

int main(int argc, char *argv[])
{
    if (argc != 5)
    {
        fprintf(stderr, "Uso: %s instancia.atsp iteracoes alpha semente\n", argv[0]);
        return 1;
    }

    const char *arquivo = argv[1];

    int iteracoes;
    double alpha;
    int semente;

    if (sscanf(argv[2], "%d", &iteracoes) != 1 ||
        sscanf(argv[3], "%lf", &alpha) != 1 ||
        sscanf(argv[4], "%d", &semente) != 1)
    {
        fprintf(stderr, "Erro na leitura dos parametros.\n");
        return 1;
    }

    if (iteracoes <= 0 || !(alpha >= 0.0 && alpha <= 1.0) || semente < 0)
    {
        fprintf(stderr, "Parametros GRASP invalidos.\n");
        return 1;
    }

    ATSPInstance instancia;

    if (!tsplib_read_atsp(arquivo, &instancia))
    {
        return 1;
    }

    int n = instancia.dimension;
    int *rota = malloc((n + 1) * sizeof(int));
    bool *visitado = calloc(n, sizeof(bool));

    if (rota == NULL || visitado == NULL)
    {
        fprintf(stderr, "Erro ao alocar memoria.\n");
        free(rota);
        free(visitado);
        tsplib_free(&instancia);
        return 1;
    }

    LARGE_INTEGER frequencia;
    LARGE_INTEGER inicio_guloso;
    LARGE_INTEGER fim_guloso;
    LARGE_INTEGER inicio_busca;
    LARGE_INTEGER fim_busca;

    if (!QueryPerformanceFrequency(&frequencia))
    {
        fprintf(stderr, "Erro ao inicializar contador de tempo.\n");
        free(rota);
        free(visitado);
        tsplib_free(&instancia);
        return 1;
    }

    // Guloso
    QueryPerformanceCounter(&inicio_guloso);
    long long custo_guloso = guloso_atsp(&instancia, 0, rota, visitado);
    QueryPerformanceCounter(&fim_guloso);

    if (custo_guloso < 0 || custo_guloso != calcular_custo_rota(&instancia, rota))
    {
        fprintf(stderr, "Erro ao construir a rota gulosa.\n");
        free(rota);
        free(visitado);
        tsplib_free(&instancia);
        return 1;
    }

    // Busca local 3-opt
    int movimentos = 0;

    QueryPerformanceCounter(&inicio_busca);
    long long custo_3opt = busca_local_3opt(&instancia, rota, custo_guloso, &movimentos);
    QueryPerformanceCounter(&fim_busca);

    if (custo_3opt < 0 || custo_3opt > custo_guloso || custo_3opt != calcular_custo_rota(&instancia, rota))
    {
        fprintf(stderr, "Erro na busca local.\n");
        free(rota);
        free(visitado);
        tsplib_free(&instancia);
        return 1;
    }

    // Conversao dos tempos
    double tempo_guloso_ms = calcular_tempo_ms(inicio_guloso, fim_guloso, frequencia);
    double tempo_busca_ms = calcular_tempo_ms(inicio_busca, fim_busca, frequencia);
    double tempo_total_ms = tempo_guloso_ms + tempo_busca_ms;

    // GRASP
    ResultadoGRASP resultado_grasp;
    long long custo_grasp = grasp_atsp(&instancia, 0, iteracoes, alpha, semente, rota, visitado, &resultado_grasp, frequencia);

    if (custo_grasp < 0 || custo_grasp != calcular_custo_rota(&instancia, rota))
    {
        fprintf(stderr, "Erro na execucao do GRASP.\n");
        free(rota);
        free(visitado);
        tsplib_free(&instancia);
        return 1;
    }

    // Saida dos resultados T1, T2 e T3
    printf("%s,%d,%lld,%lld,%.9f,%.9f,%.9f,%d,%d,%.6f,%d,%lld,%lld,%.9f,%.9f,%.9f,%.9f,%.9f,%d,%d,%lld\n",
           instancia.nome,
           n,
           custo_guloso,
           custo_3opt,
           tempo_guloso_ms,
           tempo_busca_ms,
           tempo_total_ms,
           movimentos,
           iteracoes,
           alpha,
           semente,
           resultado_grasp.melhor_construcao,
           resultado_grasp.melhor_refinado,
           resultado_grasp.tempo_construcao_ms,
           resultado_grasp.tempo_busca_ms,
           resultado_grasp.tempo_total_ms,
           resultado_grasp.tempo_melhor_construcao_ms,
           resultado_grasp.tempo_melhor_refinado_ms,
           resultado_grasp.iteracao_melhor_construcao,
           resultado_grasp.iteracao_melhor_refinado,
           resultado_grasp.movimentos_total);

    free(rota);
    free(visitado);
    tsplib_free(&instancia);

    return 0;
}