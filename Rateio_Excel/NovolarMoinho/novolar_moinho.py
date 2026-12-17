# Bibliotecas usadas.
import pandas as pd

# Realiza a leitura da planilha.
def ler_planilha(caminho_excel):

    df = pd.read_excel(
        caminho_excel,
        header=0,
        dtype={"Bloco e AP": str}
    )

    return df

#Realiza a higienização da planilha
def higienizar_planilha(df):

    df = df.copy()

    #Remove espaços dos nomes das colunas
    df.columns = df.columns.str.strip()

    #Remove informações cadastrais
    df = df.drop(columns =[
        "Tipo da Pessoa",
        "CPF/CNPJ",
        "Documento",
        "Nome",
        "Telefone",
        "Emails"
    ], errors="ignore")

    #Padroniza a cota condominial para o REVO
    df = df.rename(columns ={
        "Taxa Condominial": "Cota do mês",
        "Bloco/Unidade": "Bloco e AP"
    })

    return df

# Extrai o total oficial da planilha.
def extrair_total(df):

    linha_total = df.loc[
        (
         df["Bloco e AP"].isna() |
         df["Bloco e AP"].str.strip().str.upper().eq("TOTAL")
        ) & df["Total"].notna()
    ]

    if linha_total.empty:
        raise ValueError("Total não encontrado na planilha.")

    if len(linha_total) != 1:
        raise ValueError("Mais de uma linha de total encontrada.")

    total = float(linha_total["Total"].iloc[0])

    return total

# Extrai e organiza as unidades da planilha.
def extrair_unidades(df):

    # Mantém somente registros com bloco e unidade.
    df = df.loc[
        df["Bloco e AP"].str.fullmatch(r"\d+-\d+", na=False)
    ].copy()

    # Separa o bloco da unidade.
    df[["Bloco", "Unidade"]] = df["Bloco e AP"].str.split(
        "-", n=1, expand=True
    )

    # Remove as colunas desnecessárias.
    df = df.drop(columns=["Bloco e AP", "Total"])

    # Reorganiza as colunas.
    colunas = ["Bloco", "Unidade"] + [
        coluna for coluna in df.columns
        if coluna not in ["Bloco", "Unidade"]
    ]

    df = df[colunas]

    # Reorganiza os índices.
    df = df.reset_index(drop=True)

    return df

#Extrai as informações do Novolar moinho
def extrair_novolar_moinho(caminho_excel, competencia, vencimento):

    df = ler_planilha(caminho_excel)

    df = higienizar_planilha(df)

    total_excel = extrair_total(df)

    df = extrair_unidades(df)

    #Identifica as colunas de despesas.
    colunas_verbas = df.columns.difference(
        ["Bloco", "Unidade"]
    )

    #Calcula o total das despesas.
    total_calculado = df[colunas_verbas].sum().sum()

    #Valida o total da aquisição
    if round(total_calculado, 2) != round(total_excel, 2):
        raise ValueError("Divergencia no total da aquisição.")

    #Adiciona as datas.
    df["Vencimento"] = vencimento

    df["Competencia"] = competencia

    return df, total_excel

# Teste da automação.
if __name__ == "__main__":

    caminho_excel = "Dados/Entrada/Novolar_Moinho_Apartamentos_13_08_2026.xlsx"

    competencia = "08/2026"

    vencimento = "10/08/2026"

    df, total_excel = extrair_novolar_moinho(
        caminho_excel,
        competencia,
        vencimento
    )

    print(df.head(5).to_string(index=False))
    print(df.tail(5).to_string(index=False))
    print(df.columns.tolist())
    print(df.shape)

    print("Total oficial:", round(total_excel, 2))