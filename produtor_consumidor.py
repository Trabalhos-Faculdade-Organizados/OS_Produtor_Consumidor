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
   Solução do problema clássico Produtor/Consumidor com:
     * P threads produtoras   (configurável: --produtores)
     * C threads consumidoras (configurável: --consumidores)
     * Buffer compartilhado de capacidade T (configurável: --buffer)

 SINCRONIZAÇÃO (monitor com variável de condição)
   Foi usado um MONITOR: objeto `threading.Condition`, que embute
   um Lock (exclusão mútua) + uma variável de condição (espera/aviso).

     * Produtor  : espera enquanto o buffer está CHEIO  -> cond.wait()
     * Consumidor: espera enquanto o buffer está VAZIO  -> cond.wait()
     * Após inserir/remover -> cond.notify_all() acorda a outra classe.

   Observação: notify_all() é a versão mais simples e segura (evita que
   um consumidor "roube" o aviso destinado a outro consumidor). A
   variante com notify() exigiria DUAS variáveis de condição separadas
   ("nao_cheio" e "nao_vazio") para ser 100% correta.

   Todas as leituras/escritas do buffer e dos contadores acontecem
   dentro do `with self.cond:`  =>  região crítica protegida.

   Alternativa equivalente (também aceita pelo enunciado): semáforos
     mutex  = Semaphore(1)      # exclusão mútua
     vazias = Semaphore(T)      # vagas livres
     cheias = Semaphore(0)      # itens disponíveis

 FONTES DE CONSULTA / INSPIRAÇÃO
   [1] Silberschatz, Galvin, Gagne. Fundamentos de Sistemas Operacionais.
   [2] Documentação oficial do módulo threading (Python 3):
       https://docs.python.org/3/library/threading.html
   [3] Allen B. Downey. The Little Book of Semaphores.
   [4] Material de aula da disciplina.
