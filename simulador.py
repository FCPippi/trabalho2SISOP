"""
Simulador de Gerenciamento de Memória - TP2 de Sistemas Operacionais.

Como executar:
    python3 simulador.py
O programa pergunta, um por um, os parâmetros da seção 3 do enunciado.

==============================================================================
CLASSE Simulador - FLUXO (pseudocódigo) e classes que ela usa
==============================================================================
  main():
      memoria, arquivo, passo_a_passo <- configurar()   # perguntas ao usuário
          modo 1 -> Particoes(memoria, politica)   [particoes.py]
          modo 2 -> Buddy(memoria)                          [buddy.py]
          modo 3 -> Paginacao(memoria, pagina)              [paginacao.py]
      Simulador(memoria).executar(arquivo, passo_a_passo)

  Simulador.executar(arquivo):
      para cada linha do arquivo:
          ignora linha vazia
          comando <- separar_comando(linha)          # IN / OUT / ACC
          IN  -> memoria.entrar(id, tamanho)
          OUT -> memoria.sair(id)
          ACC -> memoria.acessar(id, endereco)
          imprime resultado + memoria.estado()
          atualiza estatísticas (admitidos, rejeitados, ocupação máx., fragmentação)
          se passo a passo: espera ENTER
      imprime resumo final

  Métodos que as 3 classes de memória têm em comum:
      entrar(id, tamanho)    -> (sucesso, mensagem)
      sair(id)               -> (sucesso, mensagem)
      acessar(id, endereco)  -> (sucesso, mensagem)
      estado()               -> lista de linhas de texto
      ocupado()              -> memória em uso
      fragmentacao()         -> modo 1: externa (livre - maior bloco); modos 2 e 3: interna total
==============================================================================
"""

import sys  # usado para encerrar o programa com sys.exit

from buddy import Buddy  # modo 2
from paginacao import Paginacao  # modo 3
from particoes import CIRCULAR_FIT, WORST_FIT, Particoes  # modo 1

ESPACO_INSUFICIENTE = "ESPAÇO INSUFICIENTE DE MEMÓRIA"  # mensagem usada para contar rejeições


def eh_potencia_de_2(numero):
    """
    Pseudocódigo:
        retorna numero > 0 e numero tem um único bit 1  (numero AND (numero-1) = 0)
    """
    return numero > 0 and (numero & (numero - 1)) == 0  # potência de 2 tem apenas um bit ligado


def separar_comando(linha):
    """
    Pseudocódigo:
        COMANDO <- texto antes do "("
        argumentos <- texto entre os parênteses, separado por ","
        ID <- 1º argumento; NUMERO <- 2º argumento como inteiro (só IN e ACC têm)
        retorna (COMANDO, ID, NUMERO)
    """
    comando, _, resto = linha.partition("(")  # separa o nome do comando do resto da linha
    argumentos = resto.rstrip(")").split(",")  # tira o ")" final e separa os argumentos
    id_processo = argumentos[0].strip()  # ID do processo (aceita letras ou números)
    numero = None  # OUT não tem segundo argumento
    if len(argumentos) > 1:  # IN e ACC têm tamanho/endereço
        numero = int(argumentos[1])  # converte o segundo argumento para inteiro
    return comando.strip(), id_processo, numero  # comando, ID e número


