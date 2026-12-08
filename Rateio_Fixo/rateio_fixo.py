import pandas as pd
import re

# Função responsavel por ler a planilha da aquisição
def ler_planilha(caminho_excel):

    df = pd.read_excel(caminho_excel)

    return df


# Função responsavel por higienizar a planilha
def higienizar_planilha(df):

    # Remove espaços dos nomes das colunas
    df.columns = df.columns.str.strip()

    # Remove linhas sem identificação de unidade
    df = df.dropna(subset=["Unidade"])

    # Reorganiza os indices
    df = df.reset_index(drop=True)

    return df


# Função responsavel por identificar as despesas
def identificar_despesas(df):

    # Colunas que não representam despesas do condominio
    colunas_fixas = [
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


# Função responsavel por identificar despesas parceladas
def identificar_parcelas(despesas):

    parcelas = []

    for despesa in despesas:

        resultado = re.search(r"(\d+)/(\d+)$", despesa)

        if resultado:

            parcela_atual = int(resultado.group(1))
            total_parcelas = int(resultado.group(2))

            parcelas.append({
                "Despesas": despesa,
                "Parcela Atual": parcela_atual,
                "Total Parcelas": total_parcelas
            })

    return parcelas


# Função responsavel por calcular a diferença entre competencias
def calcular_meses(df, competencia):

    # Identifica a competencia da planilha original
    competencias = df["Competencia"].dropna().unique()

    if len(competencias) != 1:

        raise ValueError("Competencia original inválida")

    # Converte as competencias para periodos mensais
    competencia_original = pd.Period(
        competencias[0],
        freq="M"
    )

    nova_competencia = pd.Period(
        competencia,
        freq="M"
    )

    # Calcula a diferença de meses
    meses = (
        (nova_competencia.year - competencia_original.year) * 12
        + nova_competencia.month
        - competencia_original.month
    )

    # Impede o retrocesso das parcelas
    if meses < 0:

        raise ValueError(
            "A nova competencia é anterior à competencia original"
        )

    return meses


# Função responsavel por atualizar o vencimento e a competencia
def atualizar_datas(df, vencimento, competencia):

    # Cria uma copia da planilha original
    df = df.copy()

    # Atualiza o vencimento das unidades
    df["Vencimento"] = vencimento

    # Atualiza a competencia das unidades
    df["Competencia"] = competencia

    return df


# Função responsavel por atualizar as despesas parceladas
def atualizar_parcelas(df, parcelas, meses):

    df = df.copy()

    # Armazena as colunas que serão renomeadas
    novas_despesas = {}

    # Armazena as parcelas encerradas
    despesas_encerradas = []

    for parcela in parcelas:

        despesa = parcela["Despesas"]
        parcela_atual = parcela["Parcela Atual"]
        total_parcelas = parcela["Total Parcelas"]

        # Verifica se o parcelamento original é valido
        if not 1 <= parcela_atual <= total_parcelas:

            raise ValueError(
                f"Parcelamento inválido: {despesa}"
            )

        # Calcula a nova parcela
        nova_parcela = parcela_atual + meses

        # Verifica se o parcelamento foi encerrado
        if nova_parcela > total_parcelas:

            despesas_encerradas.append(despesa)

            print(f"Parcela encerrada: {despesa}")

        else:

            resultado = re.search(r"(\d+)/(\d+)$", despesa)

            # Preserva os zeros da parcela original
            nova_parcela = str(nova_parcela).zfill(
                len(resultado.group(1))
            )

            # Monta o novo nome da despesa
            nova_despesa = re.sub(
                r"(\d+)/(\d+)$",
                f"{nova_parcela}/{resultado.group(2)}",
                despesa
            )

            novas_despesas[despesa] = nova_despesa

    # Remove as despesas encerradas
    df = df.drop(columns=despesas_encerradas)

    # Renomeia as despesas parceladas
    df = df.rename(columns=novas_despesas)

    return df


# Função responsavel por validar a integridade do rateio
def validar_rateio(df_original, df_atualizado):

    validacao = {}

    # Valida a quantidade de unidades
    validacao["Quantidade de unidades"] = (
        len(df_original) == len(df_atualizado)
    )

    # Valida se os blocos foram preservados
    validacao["Bloco"] = (
        df_original["Bloco"].equals(df_atualizado["Bloco"])
    )

    # Valida se as unidades foram preservadas
    validacao["Unidades"] = (
        df_original["Unidade"].equals(df_atualizado["Unidade"])
    )

    # Identifica as despesas originais
    despesas = identificar_despesas(df_original)

    # Identifica as colunas obrigatorias
    colunas_obrigatorias = [
        coluna for coluna in df_original.columns
        if coluna not in despesas
    ]

    colunas_obrigatorias.append("Cota do mês")

    # Valida se as colunas obrigatorias foram preservadas
    validacao["Colunas obrigatorias"] = all(
        coluna in df_atualizado.columns
        for coluna in colunas_obrigatorias
    )

    # Valida se existem colunas duplicadas
    validacao["Colunas sem duplicidade"] = (
        df_atualizado.columns.is_unique
    )

    # Identifica as despesas atualizadas
    despesas_atualizadas = identificar_despesas(df_atualizado)

    parcelas = identificar_parcelas(despesas_atualizadas)

    # Valida se as parcelas estão dentro do limite
    validacao["Parcelamentos"] = all(
        1 <= parcela["Parcela Atual"] <= parcela["Total Parcelas"]
        for parcela in parcelas
    )

    return validacao


# Função responsavel por gerar uma aquisição fixa
def gerar_aquisicao_fixa(caminho_excel, vencimento, competencia):

    # Leitura e higienização
    df_original = ler_planilha(caminho_excel)

    df_original = higienizar_planilha(df_original)

    # Identifica as despesas e parcelas
    despesas = identificar_despesas(df_original)

    parcelas = identificar_parcelas(despesas)

    # Atualiza o vencimento e a competencia
    df_atualizado = atualizar_datas(
        df_original,
        vencimento,
        competencia
    )

    # Atualiza as parcelas caso existam
    if parcelas:

        meses = calcular_meses(
            df_original,
            competencia
        )

        df_atualizado = atualizar_parcelas(
            df_atualizado,
            parcelas,
            meses
        )

    return df_original, df_atualizado


# Função responsavel por resumir as despesas
def resumir_despesas(df):

    despesas = identificar_despesas(df)

    resumo = []

    # Percorre todas as despesas
    for despesa in despesas:

        # Converte os valores para numeros
        valores = pd.to_numeric(
            df[despesa],
            errors="raise"
        ).fillna(0)

        # Calcula o total da despesa
        resumo.append({
            "Despesa": despesa,
            "Total": round(float(valores.sum()), 2)
        })

    return resumo