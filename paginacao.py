"""
Modo 3 - Paginação simples.

==============================================================================
CLASSE Paginacao - FLUXO (pseudocódigo)
==============================================================================
  Estruturas:
      frames    : lista com num_frames posições; cada uma = None (livre)
                  ou (id_processo, página)
      processos : dicionário id_processo -> {"tamanho": tamanho, "tabela": [frame da pág 0, 1, ...]}

  criar(tamanho_memoria, tamanho_pagina):
      num_frames <- tamanho_memoria / tamanho_pagina
      frames <- todos livres

  entrar(id_processo, tamanho):                         # comando IN
      se id_processo existe -> "ERRO: PROCESSO JÁ EXISTE"
      paginas_necessarias <- teto(tamanho / tamanho_pagina)
      livres <- índices dos frames livres (ordem crescente)
      se |livres| < paginas_necessarias -> "ESPAÇO INSUFICIENTE DE MEMÓRIA"
      página i vai para livres[i]  (frames NÃO precisam ser contíguos)
      frag. interna do processo = paginas_necessarias * tamanho_pagina - tamanho

  sair(id_processo):                                # comando OUT
      se id_processo não existe -> "ERRO: PROCESSO NÃO ENCONTRADO"
      libera todos os frames da tabela de id_processo

  acessar(id_processo, endereco):                   # comando ACC
      se id_processo não existe -> "ERRO: PROCESSO NÃO ENCONTRADO"
      se endereco >= tamanho -> "ERRO: ENDEREÇO INVÁLIDO"
      página <- endereco div tamanho_pagina; deslocamento <- endereco mod tamanho_pagina
      físico <- tabela[página] * tamanho_pagina + deslocamento

  estado(): frames livres + total, mapa, tabela de páginas do processo
            envolvido no comando e fragmentação interna total

  Classes usadas: nenhuma outra do projeto; é usada por simulador.py (Simulador).
==============================================================================
"""


