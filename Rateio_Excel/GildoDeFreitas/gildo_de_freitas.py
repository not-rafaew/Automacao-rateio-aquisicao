# Bibliotecas usadas
import pandas as pd

#Realiza a leitura da planilha
def ler_planilha(caminho_excel):

    df = pd.read_excel(
        caminho_excel,
        header=4,
        dtype={"Unidade":str}
    )

    return df

#Realiza a higienização da planilha
def higienizar_planilha(df):

    df = df.copy()

    #Remove espaços dos nomes das colunas.
    df.columns = df.columns.str.strip()

    #Remove colunas desnecessarias
    df = df.drop(columns=["Unnamed: 0"], errors="ignore")

    #Remove espaços das unidades.
    df["Unidade"] = df["Unidade"].str.strip()

    return df

#Extrai o total oficial da planilha
def extrair_total(df):

    linha_total = df.iloc[
        df["Unidade"] == "TOTAL"
    ]

    if linha_total.empty:
        raise ValueError("Total não encontrado na planilha")

    total = float(linha_total["Cota do mês"].iloc[0])

    return total

# extrai somente as unidades da planilha
def extrair_unidades(df):

    #Mantem somente unidades numericas
    df = df.loc[
        df["Unidade"].str.fullmatch(r"\d+", na=False)
    ].copy()

    #Adiciona a coluna bloco vazia
    df.insert(0, "Bloco", "")

    #Reorganiza os indices
    df = df.reset_index(drop=True)

    return df

# Extrai as informações do Gildo de Freitas.
def extrair_gildo_de_freitas(caminho_excel, competencia, vencimento):

    df = ler_planilha(caminho_excel)

    df = higienizar_planilha(df)

    total_excel = extrair_total(df)

    df = extrair_unidades(df)

    # Calcula o total das unidades.
    total_calculado = df["Cota do mês"].sum()

    # Valida o total da aquisição.
    if round(total_calculado, 2) != round(total_excel, 2):
        raise ValueError("Divergência no total da aquisição.")

    # Atualiza as datas.
    df["Vencimento"] = vencimento

    df["Competencia"] = competencia

    return df, total_excel

