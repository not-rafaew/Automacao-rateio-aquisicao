# Bibliotecas usadas
import pdfplumber
import re
import pandas as pd

# Identificação das verbas pelo código.
VERBAS = {
    "120": "Cota do mês",
    "202": "MULTA CONDOMINIAL",
    "211": "USO QUIOSQUE",
    "252": "CONSUMO AGUA",
    "472": "AGUA AREA COMUM",
    "532": "FUNDO DE RESERVA",
    "578": "OUTROS",
    "1523": "SALAO DE FESTAS",
    "2166": "DIFERENCA AGUA",
    "3145": "PURIFICAÇÃO DE ÁGUA",
    "5490": "OUTROS SERVIÇOS"
}

#Esses campos serão preenchidos conforme as informações forem encontradas no PDF 
def novo_apartamento():

    apartamento = {
        "Bloco": "",
        "Unidade": ""
    }

    for verba in VERBAS.values():
        apartamento[verba] = None
    
    return apartamento

# Salva o apartamento atual na lista.
def salvar_apartamento(apartamento, apartamentos):

    # Só salva se existir uma unidade cadastrada.
    if apartamento["Unidade"]:
        apartamentos.append(apartamento.copy())

#Processa cada linha do PDF
def processar_linha(linha, apartamento, apartamentos, bloco_atual):

    #Identificando o bloco
    resultado_bloco = re.search(
        r"Bloco:\s*TORRE\s+(\d+)",
        linha
    )

    if resultado_bloco:

        bloco_atual = f"TORRE {int(resultado_bloco.group(1)):02d}"

        return bloco_atual

    #Identificando a unidade.
    resultado_unidade = re.search(
        r"^\s*(\d+)\s+.*?\bAP\s+RESIDENCIAL\b",
        linha
    )

    if resultado_unidade:

        apartamento.clear()
        apartamento.update(novo_apartamento())

        apartamento["Bloco"] = bloco_atual
        apartamento["Unidade"] = int(resultado_unidade.group(1))

        return bloco_atual

    #Identificando as verbas.
    resultado_verba = re.search(
       r"^\s*(\d+)\s+.*?\s+(-?[\d.]+,\d{2})\s*$",
       linha 
    )

    if resultado_verba and apartamento["Unidade"]:

        codigo = resultado_verba.group(1)

        valor = converter_valor(
            resultado_verba.group(2)
        )

        if codigo in VERBAS:

            nome_verba = VERBAS[codigo]

            apartamento[nome_verba] = (
                (apartamento[nome_verba] or 0) + valor
            )

        else:
            print("VERBA NÃO MAPEADA", linha)

        return bloco_atual

    #Identifica o encerramento do boleto.
    if "Total do Boleto" in linha:

        salvar_apartamento(apartamento, apartamentos)

        apartamento.clear()
        apartamento.update(novo_apartamento())

        return bloco_atual

    return bloco_atual

# Converte um valor do formato brasileiro para float.
def converter_valor(valor):
    return float(valor.replace(".", "").replace(",", "."))

#Processa os totais oficiais das verbas.
def processar_totais(linha, totais_pdf):

    resultado = re.search(
       r"^\s*(\d+)\s+.*?\s+(-?[\d.]+,\d{2})\s*$",
       linha 
    ) 

    if resultado:

        codigo = resultado.group(1)

        valor = converter_valor(
            resultado.group(2)
        )

        if codigo in VERBAS:

            nome_verba = VERBAS[codigo]

            totais_pdf[nome_verba] = valor

        else:
            print("TOTAL NÃO MAPEADO", linha)

#Extrai as informações do Eucaliptos
def extrair_eucalipto(caminho_pdf):

    apartamentos = []

    apartamento = novo_apartamento()

    bloco_atual = ""

    totais_pdf = {
        verba: 0 for verba in VERBAS.values()
    }

    chegou_nos_totais = False

    with pdfplumber.open(caminho_pdf) as pdf:

        for pagina in pdf.pages:

            texto = pagina.extract_text() or ""

            linhas = texto.splitlines()

            for linha in linhas:

                #Identifica o inicio dos totais oficiais.
                if "RESUMO DE TAXAS" in linha:

                    chegou_nos_totais = True

                    continue

                #Encerra a extração
                if "RESUMO POR BLOCOS" in linha:

                    df = pd.DataFrame(apartamentos)

                    return df, totais_pdf

                #Processa os totais oficiais
                if chegou_nos_totais:

                    processar_totais(
                        linha,
                        totais_pdf
                    )

                #Processa as unidades
                else:

                    bloco_atual = processar_linha(
                        linha,
                        apartamento,
                        apartamentos,
                        bloco_atual
                    )
        
    df = pd.DataFrame(apartamentos)

    return df, totais_pdf