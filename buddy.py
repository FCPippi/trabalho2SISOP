"""
Modo 2 - Sistema Buddy.

==============================================================================
CLASSE Buddy - FLUXO (pseudocódigo)
==============================================================================
  Estruturas:
      livres    : lista de blocos livres (endereco, tamanho)
      alocados  : dicionário pid -> (endereco, tamanho_bloco, tamanho_pedido)

  criar(tamanho_memoria):                     # tamanho é potência de 2
      livres <- [ (0, tamanho_memoria) ]

  entrar(pid, tam):                           # comando IN
      se pid já alocado -> "ERRO: PROCESSO JÁ EXISTE"
      k <- menor potência de 2 >= tam
      bloco <- menor bloco livre com tamanho >= k (empate: menor endereço)
      se não há -> "ESPAÇO INSUFICIENTE DE MEMÓRIA"
      enquanto tamanho do bloco > k:
          divide ao meio; metade DIREITA vira livre; continua com a ESQUERDA
      aloca o bloco para pid; frag. interna do processo = k - tam

  sair(pid):                                  # comando OUT
      se pid não existe -> "ERRO: PROCESSO NÃO ENCONTRADO"
      bloco <- bloco de pid
      repete: buddy <- endereco XOR tamanho
              se buddy livre e de mesmo tamanho: junta (endereço = menor, tamanho x2)
              senão: para
      insere bloco resultante em livres

  acessar(): ignorado neste modo (apenas aviso)
  estado(): blocos livres + total, mapa e fragmentação interna total

  Classes usadas: nenhuma outra do projeto; é usada por simulador.py (Simulador).
==============================================================================
"""


def proxima_potencia_de_2(n):
    """
    Pseudocódigo:
        p <- 1
        enquanto p < n: p <- p * 2
        retorna p
    """
    p = 1  # começa na menor potência de 2
    while p < n:  # enquanto ainda não comporta n
        p *= 2  # dobra
    return p  # menor potência de 2 >= n