class Simulador:
    """Lê o arquivo de requisições e conduz a simulação (ver fluxo no topo)."""

    def __init__(self, memoria):
        """
        Pseudocódigo:
            guarda o objeto de memória e zera as estatísticas
        """
        self.memoria = memoria  # Particoes, Buddy ou Paginacao
        self.admitidos = 0  # quantidade de IN bem-sucedidos
        self.rejeitados = 0  # quantidade de IN rejeitados por falta de espaço
        self.ocupacao_maxima = 0  # maior memória ocupada observada
        self.soma_fragmentacao = 0  # soma da fragmentação após cada linha
        self.linhas_processadas = 0  # quantidade de linhas de comando processadas

    def executar_comando(self, linha):
        """
        Pseudocódigo:
            (comando, id, numero) <- separar_comando(linha)
            IN  -> memoria.entrar; conta admitido ou rejeitado por espaço
            OUT -> memoria.sair
            ACC -> memoria.acessar
            retorna mensagem
        """
        comando, id_processo, numero = separar_comando(linha)  # separa as partes da linha

        if comando == "IN":  # criação de processo
            sucesso, mensagem = self.memoria.entrar(id_processo, numero)  # tenta alocar
            if sucesso:  # alocou?
                self.admitidos += 1  # conta processo admitido
            elif mensagem == ESPACO_INSUFICIENTE:  # rejeitado por falta de espaço?
                self.rejeitados += 1  # conta processo rejeitado
        elif comando == "OUT":  # término de processo
            sucesso, mensagem = self.memoria.sair(id_processo)  # tenta liberar
        else:  # comando ACC
            sucesso, mensagem = self.memoria.acessar(id_processo, numero)  # tenta traduzir o endereço

        if sucesso:  # para operações bem-sucedidas
            mensagem = f"OK: {id_processo} {mensagem}"  # prefixa com OK e o ID
        return mensagem  # mensagem a ser exibida

    def atualizar_estatisticas(self):
        """
        Pseudocódigo:
            ocupacao_maxima <- max(ocupacao_maxima, memoria.ocupado())
            soma_fragmentacao += memoria.fragmentacao(); linhas += 1
        """
        self.ocupacao_maxima = max(self.ocupacao_maxima, self.memoria.ocupado())  # pico de ocupação
        self.soma_fragmentacao += self.memoria.fragmentacao()  # acumula para a média
        self.linhas_processadas += 1  # mais uma linha considerada na média

    def executar(self, caminho, passo_a_passo):
        """
        Pseudocódigo:
            para cada (numero, linha) do arquivo:
                se vazia: pula
                mensagem <- executar_comando(linha)
                imprime linha, mensagem e estado da memória
                atualizar_estatisticas()
                se passo a passo: espera ENTER
            imprimir_resumo()
        """
        with open(caminho, encoding="utf-8") as arquivo:  # abre o arquivo de requisições
            linhas = arquivo.readlines()  # lê todas as linhas

        for numero, linha in enumerate(linhas, start=1):  # percorre numerando a partir de 1
            texto = linha.strip()  # remove espaços e quebra de linha
            if not texto:  # linha vazia não é comando
                continue  # pula para a próxima

            mensagem = self.executar_comando(texto)  # executa o comando
            print(f"Linha {numero}: {texto}")  # mostra a linha lida
            print(f"  -> {mensagem}")  # mostra o resultado
            for linha_estado in self.memoria.estado():  # cada linha de estado da memória
                print(f"     {linha_estado}")  # mostra indentado
            print()  # linha em branco separando os passos

            self.atualizar_estatisticas()  # atualiza os números do resumo
            if passo_a_passo:  # modo passo a passo?
                input("[ENTER para continuar]")  # espera o usuário

        self.imprimir_resumo()  # mostra o resumo final

    def imprimir_resumo(self):
        """
        Pseudocódigo:
            media <- soma_fragmentacao / linhas (0 se não houve linhas)
            imprime admitidos, rejeitados, ocupação máxima (valor e %), fragmentação média
        """
        total = self.memoria.tamanho_memoria  # tamanho da memória para o percentual
        media = 0  # evita divisão por zero
        if self.linhas_processadas:  # houve ao menos uma linha?
            media = self.soma_fragmentacao / self.linhas_processadas  # média por linha
        if isinstance(self.memoria, Particoes):  # modo de partições variáveis?
            tipo = "externa"  # mede os espaços livres entre partições
        else:
            tipo = "interna"  # mede a sobra dentro dos blocos ou páginas
        percentual = 100.0 * self.ocupacao_maxima / total  # pico em porcentagem da memória

        print("=" * 60)  # separador visual
        print("RESUMO FINAL")  # título
        print(f"Processos admitidos: {self.admitidos}")  # IN bem-sucedidos
        print(f"Processos rejeitados por falta de espaço: {self.rejeitados}")  # IN rejeitados
        print(f"Ocupação máxima da memória: {self.ocupacao_maxima} de {total} ({percentual:.1f}%)")  # pico
        print(f"Fragmentação {tipo} média: {media:.2f}")  # média por linha
        print("=" * 60)  # separador visual


