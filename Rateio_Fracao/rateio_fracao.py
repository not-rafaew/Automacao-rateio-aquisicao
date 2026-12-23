# Bibliotecas usadas
import pandas as pd
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

#Função responsavel por ler a planilha de referência
def ler_planilha(caminho_excel):

    df = pd.read_excel(
        caminho_excel,
        dtype={
            "Bloco": str,
            "Unidade": str
        }
    )

    return df

#Função responsavel por higienizar a planilha
def higienizar_planilha(df):

    df = df.copy()

    #Remove espaços dos nomes das colunas
    df.columns = df.columns.str.strip()

    #Verifica se existem as colunas obrigatorias
    colunas_obrigatorias = [
        "Bloco",
        "Unidade",
        "Fração"
    ]

    for coluna in colunas_obrigatorias:

        if coluna not in df.columns:
            
            raise ValueError(
                f"Coluna obrigatoria não encontrada: {coluna}"
            )

    # remove linhas totalmente vazias
    df = df.dropna(how="all")

    # reorganiza os indices
    df = df.reset_index(drop=True)

    return df


# Função responsavel por validar as frações
def validar_fracoes(df):

    # verifica a planilha esta vazia
    if df.empty:

        raise ValueError("Planilha sem unidades cadastradas")

    #Verifica se existem dados obrigatorios ausentes
    if df[["Bloco", "Unidade", "Fração"]].isna().any().any():

        raise ValueError("Existem informações obrigatorias ausentes")

    # Verifica se existem unidades duplicadas
    if df.duplicated(subset=["Bloco", "Unidade"]).any():

        raise ValueError("Existem unidades duplicadas")

    #Converte as frações para Decimal
    fracoes = df["Fração"].apply(
        lambda valor: Decimal(str(valor))
    )

    #Verifica se existem frações invalidas
    if any(
        not fracao.is_finite() or fracao <= 0 or fracao > 1
        for fracao in fracoes
    ):

        raise ValueError("Existem frações invalidas")

    #Calcula a soma das frações
    total_fracoes = sum(fracoes)

    #Verifica se a soma corresponde a 100%
    if abs(total_fracoes - Decimal("1")) > Decimal("0.000001"):

        raise ValueError(
            f"Soma das frações invalida: {total_fracoes}"
        )

    return True

# Função responsavel por identificar as despesas
def identificar_despesas(df):

    # Colunas que não representam despesas
    colunas_fixas = [
        "Fração",
        "Bloco",
        "Unidade",
        "Vencimento",
        "Competencia",
        "DescontoPontualidade",
        "Valor Negociado",
        "Livre2",
        "Livre3",
        "Livre4",
        "Livre5"
    ]

    despesas = []

    # Percorre todas as colunas da planilha
    for coluna in df.columns:

        if coluna not in colunas_fixas:

            despesas.append(coluna)

    return despesas

#Função responsavel por arredondar valores monetarios
def arredondar_valor(valor):

    return Decimal(str(valor)).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )

#Função responsavel por calcular uma despesa por fração
def calcular_por_fracao(df, valor_total):

    #Converte o valor total para decimal
    valor_total = Decimal(str(valor_total))

    #Converte as frações para decimal
    fracoes = df["Fração"].apply(
        lambda valor : Decimal(str(valor))
    )

    #Multiplica o valor total pela fração de cada unidade
    valores = fracoes * valor_total

    # Arredonda os valores individuais
    valores = valores.apply(arredondar_valor)

    return valores

#Função responsavel por calcular uma despesa igualitaria
def calcular_igualitario(df, valor_total):

    #Converte o valor total paar Decimal
    valor_total = Decimal(str(valor_total))

    #Identifica a quantidade de unidades
    quantidade_unidades = len(df)

    #Divide o valor igualmente entre as unidades
    valor_unidade = valor_total / quantidade_unidades

    #Arredonda o valor individual
    valor_unidade = arredondar_valor(valor_unidade)

    # retorna o valor para todas as unidades
    return pd.Series(
        valor_unidade,
        index=df.index
    )