class Buddy:
    """Simula memória com o sistema buddy (ver fluxo no topo do arquivo)."""

    def __init__(self, tamanho_memoria):
        """
        Pseudocódigo:
            livres <- [(0, tamanho_memoria)]; alocados <- vazio
        """
        self.tamanho_memoria = tamanho_memoria  # tamanho total (potência de 2)
        self.livres = [(0, tamanho_memoria)]  # no início há um único bloco livre
        self.alocados = {}  # pid -> (endereco, tamanho_do_bloco, tamanho_pedido)

    def entrar(self, pid, tam):
        """
        Pseudocódigo:
            se pid em alocados: erro "já existe"
            k <- próxima potência de 2 de tam
            candidatos <- livres com tamanho >= k
            se vazio: "ESPAÇO INSUFICIENTE DE MEMÓRIA"
            (end, t) <- candidato de menor tamanho; empate: menor endereço
            remove (end, t) de livres
            enquanto t > k:
                t <- t / 2
                adiciona (end + t, t) em livres   # metade direita fica livre
            alocados[pid] <- (end, k, tam)
        """
        if pid in self.alocados:  # já existe processo com esse ID?
            return False, "ERRO: PROCESSO JÁ EXISTE"  # rejeita duplicado

        k = proxima_potencia_de_2(tam)  # tamanho do bloco necessário
        candidatos = [bloco for bloco in self.livres if bloco[1] >= k]  # blocos livres que comportam k
        if not candidatos:  # nenhum bloco serve?
            return False, "ESPAÇO INSUFICIENTE DE MEMÓRIA"  # processo rejeitado

        endereco, tamanho_bloco = min(
            candidatos, key=lambda bloco: (bloco[1], bloco[0])
        )  # menor tamanho; empate pelo menor endereço
        self.livres.remove((endereco, tamanho_bloco))  # o bloco escolhido deixa de estar livre

        while tamanho_bloco > k:  # bloco ainda é maior que o necessário?
            tamanho_bloco //= 2  # divide ao meio
            self.livres.append((endereco + tamanho_bloco, tamanho_bloco))  # a metade direita (buddy) fica livre

        self.alocados[pid] = (endereco, k, tam)  # a metade esquerda é do processo
        fim = endereco + k - 1  # último endereço do bloco alocado
        return True, f"bloco de {k} em [{endereco}..{fim}], frag. interna {k - tam}"  # sucesso

    def sair(self, pid):
        """
        Pseudocódigo:
            se pid não está em alocados: erro "não encontrado"
            (end, t) <- bloco de pid; remove pid
            repete:
                buddy <- end XOR t
                se t < tamanho_memoria e (buddy, t) está livre:
                    remove buddy de livres; end <- min(end, buddy); t <- 2t
                senão: sai do laço
            adiciona (end, t) em livres
        """
        if pid not in self.alocados:  # processo não está na memória?
            return False, "ERRO: PROCESSO NÃO ENCONTRADO"  # erro de OUT

        endereco, tamanho_bloco, _ = self.alocados.pop(pid)  # retira o processo e pega seu bloco

        while tamanho_bloco < self.tamanho_memoria:  # o bloco inteiro da memória não tem buddy
            buddy = endereco ^ tamanho_bloco  # endereço do buddy: inverte o bit correspondente ao tamanho
            if (buddy, tamanho_bloco) not in self.livres:  # buddy não está livre (ou foi dividido)?
                break  # não dá para juntar; para a coalescência
            self.livres.remove((buddy, tamanho_bloco))  # o buddy deixa de ser um bloco separado
            endereco = min(endereco, buddy)  # o bloco unido começa no menor dos dois endereços
            tamanho_bloco *= 2  # o bloco unido tem o dobro do tamanho

        self.livres.append((endereco, tamanho_bloco))  # insere o bloco final (já coalescido) como livre
        fim = endereco + tamanho_bloco - 1  # último endereço do bloco resultante
        return True, f"liberado; bloco livre resultante [{endereco}..{fim}]({tamanho_bloco})"  # sucesso

    def acessar(self, pid, endereco):
        """
        Pseudocódigo:
            retorna aviso: ACC não se aplica ao modo 2
        """
        return False, "AVISO: ACC ignorado no modo 2 (buddy)"  # comando ignorado

    def ocupado(self):
        """
        Pseudocódigo:
            retorna soma dos tamanhos dos blocos alocados (inclui frag. interna)
        """
        return sum(tamanho_bloco for _, tamanho_bloco, _ in self.alocados.values())  # memória em blocos alocados

    def fragmentacao(self):
        """
        Pseudocódigo:
            retorna soma de (tamanho do bloco - tamanho pedido) dos processos
        """
        return sum(tamanho_bloco - pedido for _, tamanho_bloco, pedido in self.alocados.values())  # fragmentação interna total

    def estado(self):
        """
        Pseudocódigo:
            ordena livres por endereço e monta texto "[ini..fim](tam)"
            mapa <- livres + alocados, ordenados por endereço
            retorna linhas: livres + total, mapa, fragmentação interna total
        """
        livres = sorted(self.livres)  # blocos livres em ordem de endereço
        texto_livres = []  # texto de cada livre
        for endereco, tamanho_bloco in livres:  # percorre os blocos livres
            fim = endereco + tamanho_bloco - 1  # último endereço do bloco
            texto_livres.append(f"[{endereco}..{fim}]({tamanho_bloco})")  # formato [início..fim](tamanho)

        blocos = [(endereco, tamanho_bloco, "livre") for endereco, tamanho_bloco in livres]  # blocos livres do mapa
        for pid, (endereco, tamanho_bloco, pedido) in self.alocados.items():  # cada processo alocado
            blocos.append((endereco, tamanho_bloco, f"{pid}:{pedido}/{tamanho_bloco}"))  # rótulo "ID:pedido/bloco"
        blocos.sort()  # ordena o mapa por endereço

        mapa = []  # texto de cada bloco do mapa
        for endereco, tamanho_bloco, rotulo in blocos:  # percorre o mapa já ordenado
            fim = endereco + tamanho_bloco - 1  # último endereço do bloco
            mapa.append(f"[{endereco}..{fim} {rotulo}]")  # formato [início..fim rótulo]

        total_livre = sum(tamanho_bloco for _, tamanho_bloco in livres)  # soma dos tamanhos livres
        texto = " | ".join(texto_livres) or "nenhum"  # junta os livres; "nenhum" se a lista estiver vazia
        linhas = []  # linhas de saída
        linhas.append(f"Blocos livres: {texto}  (total de blocos: {len(livres)}, total livre: {total_livre})")  # livres
        linhas.append(f"Mapa: {' '.join(mapa)}")  # mapa da memória
        linhas.append(f"Fragmentação interna total: {self.fragmentacao()}")  # fragmentação interna
        return linhas  # devolve para o simulador imprimir
