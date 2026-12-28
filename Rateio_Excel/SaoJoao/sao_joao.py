import pandas as pd
import re

def ler_planilha(caminho_excel):

    df = pd.read_excel(
        caminho_excel,
        sheet_name="Plan1",
        header=5,
        dtype={"APTOS": str}
    )

    return df

#Realiza a higienização da planilha
def higienizar_planilha(df):

    df = df.copy()

    #Remove espaços dos nomes das colunas.
    df.columns = df.columns.str.strip()

    #Remove colunas desnecessarias
    df = df.drop(columns=["Unnamed: 6"], errors="ignore")

    #Remove espaços das unidades
    df["APTOS"] = df["APTOS"].str.strip()

    return df

#Extrai o toal oficial da planilha
def extrair_total(df):

    #Identifica a linha de total
    linha_total = df.loc[
        (df["BLOCO"].isna()) &
        (df["APTOS"].isna()) &
        (df["TOTAL GERAL"].notna())
    ]

    #Verifia se o total foi encontrado
    if linha_total.empty:
        raise ValueError("Total não encontrado na planilha")

    #Impede a seleção de multiplos totais
    if len(linha_total) != 1:
        raise ValueError("Mais de uma linha de total encontrada")

    #Extrai o valor oficial
    total = float(linha_total["TOTAL GERAL"].iloc[0])

    return total

# Extrai somente as unidades da planilha
def extrair_unidades(df):

    #Mantem somente apartamentos numericos
    df = df.loc[
        df["APTOS"].str.fullmatch(r"\d+", na=False)
    ].copy()

    #Converte os blocos para o texto sem casas decimais
    df["BLOCO"] = df["BLOCO"].astype(int).astype(str)

    #Renomeie as colunas conforme o layout REVO
    df = df.rename(columns={
        "BLOCO": "Bloco",
        "APTOS": "Unidade"
    })

    #Reorganiza os indices
    df = df.reset_index(drop=True)

    return df

#Mapeie as despesas conforme o layout REVO
def mapear_despesas(df):

    df = df.copy()

    #Define o mapeamento das despesas fixas
    mapeamento = {
        "COTA CONDOMINIAL": "Cota do mês",
        "F.RESERVA": "Fundo Reserva"
    }

    #Percorre os cabeçalhos da planilhas
    for coluna in df.columns:

        #Identifica a despesa de impermeabilização
        if coluna.startswith("IMPERMEABILIZAÇÃO"):

            #Extrai a parcela presente no cabeçalho
            parcela = re.search(r"PARC\.?\s+(\d+/\d+)", coluna)

            #Valida se a parcela foi encontrada
            if parcela is None:
                raise ValueError(
                    "Parcela de impermeabilização não encontrada"
                )

            #Monta o nome da despesa dinamicamente
            mapeamento[coluna] = (
              f"Impermeabilização Caixa D'Água parc. {parcela.group(1)}"  
            )

    df = df.rename(columns=mapeamento)

    return df

# Extrai as informações do São João.
def extrair_sao_joao(caminho_excel, competencia, vencimento):

    df = ler_planilha(caminho_excel)

    df = higienizar_planilha(df)

    total_excel = extrair_total(df)

    df = extrair_unidades(df)

    df = mapear_despesas(df)

    #Identifica automaticamente as colunas de despesas
    colunas_verbas = df.columns.difference(
        ["Bloco", "Unidade", "TOTAL GERAL"]
    )

    #Calcula o total das despesas exxtraidas
    total_calculado = df[colunas_verbas].sum().sum()


    #Valida o total das despesas extraidas
    if round(total_calculado, 2) != round(total_excel, 2):
        raise ValueError("Divergencia no total da aquisição")

    #Remove a coluna da conferencia
    df = df.drop(columns=["TOTAL GERAL"])

    #atualiza as datas recebidas pela interface
    df["Vencimento"] = vencimento
    df["Competencia"] = competencia

    return df, total_excel