#Função reponnsavel por calcular uma despesa fixa por unidade
def calcular_valor_fixo(df, valor_unidade):

    #Arredonda  o valor informado
    valor_unidade = arredondar_valor(valor_unidade)

    #Retorna o mesmk valor para todas as unidades
    return pd.Series(
        valor_unidade,
        index=df.index
    )

#Função responsavel por selecionar a regra de distribuição
def calcular_despesa(df, valor, tipo_rateio):

    # rateio proporcional a fração
    if tipo_rateio == "fracao":

        return calcular_por_fracao(df, valor)

    #Rateio igualitario
    elif tipo_rateio == "igualitario":

        return calcular_igualitario(df, valor)

    #Valor fixo por unidade
    elif tipo_rateio == "fixo":

        return calcular_valor_fixo(df, valor)

    #Regra de distribuição invalida
    else:

        raise ValueError(
            f"Tipo de rateio invalido: {tipo_rateio}"
        )

# Função responsavel por processar todas as despesas
def processar_despesas(df, despesas):

    #Preserve somente os dados de identficação
    df = df[["Fração", "Bloco", "Unidade"]].copy()

    #Percorre as despesas informadas
    for nome, dados in despesas.items():

        valor = dados["valor"]
        tipo_rateio = dados["tipo"]

        #Calcula a despesa comforme a regra informada
        df[nome] = calcular_despesa(
            df,
            valor,
            tipo_rateio
        )

    return df

# Função responsavel por montar o layout da aquisição
def montar_layout(df, vencimento, competencia):

    df = df.copy()

    # Identifica as despesas calculadas
    despesas = identificar_despesas(df)

    # Adiciona as colunas obrigatorias
    df["Vencimento"] = vencimento
    df["Competencia"] = competencia
    df["DescontoPontualidade"] = ""
    df["Valor Negociado"] = ""
    df["Livre2"] = ""
    df["Livre3"] = ""
    df["Livre4"] = ""
    df["Livre5"] = ""

    # Define a ordem das colunas
    colunas = [
        "Fração",
        "Bloco",
        "Unidade",
        "Vencimento",
        "Competencia",
        "DescontoPontualidade",
        "Valor Negociado",
        "Livre2",
        "Livre3",
        "Livre4",
        "Livre5"
    ]

    # Adiciona as despesas dinamicamente
    colunas.extend(despesas)

    return df[colunas]

#Função responsavel por validar os totais das despesas
def validar_totais(df, despesas):

    validacao = []

    for nome, dados in despesas.items():

        valor_informado = Decimal(str(dados["valor"]))
        tipo_rateio = dados["tipo"]

        #Se for fixo, calcula o total esperado
        if tipo_rateio == "fixo":

            valor_informado = valor_informado * len(df)

        #Soma os valores calculados
        valor_calculado = df[nome].sum()

        #Calcula a diferença
        diferenca = valor_calculado - valor_informado

        validacao.append({
            "Despesa": nome,
            "Valor Informado": valor_informado,
            "Valor Calculado": valor_calculado,
            "Diferença": diferenca
        })

    return pd.DataFrame(validacao)

#Função responsavel por classificar as diferenças
def classificar_diferencas(validacao, quantidade_unidades):

    validacao = validacao.copy()

    #Calcula o limite teorico de arredondamento
    limite = Decimal("0.005") * quantidade_unidades

    status = []

    #Percorre as diferenças de cada despesa
    for diferenca in validacao["Diferença"]:

        if diferenca == 0:

            status.append("Sem diferença")

        elif abs(diferenca) <= limite:

            status.append("Possivel arredondamento")

        else:
            status.append("Verificar diferença")

    #Adiciona as informações na validação
    validacao["Limite"] = limite
    validacao["Status"] = status

    return validacao

# Função responsavel por validar as despesas
def validar_despesas(despesas):

    colunas_reservadas = [
        "Fração",
        "Bloco",
        "Unidade",
        "Vencimento",
        "Competencia",
        "DescontoPontualidade",
        "Valor Negociado",
        "Livre2",
        "Livre3",
        "Livre4",
        "Livre5"
    ]

    for nome in despesas:

        if nome in colunas_reservadas:

            raise ValueError(
                f"Nome de despesa reservado: {nome}"
            )

    return True

