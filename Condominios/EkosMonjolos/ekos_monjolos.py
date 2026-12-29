import pdfplumber
import pandas as pd
import re


def converter_valor(valor):
    return float(valor.replace(".", "").replace(",", "."))


def novo_apartamento():
    return {
        "Bloco": "",
        "Unidade": "",
        "Cota do mês": None,
        "Fundo de Reserva": None,
        "Água e Esgoto": None,
        "Energia Elétrica": None
    }

def processar_linha(linha, apartamentos):

    resultado = re.fullmatch(
        r"(\d+)\s+(\d+)\s+"
        r"(\d{2}/\d{2}/\d{4})\s+"
        r"(-?[\d.]+,\d{2})\s+"
        r"(-?[\d.]+,\d{2})\s+"
        r"(-?[\d.]+,\d{2})\s+"
        r"(-?[\d.]+,\d{2})\s+"
        r"(-?[\d.]+,\d{2})",
        linha.strip()
    )

    if resultado:

        apartamento = novo_apartamento()

        apartamento["Unidade"] = f"APT {resultado.group(1)}"
        apartamento["Bloco"] = f"BL {resultado.group(2)}"

        apartamento["Água e Esgoto"] = converter_valor(resultado.group(4))

        apartamento["Fundo de Reserva"] = converter_valor(resultado.group(5))

        apartamento["Energia Elétrica"] = converter_valor(resultado.group(6))

        apartamento["Cota do mês"] = converter_valor(resultado.group(7))

        apartamentos.append(apartamento)

def processar_totais(linha, totais_pdf):

    resultado = re.fullmatch(
        r"\d+\s+cobranças\s+"
        r"(-?[\d.]+,\d{2})\s+"
        r"(-?[\d.]+,\d{2})\s+"
        r"(-?[\d.]+,\d{2})\s+"
        r"(-?[\d.]+,\d{2})\s+"
        r"(-?[\d.]+,\d{2})",
        linha.strip()
    )

    if resultado:

        totais_pdf["Água e Esgoto"] = converter_valor(resultado.group(1))

        totais_pdf["Fundo de Reserva"] = converter_valor(resultado.group(2))

        totais_pdf["Energia Elétrica"] = converter_valor(resultado.group(3))

        totais_pdf["Cota do mês"] = converter_valor(resultado.group(4))


def extrair_ekos_monjolos(caminho_pdf):

    apartamentos = []

    totais_pdf = {
        "Cota do mês": 0,
        "Fundo de Reserva": 0,
        "Água e Esgoto": 0,
        "Energia Elétrica": 0
    }

    with pdfplumber.open(caminho_pdf) as pdf:

        for pagina in pdf.pages:

            texto = pagina.extract_text() or ""

            for linha in texto.splitlines():

                linha = linha.strip()

                processar_linha(linha, apartamentos)

                processar_totais(linha, totais_pdf)

    df = pd.DataFrame(apartamentos)

    return df, totais_pdf