=====================================================================
"""

import argparse
import random
import threading
import time
from collections import deque

# ---------------------------------------------------------------------------
# 1 RECURSO COMPARTILHADO: buffer limitado + sincronização
# ---------------------------------------------------------------------------
class BufferCompartilhado:
    """Buffer de capacidade T protegido por um monitor (Lock + Condition)."""

    def __init__(self, capacidade: int):
        if capacidade < 1:
            raise ValueError("A capacidade do buffer deve ser >= 1")
        self.capacidade = capacidade
        self.itens = deque()                       # fila FIFO (ordem de chegada)
        self.cond = threading.Condition()          # <-- o monitor

        # Estatísticas (sempre acessadas com self.cond adquirido)
        self.total_produzido = 0
        self.total_consumido = 0
        self.ocupacao_maxima = 0
        self.esperas_produtor = 0                  # nº de vezes que produtor dormiu
        self.esperas_consumidor = 0                # nº de vezes que consumidor dormiu
        self.encerrado = False                     # True quando não há mais produção

    # ----------------------- lado PRODUTOR -----------------------
    def inserir(self, item):
        """Insere um item; bloqueia a thread se o buffer estiver cheio."""
        with self.cond:                            # adquire o Lock (entrada na RC)
            while len(self.itens) >= self.capacidade:
                self.esperas_produtor += 1
                self.cond.wait()                   # libera o Lock e dorme
            self.itens.append(item)
            if len(self.itens) > self.ocupacao_maxima:
                self.ocupacao_maxima = len(self.itens)
            self.total_produzido += 1
            self.cond.notify_all()                 # acorda consumidores

    # ---------------------- lado CONSUMIDOR ----------------------
    def remover(self):
        """Remove um item; bloqueia a thread se o buffer estiver vazio.
           Retorna None quando a produção terminou e o buffer esvaziou."""
        with self.cond:
            while not self.itens:
                if self.encerrado:
                    return None                    # condição de término
                self.esperas_consumidor += 1
                self.cond.wait()                   # libera o Lock e dorme
            item = self.itens.popleft()
            self.total_consumido += 1
            self.cond.notify_all()                 # acorda produtores
            return item

    # ----------------------- encerramento ------------------------
    def finalizar(self):
        """Chamado pela thread principal quando todos os produtores terminaram."""
        with self.cond:
            self.encerrado = True
            self.cond.notify_all()


# ---------------------------------------------------------------------------
# 2 THREADS
# ---------------------------------------------------------------------------
def thread_produtora(pid, buffer, itens_por_produtor, custo, verbose):
    """Produz `itens_por_produtor` itens identificados por (pid, sequência)."""
    for seq in range(itens_por_produtor):
        # Simula o tempo gasto para PRODUZIR o item (fora da região crítica!)
        time.sleep(random.uniform(0, custo))
        item = (pid, seq)
        buffer.inserir(item)
        if verbose:
            print(f"[P{pid}] produziu {item} | buffer={len(buffer.itens)}")


def thread_consumidora(cid, buffer, custo, resultados, verbose):
    """Consome itens até o buffer sinalizar o fim da produção."""
    consumidos = 0
    checksum = 0                                   # soma de controle (consistência)
    while True:
        item = buffer.remover()
        if item is None:
            break
        pid, seq = item
        checksum += pid * 100_000 + seq
        consumidos += 1
        if verbose:
            print(f"      [C{cid}] consumiu {item} | buffer={len(buffer.itens)}")
        # Simula o tempo gasto para PROCESSAR o item (fora da região crítica!)
        time.sleep(random.uniform(0, custo))
    resultados[cid] = (consumidos, checksum)


# ---------------------------------------------------------------------------
# 3 ORQUESTRAÇÃO DE UM EXPERIMENTO
# ---------------------------------------------------------------------------
def executar(P, C, T, itens_por_produtor=100, custo=0.0005, verbose=False):
    """Executa um cenário completo e devolve um dicionário de métricas."""
    buffer = BufferCompartilhado(T)
    resultados = [None] * C

    produtores = [
        threading.Thread(
            target=thread_produtora,
            args=(i, buffer, itens_por_produtor, custo, verbose),
            name=f"Produtor-{i}",
        )
        for i in range(P)
    ]
    consumidores = [
        threading.Thread(
            target=thread_consumidora,
            args=(i, buffer, custo, resultados, verbose),
            name=f"Consumidor-{i}",
        )
        for i in range(C)
    ]

    t_inicio = time.perf_counter()
    for t in produtores:
        t.start()
    for t in consumidores:
        t.start()

    for t in produtores:          # espera todos os produtores terminarem
        t.join()
    buffer.finalizar()            # avisa os consumidores: "não vem mais nada"
    for t in consumidores:        # espera o buffer ser esvaziado
        t.join()
    t_fim = time.perf_counter()

    # ------------------- verificação de consistência -------------------
    esperado = P * itens_por_produtor
    checksum_esperado = sum(
        pid * 100_000 + seq for pid in range(P) for seq in range(itens_por_produtor)
    )
    checksum_obtido = sum(r[1] for r in resultados)
    consistente = (
        buffer.total_produzido == esperado
        and buffer.total_consumido == esperado
        and checksum_obtido == checksum_esperado
    )

    tempo_total = t_fim - t_inicio
    return {
        "P": P,
        "C": C,
        "T": T,
        "itens_por_produtor": itens_por_produtor,
        "produzidos": buffer.total_produzido,
        "consumidos": buffer.total_consumido,
        "ocupacao_maxima": buffer.ocupacao_maxima,
        "esperas_produtor": buffer.esperas_produtor,
        "esperas_consumidor": buffer.esperas_consumidor,
        "tempo_s": tempo_total,
        "vazao": esperado / tempo_total if tempo_total > 0 else 0.0,
        "consistente": consistente,
    }


# ---------------------------------------------------------------------------
# 4 INTERFACE DE LINHA DE COMANDO
# ---------------------------------------------------------------------------
def main():
    p = argparse.ArgumentParser(
        description="Produtor x Consumidor (multithreading com monitor)"
    )
    p.add_argument("-P", "--produtores", type=int, default=10)
    p.add_argument("-C", "--consumidores", type=int, default=10)
    p.add_argument("-T", "--buffer", type=int, default=10,
                   help="capacidade do buffer compartilhado")
    p.add_argument("-n", "--itens", type=int, default=100,
                   help="itens produzidos por cada produtor")
    p.add_argument("--custo", type=float, default=0.0005,
                   help="tempo máximo (s) para produzir/consumir um item")
    p.add_argument("-v", "--verbose", action="store_true",
                   help="imprime cada produção/consumo (use com poucos itens)")
    a = p.parse_args()

    r = executar(a.produtores, a.consumidores, a.buffer,
                 a.itens, a.custo, a.verbose)

    print("\n===== RESULTADO DO EXPERIMENTO =====")
    print(f"Produtores (P)........: {r['P']}")
    print(f"Consumidores (C)......: {r['C']}")
    print(f"Capacidade do buffer..: {r['T']}")
    print(f"Itens por produtor....: {r['itens_por_produtor']}")
    print(f"Total produzido.......: {r['produzidos']}")
    print(f"Total consumido.......: {r['consumidos']}")
    print(f"Ocupação máxima.......: {r['ocupacao_maxima']}")
    print(f"Esperas de produtores.: {r['esperas_produtor']}")
    print(f"Esperas de consumidor.: {r['esperas_consumidor']}")
    print(f"Tempo total (s).......: {r['tempo_s']:.4f}")
    print(f"Vazão (itens/s).......: {r['vazao']:.0f}")
    print(f"Consistência dos dados: {'OK' if r['consistente'] else 'FALHOU'}")


if __name__ == "__main__":
    main()