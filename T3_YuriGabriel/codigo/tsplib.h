#ifndef TSPLIB_H
#define TSPLIB_H

// Link das instâncias ATSP da TSPLIB: https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/atsp/atspindex.html
// Link "Optimal solutions for asymmetric TSPs": https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/atsp/ATSP-BEST.html

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>

typedef struct {
    char nome[100];
    int dimension;
    int *custo;
} ATSPInstance;

// tira espaço em branco do início e do final da string
static char *tsplib_trim(char *str) {
    char *inicio = str;

    // Remove espaços do início
    while (isspace((unsigned char)*inicio)) {
        inicio++;
    }

    // Se a string estiver vazia
    if (*inicio == '\0') {
        str[0] = '\0';
        return str;
    }

    // Remove espaços do final
    char *fim = inicio + strlen(inicio) - 1;
    while (fim > inicio && isspace((unsigned char)*fim)) {
        fim--;
    }

    // Coloca o '\0' depois do último caractere válido
    *(fim + 1) = '\0';

    // Se houver espaços no início, move a string
    if (inicio != str) {
        memmove(str, inicio, strlen(inicio) + 1);
    }

    return str;
}

// RETORNA O TEXTO APÓS ':' (ex: "DIMENSION: 17" -> "17")
static char *tsplib_get_value(char *linha) {
    char *p = strchr(linha, ':');
    if (p == NULL) {
        return NULL;
    }
    
    p++; // Avança para depois do ':'
    return tsplib_trim(p); // Remove espaços do início e do final
}

// leitura das instâncias ATSP do TSPLIB
static int tsplib_read_atsp(const char *arquivo, ATSPInstance *inst) {
    FILE *fp = fopen(arquivo, "r");
    if (fp == NULL) {
        perror("Erro ao abrir arquivo");
        return 0;
    }

    char linha[1024];
    int has_weight_section = 0;
    int is_atsp = 0;
    int is_explicit = 0;
    int is_full_matrix = 0;

    inst->dimension = 0;
    inst->nome[0] = '\0';
    inst->custo = NULL;

    // leitura do cabeçalho
    while (fgets(linha, sizeof(linha), fp)) {
        tsplib_trim(linha);

        if (strcmp(linha, "EDGE_WEIGHT_SECTION") == 0) {
            has_weight_section = 1;
            break;
        }

        if (strncmp(linha, "NAME", 4) == 0) {
            char *valor = tsplib_get_value(linha);
            if (valor != NULL) {
                strncpy(inst->nome, valor, sizeof(inst->nome) - 1);
                inst->nome[sizeof(inst->nome) - 1] = '\0';
            }
        } 
        else if (strncmp(linha, "TYPE", 4) == 0) {
            char *valor = tsplib_get_value(linha);
            if (valor != NULL && strcmp(valor, "ATSP") == 0) {
                is_atsp = 1;
            }
        } 
        else if (strncmp(linha, "DIMENSION", 9) == 0) {
            char *valor = tsplib_get_value(linha);
            if (valor != NULL) {
                inst->dimension = atoi(valor);
            }
        } 
        else if (strncmp(linha, "EDGE_WEIGHT_TYPE", 16) == 0) {
            char *valor = tsplib_get_value(linha);
            if (valor != NULL && strcmp(valor, "EXPLICIT") == 0) {
                is_explicit = 1;
            }
        } 
        else if (strncmp(linha, "EDGE_WEIGHT_FORMAT", 18) == 0) {
            char *valor = tsplib_get_value(linha);
            if (valor != NULL && strcmp(valor, "FULL_MATRIX") == 0) {
                is_full_matrix = 1;
            }
        }
    }

    if (!is_atsp) {
        fprintf(stderr, "Erro: arquivo nao eh ATSP.\n");
        fclose(fp);
        return 0;
    }
    if (!is_explicit) {
        fprintf(stderr, "Erro: EDGE_WEIGHT_TYPE diferente de EXPLICIT.\n");
        fclose(fp);
        return 0;
    }
    if (!is_full_matrix) {
        fprintf(stderr, "Erro: EDGE_WEIGHT_FORMAT diferente de FULL_MATRIX.\n");
        fclose(fp);
        return 0;
    }
    if (!has_weight_section) {
        fprintf(stderr, "Erro: EDGE_WEIGHT_SECTION nao encontrada.\n");
        fclose(fp);
        return 0;
    }
    if (inst->dimension <= 0) {
        fprintf(stderr, "Erro: DIMENSION invalida.\n");
        fclose(fp);
        return 0;
    }

    int n = inst->dimension;
    inst->custo = malloc((size_t)n * n * sizeof(int));

    if (inst->custo == NULL) {
        fprintf(stderr, "Erro ao alocar matriz.\n");
        fclose(fp);
        return 0;
    }

    for (int i = 0; i < n; i++) {
        for (int j = 0; j < n; j++) {
            if (fscanf(fp, "%d", &inst->custo[i * n + j]) != 1) {
                fprintf(stderr, "Erro lendo matriz de custos.\n");
                free(inst->custo);
                inst->custo = NULL;
                fclose(fp);
                return 0;
            }
        }
    }

    fclose(fp);
    return 1;
}

// free geral da inst ATSP
static void tsplib_free(ATSPInstance *inst) {
    free(inst->custo);
    inst->custo = NULL;
    inst->dimension = 0;
    inst->nome[0] = '\0';
}

#endif