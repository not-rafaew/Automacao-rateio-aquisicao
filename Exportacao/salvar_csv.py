import pandas as pd

def formatar_valor_csv(valor):

    if pd.isna(valor) or valor == "" or valor == 0:
        return ""

    return (
        f"{valor:,.2f}"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )
def salvar_csv(df, caminho_saida):

    #Cria uma copia para preservar o DataFrame original
    df = df.copy()

    # Colunas que devem permanecer na exportação
    colunas_obrigatorias = [
        "Bloco",
        "Unidade",
        "Vencimento",
        "Competencia",
        "DescontoPontualidade",
        "Valor Negociado",
        "Livre2",
        "Livre3",
        "Livre4",
        "Livre5",
        "Cota do mês" 
    ]

    #Colunas que não são despesas
    colunas_identificacao = [
        "Bloco",
        "Unidade",
        "Vencimento",
        "Competencia"
    ]

    # Formata os valores monetários
    for coluna in df.columns:

        if coluna not in colunas_identificacao:

            df[coluna] = df[coluna].apply(formatar_valor_csv)

    #Preenche valores nulos
    df = df.fillna("")

    colunas_manter = []

    for coluna in df.columns:

        if coluna in colunas_obrigatorias:
            colunas_manter.append(coluna)

        elif (df[coluna] != "").any():
            colunas_manter.append(coluna)

    df = df[colunas_manter]

    #Exportar para CSV
    df.to_csv(
        caminho_saida,
        index=False,
        sep=";",
        encoding="utf-8-sig"
    )


