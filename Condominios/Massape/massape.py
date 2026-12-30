import pdfplumber
import re
import pandas as pd

def novo_apartamento():

    # Estrutura inicial de cada unidade
    return {
        "Bloco": "",
        "Unidade": "",
        "Cota do mês": None,
        "Fundo de Reserva": None
    }

def converter_valor(valor):

    # Converte o formato monetário brasileiro para float
    return float(valor.replace(".", "").replace(",", "."))

def salvar_apartamento(apartamento, apartamentos):

    # Verifica se existe uma unidade identificada
    if apartamento["Unidade"]:

        # Adiciona o apartamento à lista
        apartamentos.append(apartamento)

def processar_linha(linha, apartamento, apartamentos):

    linha = linha.strip()

    # Identifica uma nova unidade
    resultado = re.match(r"^([A-Z]+)-(\d+)", linha)

    if resultado:

        # Salva a unidade anterior
        salvar_apartamento(apartamento, apartamentos)

        # Cria um novo dicionário
        apartamento = novo_apartamento()

        apartamento["Bloco"] = resultado.group(1)
        apartamento["Unidade"] = resultado.group(2)

    # Retorna caso nenhuma unidade tenha sido identificada
    if not apartamento["Unidade"]:
        return apartamento

    # Identifica a cota condominial
    cota = re.search(
        r"Cotas Condominiais\s+([\d.]+,\d{2})$",
        linha
    )

    if cota:
        apartamento["Cota do mês"] = converter_valor(
            cota.group(1)
        )

    # Identifica o fundo de reserva
    fundo = re.search(
        r"Fundo de Reserva\s+([\d.]+,\d{2})$",
        linha
    )

    if fundo:
        apartamento["Fundo de Reserva"] = converter_valor(
            fundo.group(1)
        )

    return apartamento

def processar_totais(linha, totais_pdf):

    linha = linha.strip()

    # Identifica o total das cotas condominiais
    cota = re.search(
        r"Cotas Condominiais\s+[\d,]+\s*%\s+([\d.]+,\d{2})$",
        linha
    )

    if cota:
        totais_pdf["Cota do mês"] = converter_valor(
            cota.group(1)
        )

    # Identifica o total do fundo de reserva
    fundo = re.search(
        r"Fundo de Reserva\s+[\d,]+\s*%\s+([\d.]+,\d{2})$",
        linha
    )

    if fundo:
        totais_pdf["Fundo de Reserva"] = converter_valor(
            fundo.group(1)
        )

def extrair_massape(caminho_pdf):

    apartamentos = []
    apartamento = novo_apartamento()
    totais_pdf = {}

    dentro_unidades = False

    # Abre o PDF
    with pdfplumber.open(caminho_pdf) as pdf:

        # Percorre todas as páginas
        for pagina in pdf.pages:

            texto = pagina.extract_text()

            if not texto:
                continue

            # Percorre as linhas da página
            for linha in texto.splitlines():

                linha = linha.strip()

                # Extrai os totais do resumo contábil
                processar_totais(linha, totais_pdf)

                # Identifica o início da seção de unidades
                if re.match(r"^CS-\d+", linha):
                    dentro_unidades = True

                # Processa as unidades e suas despesas
                if dentro_unidades:

                    apartamento = processar_linha(
                        linha,
                        apartamento,
                        apartamentos
                    )

    # Salva a última unidade do PDF
    salvar_apartamento(apartamento, apartamentos)

    # Gera o DataFrame
    df = pd.DataFrame(apartamentos)

    return df, totais_pdf