# Função responsavel por validar valores e tipos de rateio
def validar_valores_despesas(despesas):

    tipos_validos = ["fracao", "igualitario", "fixo"]

    for nome, dados in despesas.items():

        valor = dados.get("valor")
        tipo = dados.get("tipo")

        if tipo not in tipos_validos:
            raise ValueError(
                f"Tipo de rateio invalido na despesa {nome}: {tipo}"
            )

        if valor is None or str(valor).strip() == "":
            raise ValueError(
                f"Valor não informado na despesa {nome}"
            )

        try:
            valor = Decimal(str(valor))

        except (InvalidOperation, ValueError):
            raise ValueError(
                f"Valor monetario invalido na despesa: {nome}"
            )

        if not valor.is_finite():
            raise ValueError(
                f"Valor não finito na despesa: {nome}"
            )

    return True

# Função responsavel por executar todo o rateio por fração
def executar_rateio_fracao(caminho_excel, despesas, vencimento, competencia):

    # Leitura e higienização da planilha
    df = ler_planilha(caminho_excel)
    df = higienizar_planilha(df)

    #Validação das informações
    validar_fracoes(df)
    validar_despesas(despesas)
    validar_valores_despesas(despesas)

    #Processamento das despesas
    df = processar_despesas(df, despesas)

    #Montagem do layout final
    df = montar_layout(df, vencimento, competencia)

    #Validação e classificacao das diferencas
    validacao = validar_totais(df, despesas)
    validacao = classificar_diferencas(validacao, len(df))

    #Retorna a aquisição e a tabela de validação
    return df, validacao

#Função responsavel por preparar os layouts de exportação
def preparar_exportacao(df):

    #Mantem todas as colunas pra o excel
    df_excel = df.copy()

    #Remove a coluna fração para o cvs dp REVO
    df_csv = df.drop(columns=["Fração"])

    #Retorna os dois DataFrames
    return df_excel, df_csv

# Função responsavel por consolidar os totais financeiros da aquisição
def consolidar_totais(validacao):

    #Soma os valores informados de todas as despesas
    total_informado = validacao["Valor Informado"].sum()

    #Soma os valores calculados de todas as despesas
    total_calculado = validacao["Valor Calculado"].sum()

    #Calcula a diferença financeira geral da aquisição
    diferenca_geral = total_calculado - total_informado

    #Retorna o resumo financeiro consolidado
    return {
        "total_informado": total_informado,
        "total_calculado": total_calculado,
        "diferenca_geral": diferenca_geral
    }

# Teste da automação
if __name__ == "__main__":

    caminho_excel = (
        "Dados/Entrada/"
        "Aquisição - Dezembro-26 - Residencial Reino Unido II.xlsx"
    )

    # Define as despesas utilizadas no teste
    despesas = {
        "Cota do mês": {
            "valor": "81950",
            "tipo": "fracao"
        },
        "Água": {
            "valor": "17500",
            "tipo": "fracao"
        },
        "Energia Elétrica": {
            "valor": "5200",
            "tipo": "fracao"
        },
        "Fundo Reserva": {
            "valor": "5246.50",
            "tipo": "fracao"
        },
        "Garantidora": {
            "valor": "6489.40",
            "tipo": "fracao"
        },
        "Tarifa Bancária": {
            "valor": "280",
            "tipo": "igualitario"
        }
    }

    # Executa o processamento completo da aquisição
    df, validacao = executar_rateio_fracao(
        caminho_excel,
        despesas,
        "10/12/2026",
        "12/2026"
    )

    # Consolida os totais financeiros
    resumo = consolidar_totais(validacao)

    # Exibe os resultados da validação
    print("\nVALIDAÇÃO DAS DESPESAS")
    print(validacao.to_string(index=False))

    # Exibe o resumo financeiro consolidado
    print("\nRESUMO FINANCEIRO DA AQUISIÇÃO")
    print("Quantidade de unidades:", len(df))
    print("Total informado:", resumo["total_informado"])
    print("Total calculado:", resumo["total_calculado"])
    print("Diferença geral:", resumo["diferenca_geral"])