def configurar():
    """
    Pseudocódigo:
        pergunta o modo (1, 2 ou 3)
        pergunta a memória (potência de 2)
        modo 1: pergunta a política (1 = Worst-Fit, 2 = Circular-Fit) -> Particoes
        modo 2: Buddy
        modo 3: pergunta a página (potência de 2 e <= memória) -> Paginacao
        pergunta o arquivo e a execução (1 = passo a passo, 2 = contínuo)
        valor fora da regra: encerra com mensagem de erro
        retorna (memoria, arquivo, passo_a_passo)
    """
    modo = int(input("Modo (1 = partições variáveis, 2 = buddy, 3 = paginação): "))  # modo de operação
    if modo not in (1, 2, 3):  # só existem três modos
        sys.exit("ERRO: o modo deve ser 1, 2 ou 3")  # encerra

    tamanho_memoria = int(input("Tamanho da memória (potência de 2): "))  # tamanho da memória
    if not eh_potencia_de_2(tamanho_memoria):  # memória precisa ser potência de 2 em qualquer modo
        sys.exit("ERRO: o tamanho da memória deve ser uma potência de 2")  # encerra

    if modo == 1:  # partições variáveis
        politica = input("Política (1 = Worst-Fit, 2 = Circular-Fit): ").strip()  # política de alocação
        if politica == "1":  # Worst-Fit?
            memoria = Particoes(tamanho_memoria, WORST_FIT)  # cria memória Worst-Fit
        elif politica == "2":  # Circular-Fit?
            memoria = Particoes(tamanho_memoria, CIRCULAR_FIT)  # cria memória Circular-Fit
        else:  # nenhuma das duas
            sys.exit("ERRO: a política deve ser 1 (Worst-Fit) ou 2 (Circular-Fit)")  # encerra
    elif modo == 2:  # buddy
        memoria = Buddy(tamanho_memoria)  # cria memória buddy
    else:  # paginação
        tamanho_pagina = int(input("Tamanho da página (potência de 2): "))  # tamanho da página
        if not eh_potencia_de_2(tamanho_pagina) or tamanho_pagina > tamanho_memoria:  # fora da regra?
            sys.exit("ERRO: o tamanho da página deve ser potência de 2 e <= memória")  # encerra
        memoria = Paginacao(tamanho_memoria, tamanho_pagina)  # cria memória paginada

    arquivo = input("Arquivo de requisições: ").strip()  # caminho do arquivo
    execucao = input("Execução (1 = passo a passo, 2 = contínuo): ").strip()  # modo de execução
    if execucao not in ("1", "2"):  # só existem duas formas de execução
        sys.exit("ERRO: a execução deve ser 1 (passo a passo) ou 2 (contínuo)")  # encerra
    passo_a_passo = execucao == "1"  # 1 = espera ENTER a cada linha
    return memoria, arquivo, passo_a_passo  # devolve o que a simulação precisa


def main():
    """
    Pseudocódigo:
        memoria, arquivo, passo_a_passo <- configurar()
        Simulador(memoria).executar(arquivo, passo_a_passo)
    """
    memoria, arquivo, passo_a_passo = configurar()  # pergunta os parâmetros ao usuário
    Simulador(memoria).executar(arquivo, passo_a_passo)  # roda a simulação


if __name__ == "__main__":  # só executa quando chamado diretamente (não ao importar)
    main()  # ponto de entrada do programa
