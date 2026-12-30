import pdfplumber
import pandas as pd
import re

DESPESAS = {
    "SALÃO DE FESTA": "Salão de Festa"
}

DESPESAS_IGNORADAS = {
   "MULTAS INFRAÇÕES": "Multa não faz parte da aquisição" 
}

def converter_valor(valor):
    return float(valor.replace(".", "").replace(",", "."))


def novo_apartamento():
    return {
        "Bloco": "",
        "Unidade": "",
        "Cota do mês": None,
        "Salão de Festa": None
    }

def gerar_apartamentos():

    apartamentos = []

    for bloco in range(1,8):

        for andar in range(1,5):

            for numero in range(1,9):

                apartamento = novo_apartamento()

                apartamento["Bloco"] = bloco
                apartamento["Unidade"] = andar * 100 + numero

                apartamentos.append(apartamento)

    return apartamentos

def preencher_cota(linha, apartamentos):

    resultado = re.search(
        r"COTA CONDOMINIAL\s+(?:R\$\s*)?([\d.]+,\d{2})",
        linha,
        re.IGNORECASE
    )

    if resultado:
        valor = converter_valor(resultado.group(1))

        for apartamento in apartamentos:
            apartamento["Cota do mês"] = valor

def aplicar_isencao(linha, apartamentos):

    resultado = re.search(
      r"UNIDADE\s+(\d+)-(\d+)\s+ISENTA DE COTA",
      linha,
      re.IGNORECASE  
    )

    if resultado:
        unidade = int(resultado.group(1))
        bloco = int(resultado.group(2))

        for apartamento in apartamentos:

            if apartamento["Bloco"] == bloco and apartamento["Unidade"] == unidade:

                apartamento["Cota do mês"] = None
                break

def preencher_despesas(apartamentos, lancamentos_pdf):

    lancamentos_processados = []
    novas_despesas = set()

    for lancamento in lancamentos_pdf:

        descricao = lancamento["Despesa"]
        bloco = lancamento["Bloco"]
        unidade = lancamento["Unidade"]
        valor = lancamento["Valor"]

        #Não processa cobranças sem descrição
        if not descricao:
            continue

        #Ignora despesas que não fazem parte da aquisição
        if any(
            ignorada in descricao.upper()
            for ignorada in DESPESAS_IGNORADAS
        ):
            continue

        #Padroniza despesas conhecidas
        despesa = DESPESAS.get(descricao.upper(), descricao)

        for apartamento in apartamentos:

            #localiza o apartamento correspondente
            if (
                apartamento["Bloco"] == bloco
                and apartamento["Unidade"] == unidade
            ):

                #Registra despesas novas sem duplicidade
                if descricao.upper() not in DESPESAS:
                    novas_despesas.add(despesa)

                #Cria a coluna ou acumula o valor existente
                apartamento[despesa] = (
                    apartamento.get(despesa) or 0
                ) + valor

                #Registra a cobrança para validar a cobertura
                lancamentos_processados.append({
                    **lancamento,
                    "Despesa": despesa
                })

                break

    return lancamentos_processados, sorted(novas_despesas)

def remover_sem_cobranca(apartamentos):

    apartamentos_validos = []

    for apartamento in apartamentos:

        for chave, valor in apartamento.items():

            if chave in ("Bloco", "Unidade"):
                continue

            if valor is not None and valor != 0:
                apartamentos_validos.append(apartamento)
                break

    return apartamentos_validos

def calcular_totais(apartamentos):

    #Dicionario responsavel por armazenar os totais de cada despesa
    totais = {}

    #Percorre os apartamentos
    for apartamento in apartamentos:

        #Percorre as chaves e os valores de cada apartamento
        for chave, valor in apartamento.items():

            #Ignora os campos de identificação da unidade
            if chave in("Bloco", "Unidade"):
                continue

            #Verifica se a despesa possui algum valor preenchido
            if valor is not None:

                #Acumula o valor de despesa.
                #Caso a chave ainda não exista, inicia com zero
                totais[chave] = totais.get(chave, 0) + valor

    #Retorna o dicionário com os totais consolidados
    return totais

