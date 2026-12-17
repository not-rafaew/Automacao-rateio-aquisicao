# Bibliotecas utilizadas.
import pandas as pd
from decimal import Decimal

#Formata os valores sem perder a precisão decimal.
def formatar_valor_csv(valor):

    if pd.isna(valor) or valor == "" or valor == 0:
        return ""

    # preserva as casas decimais do valor.
    valor = Decimal(str(valor))

    valor = format(valor, "f")

    #Remove zeros desnecessarios apos o ponto
    if "." in valor:
        valor = valor.rstrip("0").rstrip(".")

    #Garante pelo menos duas casas decimais.
    inteiro, _, decimal = valor.partition(".")

    decimal = decimal.ljust(2, "0")

    return f"{inteiro},{decimal}"

# Exporta o CSV exclusivo do Novolar Moinho.
def salvar_csv_novolar(df, caminho_saida):

    # Preserva o DataFrame original.
    df = df.copy()

    # Colunas obrigatórias do REVO.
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

    # Colunas que não são despesas.
    colunas_identificacao = [
        "Bloco",
        "Unidade",
        "Vencimento",
        "Competencia"
    ]

    # Formata os valores sem arredondamento.
    for coluna in df.columns:

        if coluna not in colunas_identificacao:

            df[coluna] = df[coluna].apply(formatar_valor_csv)

    # Preenche valores nulos.
    df = df.fillna("")

    # Identifica as colunas que devem permanecer.
    colunas_manter = []

    for coluna in df.columns:

        if coluna in colunas_obrigatorias:
            colunas_manter.append(coluna)

        elif (df[coluna] != "").any():
            colunas_manter.append(coluna)

    df = df[colunas_manter]

    # Exporta o CSV.
    df.to_csv(
        caminho_saida,
        index=False,
        sep=";",
        encoding="utf-8-sig"
    )

# Teste com a planilha real.
if __name__ == "__main__":

    from Rateio_Excel.NovolarMoinho.novolar_moinho import extrair_novolar_moinho
    from Exportacao.layout_revo import montar_layout_revo

    caminho_excel = "Dados/Entrada/Novolar_Moinho_Apartamentos_13_08_2026.xlsx"

    competencia = "08/2026"

    vencimento = "10/08/2026"

    df, total_excel = extrair_novolar_moinho(
        caminho_excel,
        competencia,
        vencimento
    )

    df = montar_layout_revo(df, competencia)

    caminho_saida = "teste_novolar_agosto.csv"

    salvar_csv_novolar(df, caminho_saida)

    # Leitura do CSV gerado.
    df_csv = pd.read_csv(
        caminho_saida,
        sep=";",
        decimal=",",
        dtype={"Bloco": str, "Unidade": str}
    )

    # Identifica as colunas monetárias.
    colunas_verbas = df_csv.columns.difference([
        "Bloco",
        "Unidade",
        "Vencimento",
        "Competencia"
    ])

    # Calcula o total do CSV exportado.
    total_csv = df_csv[colunas_verbas].sum().sum()

    print(df_csv.head(5).to_string(index=False))

    print("Quantidade de unidades:", len(df_csv))
    print("Total da água:", round(df_csv["Água/Esgoto"].sum(), 2))
    print("Total oficial:", round(total_excel, 2))
    print("Total CSV:", round(total_csv, 2))
    print("Divergência:", round(total_csv - total_excel, 2))