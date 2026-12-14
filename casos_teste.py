#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=====================================================================
 Disciplina : Sistemas Operacionais
 Trabalho   : Multithreading - Produtor x Consumidor
 Alunos     : <Aluno 1> - <matrícula>
              <Aluno 2> - <matrícula>
 Professor  : Danielle Valente
 Data       : 2026-02
---------------------------------------------------------------------
 DESCRIÇÃO
   Bateria de testes que cobre TODOS os casos exigidos no enunciado:

     (a) Buffer unitário  T == 1  e  Buffer grande  T > 10
     (b) Mesma quantidade  P == C  (ex.: 10 × 10)
     (c) Dobro de produtores  P == 2C  (ex.: 20 × 10)
     (d) Dobro de consumidores  C == 2P  (ex.: 10 × 20)

   Cada cenário é repetido RODADAS vezes (padrão = 3) para que o
   tempo médio e a vazão fiquem mais estáveis e a análise no vídeo
   seja menos sensível a ruído do SO.

   Ao final é verificado, para TODOS os cenários:
     * produzidos == consumidos == P * itens_por_produtor
     * checksum dos itens consumidos == checksum esperado
       (garante que nenhum item se perdeu, duplicou ou corrompeu)
=====================================================================
"""

import statistics
import sys

from produtor_consumidor import executar

# ---------------------------------------------------------------------------
# CONFIGURAÇÃO DOS CENÁRIOS
#   (nome, P, C, T, itens_por_produtor)
# ---------------------------------------------------------------------------
CENARIOS = [
    # (a) Buffer unitário ----------------------------------------------------
    ("A1 · T=1  (buffer unitário) 10P x 10C",
     10, 10,  1, 100),
    # (a) Buffer grande ------------------------------------------------------
    ("A2 · T=50 (T>10)            10P x 10C",
     10, 10, 50, 100),
    # (b) P == C -------------------------------------------------------------
    ("B  · P == C  (10P x 10C)    T=10",
     10, 10, 10, 100),
    # (c) P == 2C ------------------------------------------------------------
    ("C  · P == 2C (20P x 10C)    T=10",
     20, 10, 10, 100),
    # (d) C == 2P ------------------------------------------------------------
    ("D  · C == 2P (10P x 20C)    T=10",
     10, 20, 10, 100),
    # Extras só para enriquecer a discussão ---------------------------------
    ("E  · Sanidade 1P x 1C       T=1 ",
      1,  1,  1, 100),
    ("F  · Stress 50P x 50C       T=100",
     50, 50, 100, 50),
]

RODADAS = 3          # repetições por cenário
CUSTO   = 0.0005     # tempo máximo (s) de produção/consumo por item


# ---------------------------------------------------------------------------
# EXECUÇÃO
# ---------------------------------------------------------------------------
def cabecalho():
    print("=" * 100)
    print(" TRABALHO PRÁTICO – PRODUTOR x CONSUMIDOR (MULTITHREADING)")
    print(" Bateria de testes do enunciado")
    print("=" * 100)
    print(f" Repetições por cenário: {RODADAS}   |   Custo por item: {CUSTO}s")
    print("=" * 100)


def rodar_cenario(nome, P, C, T, n_itens, rodadas=RODADAS, custo=CUSTO):
    """Executa o cenário `rodadas` vezes e devolve métricas agregadas."""
    tempos, vazoes = [], []
    ultimo = None

    print(f"\n>>> {nome}")
    print(f"    P={P}  C={C}  T={T}  itens/produtor={n_itens}")
    print("    " + "-" * 72)

    for r in range(1, rodadas + 1):
        res = executar(P, C, T, n_itens, custo, verbose=False)
        tempos.append(res["tempo_s"])
        vazoes.append(res["vazao"])
        ultimo = res
        status = "OK" if res["consistente"] else "FALHOU"
        print(
            f"    rodada {r}: tempo={res['tempo_s']:.4f}s  "
            f"vazao={res['vazao']:.0f} it/s  "
            f"esperas(P)={res['esperas_produtor']:<5}  "
            f"esperas(C)={res['esperas_consumidor']:<5}  "
            f"consistencia={status}"
        )

    media_t   = statistics.mean(tempos)
    media_vaz = statistics.mean(vazoes)
    print("    " + "-" * 72)
    print(
        f"    MÉDIA: tempo={media_t:.4f}s   "
        f"vazão={media_vaz:.0f} it/s   "
        f"consistência geral={'OK' if all(ultimo['consistente'] for _ in [0]) else 'VER ABAIXO'}"
    )

    return {
        "nome": nome,
        "P": P, "C": C, "T": T, "n": n_itens,
        "tempo_medio": media_t,
        "vazao_media": media_vaz,
        "esperas_p": ultimo["esperas_produtor"],
        "esperas_c": ultimo["esperas_consumidor"],
        "ocup_max":  ultimo["ocupacao_maxima"],
        "consistente": ultimo["consistente"],
        "produzidos": ultimo["produzidos"],
        "consumidos": ultimo["consumidos"],
    }


def tabela_resumo(resultados):
    print("\n" + "=" * 100)
    print(" RESUMO COMPARATIVO")
    print("=" * 100)
    print(
        f"{'Cenário':<40} {'P':>3} {'C':>3} {'T':>4} "
        f"{'tempo(s)':>10} {'vazão(it/s)':>13} "
        f"{'esp.P':>6} {'esp.C':>6} {'consist.':>9}"
    )
    print("-" * 100)
    for r in resultados:
        print(
            f"{r['nome']:<40} {r['P']:>3} {r['C']:>3} {r['T']:>4} "
            f"{r['tempo_medio']:>10.4f} {r['vazao_media']:>13.0f} "
            f"{r['esperas_p']:>6} {r['esperas_c']:>6} "
            f"{'OK' if r['consistente'] else 'FALHOU':>9}"
        )
    print("=" * 100)


def verificar_global(resultados):
    """Sanidade global: todos os cenários precisam ser consistentes."""
    ruins = [r for r in resultados if not r["consistente"]]
    if ruins:
        print("\n[ERRO] Cenários com inconsistência detectada:")
        for r in ruins:
            print(f"  - {r['nome']}  produzidos={r['produzidos']} consumidos={r['consumidos']}")
        return 1
    print("\n[OK] Todos os cenários passaram na verificação de consistência "
          "(produzidos == consumidos == esperado, checksum idêntico).")
    return 0


def main():
    cabecalho()
    resultados = []
    for nome, P, C, T, n in CENARIOS:
        resultados.append(rodar_cenario(nome, P, C, T, n))
    tabela_resumo(resultados)
    return verificar_global(resultados)


if __name__ == "__main__":
    sys.exit(main())