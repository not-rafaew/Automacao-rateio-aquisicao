#bibliotecas usadas
import pandas as pd
from pathlib import Path

from Exportacao.layout_revo import montar_layout_revo
from Exportacao.salvar_csv import salvar_csv

# Realize a leitura da planilha
def ler_planilha(caminho_excel):
    df = pd.read_excel(caminho_excel)
    return df

# Remove informações desnecessarias para a aquisição
def higienizar_planilha(df):

    df = df.drop(columns =[
        "Telefone",
        "email",
        "CPF",
        "Condômino"
    ])

    return df

#Extrai o total geral informado na planilha
def extrair_total(df):

    total = df.loc[df["Apto"].isna(), "Total"].dropna()

    return total.iloc[0]

#Remove linhas vazias e de totalização
def remover_linhas(df):

    df = df.dropna(subset=["Apto"])

    df = df.reset_index(drop=True)

    return df

# Padroniza os blocos e unidades
def padronizar_unidades(df):

    df["Bloco"] = df["Bloco"].str.replace(
        "BLOCO", "", regex=False
    ).str.strip()

    df["Apto"] = df["Apto"].str.replace(
        "APTO", "", regex=False
    ).str.strip()

    df = df.rename(columns={
        "Apto": "Unidade"
    })

    return df


# Padroniza os nomes das despesas
def padronizar_despesas(df):

    df = df.rename(columns={
        "Taxa de condomínio": "Cota do mês",
        "Sist. Eletrõnico": "Sistema Eletrônico",
        "Água e esgoto": "Água e Esgoto",
        "Energia elétrica": "Energia Eletrica",
        "Luz área comum": "Luz Área Comum",
        "Garagem de moto": "Garagem de Moto"
    })

    return df


# Valida os valores das despesas por unidade
def validar_despesas(df):

    df = df.copy()

    colunas_ignorar = [
        "Bloco",
        "Unidade",
        "Mês",
        "Venc",
        "Total"
    ]

    despesas = df.drop(columns=colunas_ignorar)

    total_calculado = despesas.sum(axis=1).round(2)

    diferenca = (total_calculado - df["Total"]).round(2)

    df["Total Calculado"] = total_calculado
    df["Diferença"] = diferenca

    divergencias = df.loc[df["Diferença"] != 0].copy()

    return divergencias

#Prepara os dados para o layout Revo
def preparar_layout(df, competencia, vencimento):

    df = df.copy()

    df = df.drop(columns =[
        "Mês",
        "Venc",
        "Total"
    ])

    df["Competencia"] = competencia
    df["Vencimento"] = vencimento

    return df 

#Realiza o processamento completo da aquisição
def extrair_primeiro_de_maio(caminho_excel, competencia, vencimento):

    df = ler_planilha(caminho_excel)
    df = higienizar_planilha(df)

    total_excel = extrair_total(df)

    df = remover_linhas(df)
    df = padronizar_unidades(df)
    df = padronizar_despesas(df)

    #Validação financeira
    divergencias = validar_despesas(df)

    total_unidades = round(df["Total"].sum(), 2)

    if not divergencias.empty:
        raise ValueError("Divergências nas despesas das unidades")

    if total_unidades != round(total_excel, 2):
        raise ValueError("o total da aquisição não confere")

    #Prepara os dados para exportação
    df = preparar_layout(df, competencia, vencimento)

    return df, total_excel

# Teste da automação
if __name__ == "__main__":

    caminho_excel = "Dados/Entrada/DEZEMBRO 2026.xlsx"

    competencia = "12/2026"
    vencimento = "10/12/2026"

    df, total_excel = extrair_primeiro_de_maio(
        caminho_excel,
        competencia,
        vencimento
    )

    df = montar_layout_revo(df, competencia)

    pasta_saida = Path("Dados/Saida")
    pasta_saida.mkdir(parents=True, exist_ok=True)

    caminho_csv = pasta_saida / "aquisicao_12_2026_PrimeiroDeMaio.csv"

    salvar_csv(df, caminho_csv)

    print("Quantidade de unidades:", len(df))
    print("Total da aquisição:", round(total_excel, 2))
    print("CSV gerado com sucesso!")