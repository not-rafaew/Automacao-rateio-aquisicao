
#Bibliotecas usadas
import pdfplumber
import re
import pandas as pd


#Esses campos serão preenchidos conforme as informações forem encontradas no PDF.
def novo_apartamento():
    return {
        "Bloco": "",
        "Unidade": "",
        "Cota do mês": None,
        "Fundo de Reserva": None,
        "Água": None,
        "Energia Área Comum": None,
    }


#-------------------------------------------------------------------------------------------------------#
#Salva o apartamento atual na lista.
def salvar_apartamento(apartamento, apartamentos):

    #Só salva se existir uma unidade cadastrada.
    if apartamento["Unidade"]:
        apartamentos.append(apartamento.copy())


#-------------------------------------------------------------------------------------------------------#
#Processa uma linha do PDF, identifica o tipo de informação
#E preenche os dados do apartamento atual.
def processar_linha(linha, apartamento, apartamentos):

    #IDENTIFICANDO APARTAMENTO
    resultado = re.search(
        r"BL(\d+)\s*-\s*(\d+)",
        linha
    )

    if resultado:
        salvar_apartamento(apartamento, apartamentos)

        apartamento.clear()
        apartamento.update(novo_apartamento())

        apartamento["Bloco"] = f"BL{int(resultado.group(1)):02d}"
        apartamento["Unidade"] = int(resultado.group(2))

        return

    #Só processa despesas se existir uma unidade.
    if not apartamento["Unidade"]:
        return

    #DESPESAS

    #Cota do mês
    resultado_cota_do_mes = re.search(
        r"PRINCIPAL\s*->\s*COTA CONDOMINIAL.*?R\$\s*(-?[\d.]+,\d+)",
        linha
    )

    if resultado_cota_do_mes:

        apartamento["Cota do mês"] = converter_valor(
            resultado_cota_do_mes.group(1)
        )

        return

    #Água
    resultado_agua = re.search(
        r"PRINCIPAL\s*->\s*ÁGUA.*?R\$\s*(-?[\d.]+,\d+)",
        linha
    )

    if resultado_agua:

        apartamento["Água"] = converter_valor(
            resultado_agua.group(1)
        )

        return

    #Energia Área Comum
    resultado_energia_area_comum = re.search(
        r"PRINCIPAL\s*->\s*ENERGIA.*?R\$\s*(-?[\d.]+,\d+)",
        linha
    )

    if resultado_energia_area_comum:

        apartamento["Energia Área Comum"] = converter_valor(
            resultado_energia_area_comum.group(1)
        )

        return

    #Fundo de Reserva
    resultado_fundo_de_reserva = re.search(
        r"FUNDO DE RESERVA\s*->\s*FUNDO DE RESERVA.*?R\$\s*(-?[\d.]+,\d+)",
        linha
    )

    if resultado_fundo_de_reserva:

        apartamento["Fundo de Reserva"] = converter_valor(
            resultado_fundo_de_reserva.group(1)
        )

        return


#-------------------------------------------------------------------------------------------------------#
#Extrai as informações dos boletos do condominio Conquista Norte.
def extrair_conquista_norte(caminho_pdf):

    apartamentos = []

    apartamento = novo_apartamento()

    totais_pdf = {
        "Cota do mês": 0,
        "Fundo de Reserva": 0,
        "Água": 0,
        "Energia Área Comum": 0,
    }

    chegou_nos_totais = False

    with pdfplumber.open(caminho_pdf) as pdf:

        for pagina in pdf.pages:

            texto = pagina.extract_text() or ""

            linhas = texto.splitlines()

            for linha in linhas:

                #Ao encontrar a seção de totais.
                if "SOMA DAS VERBAS" in linha:

                    chegou_nos_totais = True

                    continue

                if chegou_nos_totais:

                    processar_totais(
                        linha,
                        totais_pdf
                    )

                else:

                    processar_linha(
                        linha,
                        apartamento,
                        apartamentos
                    )

    salvar_apartamento(apartamento, apartamentos)

    df = pd.DataFrame(apartamentos)

    return df, totais_pdf


#-------------------------------------------------------------------------------------------------------#
#Converte um valor do formato brasileiro para float.
def converter_valor(valor):

    return float(valor.replace(".", "").replace(",", "."))


#-------------------------------------------------------------------------------------------------------#
#Processar os totais.
def processar_totais(linha, totais_pdf):

    #Cota do mês
    resultado_cota_do_mes = re.search(
        r"PRINCIPAL\s*->\s*COTA CONDOMINIAL.*?R\$\s*(-?[\d.]+,\d+)",
        linha
    )

    if resultado_cota_do_mes:

        totais_pdf["Cota do mês"] = converter_valor(
            resultado_cota_do_mes.group(1)
        )

        return

    #Água
    resultado_agua = re.search(
        r"PRINCIPAL\s*->\s*ÁGUA.*?R\$\s*(-?[\d.]+,\d+)",
        linha
    )

    if resultado_agua:

        totais_pdf["Água"] = converter_valor(
            resultado_agua.group(1)
        )

        return

    #Energia Área Comum
    resultado_energia_area_comum = re.search(
        r"PRINCIPAL\s*->\s*ENERGIA.*?R\$\s*(-?[\d.]+,\d+)",
        linha
    )

    if resultado_energia_area_comum:

        totais_pdf["Energia Área Comum"] = converter_valor(
            resultado_energia_area_comum.group(1)
        )

        return

    #Fundo de Reserva
    resultado_fundo_de_reserva = re.search(
        r"FUNDO DE RESERVA\s*->\s*FUNDO DE RESERVA.*?R\$\s*(-?[\d.]+,\d+)",
        linha
    )

    if resultado_fundo_de_reserva:

        totais_pdf["Fundo de Reserva"] = converter_valor(
            resultado_fundo_de_reserva.group(1)
        )

        return
