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
    df.columns = df.columns.map(
        lambda coluna: str(coluna).strip()
    )

    #Impede a existencia de colunas duplicadas
    if not df.columns.is_unique:
        raise ValueError("Existem colunas duplicadas na planilha")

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

    #Converte as frações para Decimal , preservando a precisão
    try:
        fracoes = df["Fração"].apply(
            lambda valor: Decimal(str(valor))
        )
    except (InvalidOperation, ValueError):
        raise ValueError("Existem frações invalidas")

    #Bloqueia frações individuais invalidas
    if any(
        not fracao.is_finite() or fracao <= 0 or fracao > 1
        for fracao in fracoes
    ):
        raise ValueError("Existem frações invalidas")

    #Calcula a soma e a diferença em relação ao valor esperado
    total_fracoes = sum(fracoes)
    diferenca = total_fracoes - Decimal("1")
    tolerancia = Decimal("0.000001")

    #Identifica divergencias sem interromper a execução
    possui_aviso = abs(diferenca) > tolerancia

    #Retorna as informações da validação
    return {
        "total_fracoes": total_fracoes,
        "diferenca": diferenca,
        "possui_aviso": possui_aviso
    }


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

    #Calcula a soma das frações ideais cadastradas
    total_fracoes = sum(
        df["Fração"].apply(
            lambda valor: Decimal(str(valor))
        )
    )

    #Percorre todas as despesas da aquisição
    for nome, dados in despesas.items():

        valor_informado = Decimal(str(dados["valor"]))
        tipo_rateio = dados["tipo"]

        #Consolida o valor informado quando o rateio
        #utilia um valor fixo por unidade
        if tipo_rateio == "fixo":
            valor_informado= valor_informado * len(df)

        #Soma os valores calculados para as unidades
        valor_calculado = df[nome].sum()

        #Determina o valor esperado antes do arredondamento
        if tipo_rateio == "fracao":
            valor_esperado = valor_informado * total_fracoes
        else:
            valor_esperado = valor_informado

        #Calcula a difrença financeira total
        diferenca = valor_calculado - valor_informado

        #Identifica a diferença causada pelas frações
        diferenca_fracoes = valor_esperado - valor_informado

        #identifica a diferença residual do calculo
        diferenca_residual = valor_calculado - valor_esperado

        #Armaena as informações da validação
        validacao.append({
            "Despesa": nome,
            "Valor Informado": valor_informado,
            "Valor Calculado": valor_calculado,
            "Diferença": diferenca,
            "Valor Esperado": valor_esperado,
            "Diferença Frações": diferenca_fracoes,
            "Diferença Residual": diferenca_residual
        })

    return pd.DataFrame(validacao)

# Classifica as diferenças financeiras considerando
# as frações ideais e o limite de arredondamento.
def classificar_diferencas(validacao, quantidade_unidades):

    validacao = validacao.copy()

    # Calcula o limite teórico de arredondamento.
    limite = Decimal("0.005") * quantidade_unidades

    status = []

    # Percorre as informações financeiras de cada despesa.
    for _, despesa in validacao.iterrows():

        diferenca = despesa["Diferença"]
        diferenca_fracoes = despesa["Diferença Frações"]
        diferenca_residual = despesa["Diferença Residual"]

        # Prioriza possíveis erros de cálculo.
        if abs(diferenca_residual) > limite:

            status.append("Verificar diferença")

        # Identifica diferenças causadas pelas frações.
        elif diferenca_fracoes != 0:

            status.append("Divergência nas frações")

        # Identifica despesas sem diferença financeira.
        elif diferenca == 0:

            status.append("Sem diferença")

        # Identifica possíveis diferenças de arredondamento.
        else:

            status.append("Possivel arredondamento")

    # Adiciona os resultados ao DataFrame de validação.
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

if __name__ == "__main__":

    caminho_excel = "Dados/Entrada/Aquisição - Janeiro-27 - Residencial Riviera.xlsx"

    df = ler_planilha(caminho_excel)

    # Testa a planilha original.
    df = higienizar_planilha(df)

    print("Planilha original aprovada!")

    # Simula uma coluna duplicada após a higienização.
    df[" Água "] = df["Água"]

    print("\nTestando colunas duplicadas:")

    df = higienizar_planilha(df)