def extrair_jardim_marambaia(caminho_pdf):

    apartamentos = gerar_apartamentos()
    linhas = []

    #Extrai todas as linhas do PDF
    with pdfplumber.open(caminho_pdf) as pdf:
        for pagina in pdf.pages:

            texto = pagina.extract_text()

            if not texto:
                continue

            linhas.extend(texto.splitlines())

    #Identifica as cobranças existentes no PDF
    lancamentos_pdf = identificar_lancamentos(linhas)
    cobrancas_gerais = identificar_cobrancas_gerais(linhas)

    #Identifica as cobranças que devem ser ignoradas
    lancamentos_ignorados = identificar_ignorados(
        lancamentos_pdf
    )

    #Prenche a cota condominla
    for linha in linhas:
        preencher_cota(linha, apartamentos)

    #Aplica as isenções de cota
    for linha in linhas:
        aplicar_isencao(linha, apartamentos)

    #Processa as despesas individuais
    lancamentos_processados, novas_individuais = (
        preencher_despesas(
            apartamentos,
            lancamentos_pdf
        )
    )

    #Processa as despesas gerais
    cobrancas_processadas, novas_gerais = (
        preencher_cobrancas_gerais(
            apartamentos,
            cobrancas_gerais
        )
    )

    #Reune as novas despesas sem duplicidade
    novas_despesas = sorted(
        set(novas_individuais + novas_gerais)
    )

    #Verifca se todas as cobranças foram tratadas
    pendencias = validar_cobertura(
        lancamentos_pdf,
        lancamentos_processados,
        lancamentos_ignorados,
        cobrancas_gerais,
        cobrancas_processadas
    )

    #Remove apartamentos sem nenhuma cobrança
    apartamentos = remover_sem_cobranca(apartamentos)

    #Calcula os totais das despesas
    totais_calculados = calcular_totais(apartamentos)

    #Gera o DataFrame dinamicamente
    df = pd.DataFrame(apartamentos)

    return (
        df,
        totais_calculados,
        pendencias,
        novas_despesas
    )

def identificar_lancamentos(linhas):

    lancamentos = []
    despesa_atual = None

    #Identifica unidade, bloco e valor
    padrao = re.compile(
      r"(?<!\d)(\d{3})(?:\s*-\s*|\s+)(\d{2})"
      r"\s+R\$\s*([\d.]+,\d{2})\s*$"  
    )

    #Controla a seção de cobrança individuais
    dentro_secao = False

    for numero_linha, linha in enumerate(linhas, start=1):

        texto  = linha.upper()

        #Identifica o inicio da seção
        if "COBRANÇAS DE LANÇAMENTO" in texto:
            dentro_secao = True
            despesa_atual = None
            continue

        #Identifica o fim da seção
        if texto.startswith("OBS:"):
            dentro_secao = False
            despesa_atual = None
            continue

        if not dentro_secao:
            continue

        #Identifica a descrição de reservas
        descricao = re.search(
           r"Reserva Área de Lazer\s*-\s*([^(]+)",
           linha,
           re.IGNORECASE 
        )

        if descricao:
            despesa_atual = descricao.group(1).strip()

        #Procura uma cobrança na linha
        resultado = padrao.search(linha)

        if resultado:

            #Recupera a descrição de cobranças
            # que aparecem em uma unica linha
            if despesa_atual is None:

                descricao = linha[:resultado.start()].strip()

                despesa_atual = descricao or None

            #Armazena a cobrança identificada
            lancamentos.append({
                "Linha": numero_linha,
                "Bloco": int(resultado.group(2)),
                "Unidade": int(resultado.group(1)),
                "Despesa": despesa_atual,
                "Valor": converter_valor(resultado.group(3)),
                "Texto original": linha
            })

            #Limpa a descrição para a proxima cobrança
            despesa_atual = None

    return lancamentos

