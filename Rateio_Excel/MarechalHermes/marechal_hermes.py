# Bibliotecas usadas.
import pandas as pd

# Realiza a leitura da planilha.
def ler_planilha(caminho_excel):

    df = pd.read_excel(
        caminho_excel,
        header=3,
        dtype={"Unidade": str}
    )

    return df

# Realiza a higienização da planilha.
def higienizar_planilha(df):

    df = df.copy()

    # Remove espaços dos nomes das colunas.
    df.columns = df.columns.str.strip()

    # Remove espaços das unidades.
    df["Unidade"] = df["Unidade"].str.strip()

    return df

# Extrai o total oficial da planilha
def extrair_total(df):

    linha_total = df.loc[
        df["Unidade"].isna() & df["TOTAL"].notna()
    ]

    if linha_total.empty:
        raise ValueError("Total não encontrado na planilha")

    if len(linha_total) != 1:
        raise ValueError("Mais de uma linha de total encontrada")

    total = float(linha_total["TOTAL"].iloc[0])

    return total

# Extrai somente as unidades da planilha.
def extrair_unidades(df):

    # Mantém unidades numéricas e alfanuméricas.
    df = df.loc[
        df["Unidade"].str.fullmatch(r"[A-Za-z]*\d+", na=False)
    ].copy()

    # Adiciona a coluna Bloco vazia.
    df.insert(0, "Bloco", "")

    # Remove a coluna de total.
    df = df.drop(columns=["TOTAL"])

    # Reorganiza os índices.
    df = df.reset_index(drop=True)

    return df


# Extrai as informações do Marechal Hermes.
def extrair_marechal_hermes(caminho_excel, competencia, vencimento):

    df = ler_planilha(caminho_excel)

    df = higienizar_planilha(df)

    total_excel = extrair_total(df)

    df = extrair_unidades(df)

    # Identifica as colunas de despesas.
    colunas_verbas = df.columns.difference(
        ["Bloco", "Unidade", "Vencimento", "Competencia"]
    )

    # Calcula o total das despesas.
    total_calculado = df[colunas_verbas].sum().sum()

    # Valida o total da aquisição.
    if round(total_calculado, 2) != round(total_excel, 2):
        raise ValueError("Divergência no total da aquisição.")

    # Atualiza as datas.
    df["Vencimento"] = vencimento

    df["Competencia"] = competencia

    return df, total_excel


# Teste da automação.
if __name__ == "__main__":

    caminho_excel = "Dados/Entrada/Boletos 10-09-26.xlsx"

    competencia = "09/2026"

    vencimento = "10/09/2026"

    df, total_excel = extrair_marechal_hermes(
        caminho_excel,
        competencia,
        vencimento
    )

    print(df.to_string(index=False))
    print(df.columns.tolist())
    print(df.shape)

    print("Total oficial:", total_excel)