class Paginacao:
    """Simula memória com paginação simples (ver fluxo no topo do arquivo)."""

    def __init__(self, tamanho_memoria, tamanho_pagina):
        """
        Pseudocódigo:
            num_frames <- tamanho_memoria / tamanho_pagina
            frames <- [livre] * num_frames; processos <- vazio
        """
        self.tamanho_memoria = tamanho_memoria  # tamanho total da memória
        self.tamanho_pagina = tamanho_pagina  # tamanho de página = tamanho de frame
        self.num_frames = tamanho_memoria // tamanho_pagina  # quantidade de frames físicos
        self.frames = [None] * self.num_frames  # None = frame livre; senão (id_processo, página)
        self.processos = {}  # id_processo -> {"tamanho": tamanho, "tabela": lista de frames}
        self.ultimo_id = None  # processo envolvido no último comando (para mostrar a tabela)

    def entrar(self, id_processo, tamanho):
        """
        Pseudocódigo:
            ultimo_id <- id_processo
            se id_processo existe: erro "já existe"
            paginas_necessarias <- teto(tamanho / tamanho_pagina)
            livres <- frames livres em ordem crescente
            se |livres| < paginas_necessarias: "ESPAÇO INSUFICIENTE DE MEMÓRIA"
            tabela <- primeiros paginas_necessarias frames livres
            para cada página i: frames[tabela[i]] <- (id_processo, i)
            processos[id_processo] <- {tamanho, tabela}
        """
        self.ultimo_id = id_processo  # este é o processo envolvido no comando
        if id_processo in self.processos:  # ID já está na memória?
            return False, "ERRO: PROCESSO JÁ EXISTE"  # rejeita duplicado

        paginas_necessarias = (tamanho + self.tamanho_pagina - 1) // self.tamanho_pagina  # teto(tamanho / página) só com inteiros
        livres = [frame for frame in range(self.num_frames) if self.frames[frame] is None]  # frames livres, menor índice primeiro
        if len(livres) < paginas_necessarias:  # não há frames livres suficientes?
            return False, "ESPAÇO INSUFICIENTE DE MEMÓRIA"  # processo rejeitado

        tabela = livres[:paginas_necessarias]  # usa os frames livres de menor índice
        for pagina, frame in enumerate(tabela):  # para cada página do processo
            self.frames[frame] = (id_processo, pagina)  # o frame passa a guardar essa página
        self.processos[id_processo] = {"tamanho": tamanho, "tabela": tabela}  # registra o processo e sua tabela de páginas

        sobra = paginas_necessarias * self.tamanho_pagina - tamanho  # sobra na última página
        return True, f"{paginas_necessarias} página(s) nos frames {tabela}, frag. interna {sobra}"  # sucesso

    def sair(self, id_processo):
        """
        Pseudocódigo:
            ultimo_id <- id_processo
            se id_processo não existe: erro "não encontrado"
            para cada frame da tabela de id_processo: frames[frame] <- livre
            remove id_processo de processos
        """
        self.ultimo_id = id_processo  # processo envolvido no comando
        if id_processo not in self.processos:  # processo não existe?
            return False, "ERRO: PROCESSO NÃO ENCONTRADO"  # erro de OUT

        tabela = self.processos.pop(id_processo)["tabela"]  # remove o processo e pega seus frames
        for frame in tabela:  # percorre os frames que ele usava
            self.frames[frame] = None  # libera o frame
        return True, f"frames liberados {tabela}"  # sucesso

    def acessar(self, id_processo, endereco):
        """
        Pseudocódigo:
            ultimo_id <- id_processo
            se id_processo não existe: erro "não encontrado"        (checado primeiro)
            se endereco >= tamanho: erro "endereço inválido"
            pagina <- endereco div tamanho_pagina
            deslocamento <- endereco mod tamanho_pagina
            frame <- tabela[pagina]
            endereco_fisico <- frame * tamanho_pagina + deslocamento
        """
        self.ultimo_id = id_processo  # processo envolvido no comando
        if id_processo not in self.processos:  # processo não existe?
            return False, "ERRO: PROCESSO NÃO ENCONTRADO"  # erro de ACC (vem antes do endereço)

        processo = self.processos[id_processo]  # dados do processo
        if endereco >= processo["tamanho"]:  # endereço além do fim do processo?
            return False, "ERRO: ENDEREÇO INVÁLIDO"  # erro de ACC

        pagina = endereco // self.tamanho_pagina  # número da página lógica
        deslocamento = endereco % self.tamanho_pagina  # deslocamento dentro da página
        frame = processo["tabela"][pagina]  # frame físico onde está a página
        endereco_fisico = frame * self.tamanho_pagina + deslocamento  # endereço físico final
        return True, f"página {pagina}, deslocamento {deslocamento}, frame {frame} -> endereço físico {endereco_fisico}"  # sucesso

    def ocupado(self):
        """
        Pseudocódigo:
            retorna (número de frames ocupados) * tamanho_pagina
        """
        frames_ocupados = 0  # quantidade de frames que têm páginas
        for conteudo in self.frames:  # percorre todos os frames da memória
            if conteudo is not None:  # o frame pertence a algum processo?
                frames_ocupados += 1  # conta esse frame como ocupado
        return frames_ocupados * self.tamanho_pagina  # tamanho dos frames ocupados em posições

    def fragmentacao(self):
        """
        Pseudocódigo:
            para cada processo: soma (páginas * tamanho_pagina - tamanho)
        """
        total = 0  # frag. interna total
        for processo in self.processos.values():  # percorre os processos na memória
            total += len(processo["tabela"]) * self.tamanho_pagina - processo["tamanho"]  # sobra da última página dele
        return total  # devolve a soma

    def estado(self):
        """
        Pseudocódigo:
            linha 1: frames livres e total
            linha 2: mapa "frame:id_processo/página" ou "frame:livre"
            linha 3: tabela de páginas do processo envolvido (se ele existir)
            linha 4: fragmentação interna total
        """
        livres = [frame for frame in range(self.num_frames) if self.frames[frame] is None]  # índices dos frames livres
        mapa = []  # textos do mapa
        for frame, conteudo in enumerate(self.frames):  # percorre todos os frames
            if conteudo is None:  # frame livre?
                mapa.append(f"[{frame}: livre]")  # mostra como livre
            else:  # frame ocupado
                dono, pagina = conteudo  # processo e página guardados no frame
                mapa.append(f"[{frame}: {dono}/p{pagina}]")  # mostra processo e página

        texto_livres = ", ".join(str(frame) for frame in livres) or "nenhum"  # junta os livres; "nenhum" se vazio
        linhas = []  # linhas de saída
        linhas.append(f"Frames livres: {texto_livres}  (total: {len(livres)})")  # livres
        linhas.append(f"Mapa: {' '.join(mapa)}")  # mapa dos frames

        if self.ultimo_id in self.processos:  # o processo envolvido ainda está na memória?
            tabela = self.processos[self.ultimo_id]["tabela"]  # sua tabela de páginas
            pares = [f"p{pagina}->f{frame}" for pagina, frame in enumerate(tabela)]  # pares página -> frame
            linhas.append(f"Tabela de páginas de {self.ultimo_id}: {' '.join(pares)}")  # mostra a tabela
        else:  # processo não está (foi removido, rejeitado ou nunca existiu)
            linhas.append(f"Tabela de páginas de {self.ultimo_id}: (processo não está na memória)")  # avisa

        linhas.append(f"Fragmentação interna total: {self.fragmentacao()}")  # fragmentação interna
        return linhas  # devolve para o simulador imprimir