def identificar_ignorados(lancamentos_pdf):
    lancamentos_ignorados = []

    # Percorre todas as cobranças identificadas no PDF
    for lancamento in lancamentos_pdf:

        texto = lancamento["Texto original"].upper()

        # Verifica as exceções cadastradas
        for descricao, motivo in DESPESAS_IGNORADAS.items():

            if descricao in texto:

                # Copia os dados do lançamento
                ignorado = lancamento.copy()

                # Registra o motivo da exclusão
                ignorado["Motivo"] = motivo

                lancamentos_ignorados.append(ignorado)

                break

    return lancamentos_ignorados

def identificar_cobrancas_gerais(linhas):
    cobrancas_gerais = []
    dentro_secao = False

    for numero_linha, linha in enumerate(linhas, start=1):

        texto = linha.upper()

        #Identifica o início da seção de cobrancas gerais
        if "COTA EXTRA - PARA TODOS OS CONDÔMINOS" in texto:
            dentro_secao = True
            continue

        #Identifica o fim da seção
        if "COBRANÇAS DE LANÇAMENTO" in texto:
            dentro_secao = False
            continue

        if dentro_secao:

            #Procura um valor independentemente da descrição
            resultado = re.search(
                r"R\$\s*([\d.\s]+,\d{2})",
                linha
            )

            if resultado:

                #Corrige espaços indevidos na extração do PDF
                valor = resultado.group(1)
                valor = re.sub(r"\s+", "", valor)

                #Extrai a descrição anterior ao valor
                descricao = linha[:resultado.start()].strip()

                cobrancas_gerais.append({
                    "Linha": numero_linha,
                    "Despesa": descricao,
                    "Valor": converter_valor(valor)
                })

    return cobrancas_gerais

def validar_cobertura(
    lancamentos_pdf,
    lancamentos_processados,
    lancamentos_ignorados,
    cobrancas_gerais,
    cobrancas_processadas
):

    pendencias = []

    # Cria uma identificação única para cada cobrança
    def identificar(lancamento):
        return (
            lancamento["Linha"],
            lancamento["Bloco"],
            lancamento["Unidade"],
            lancamento["Valor"]
        )

    # Reúne as cobranças processadas e ignoradas
    lancamentos_tratados = {
        identificar(lancamento)
        for lancamento in (
            lancamentos_processados + lancamentos_ignorados
        )
    }

    #Valida as cobranças individuais
    for lancamento in lancamentos_pdf:

        if identificar(lancamento) not in lancamentos_tratados:

            pendencias.append({
                **lancamento,
                "Motivo": "Cobrança individual não processada"
            })

    #Identifica as cobraças gerais processadas
    gerais_tratadas = {
        (cobranca["Linha"], cobranca["Valor"])
        for cobranca in cobrancas_processadas
    }

    #Valida as cobranças gerais 
    for cobranca in cobrancas_gerais:

        identificacao = (
            cobranca["Linha"],
            cobranca["Valor"]
        )

        if identificacao not in gerais_tratadas:

            pendencias.append({
                **cobranca,
                "Motivo": "Cobrança geral não processada"
            })

    return pendencias

def preencher_cobrancas_gerais(apartamentos, cobrancas_gerais):

    cobrancas_processadas = []
    novas_despesas = set()

    #Percorre todas as cobranças gerais identificadas
    for cobranca in cobrancas_gerais:

        descricao = cobranca["Despesa"]
        valor = cobranca["Valor"]

        #ignora cobranças sem descrição
        if not descricao:
            continue

        #Verifica se a despesa deve ser ignorada
        if any(
            ignorada in descricao.upper()
            for ignorada in DESPESAS_IGNORADAS
        ):
            continue

        #Padroniza despesas conhecidas
        despesa = DESPESAS.get(descricao.upper(), descricao)

        #Aplica a cobrança em todos os apartamentos
        for apartamento in apartamentos:

            apartamento[despesa] = (
                apartamento.get(despesa) or 0
            ) + valor

        #Registra a nova despesa
        if descricao.upper() not in DESPESAS:
            novas_despesas.add(despesa)

        #Registra a cobrança para a validação
        cobrancas_processadas.append({
            **cobranca,
            "Despesa": despesa,
            "Quantidade": len(apartamentos),
            "Total": round(valor * len(apartamentos), 2)
        })
    
    return cobrancas_processadas, sorted(novas_despesas)
