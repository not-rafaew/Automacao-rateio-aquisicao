# Bibliotecas usadas
import pdfplumber  # Biblioteca para ler PDFs.
import re          # Biblioteca para procurar padrões.
import pandas as pd  # Biblioteca para trabalhar com DataFrames.


# Cria a estrutura de cada apartamento
def novo_apartamento():
    return {
        "Bloco": "",
        "Unidade": "",
        "Vencimento": "",

        "Cota do mês": None,
        "Agua": None,
        "Energia Eletrica": None,
        "Fundo Reserva": None,
        "Consumo de Gas": None,
        "Salão de Festas (Desconto)": None,
    }


# Converte valores brasileiros para float
def converter_valor(valor):
    return float(valor.replace(".", "").replace(",", "."))

# Identifica as posições das despesas pelo cabeçalho
def identificar_despesas(linha):
    despesas = {}

    for indice, texto in enumerate(linha):
        if indice < 4 or not texto:
            continue

        texto = " ".join(texto.upper().split())

        if texto == "COND.":
            despesas["Cota do mês"] = indice
        elif texto in ("FUNDO DE RESERVA", "FUNDO PARA PINTURA"):
            despesas["Fundo Reserva"] = indice
        elif texto == "CONSUMO DE ENERGIA":
            despesas["Energia Eletrica"] = indice
        elif texto == "CONSUMO DE ÁGUA":
            despesas["Agua"] = indice
        elif texto == "DESCONTO SALÃO DE FESTAS":
            despesas["Salão de Festas (Desconto)"] = indice
        elif texto in ("CONSUMO GÁS", "CONSUMO DE GÁS"):
            despesas["Consumo de Gas"] = indice

    # Se encontrou despesas, confere se todas as colunas foram reconhecidas
    if despesas and len(despesas) != len(linha) - 4:
        raise ValueError(f"Cabeçalho com despesas desconhecidas: {linha}")

    return despesas


def processar_linha(linha, apartamentos, despesas):
    if len(linha) < 2:
        return

    texto_unidades = linha[1] or ""
    unidades = re.findall(r"\b000[A-Z0-9]+\b", texto_unidades)

    if not unidades:
        return

    if not despesas or len(linha) != len(despesas) + 4:
        raise ValueError(f"Estrutura de unidade inválida: {linha}")

    quantidade = int(linha[2])
    if len(unidades) != quantidade:
        raise ValueError(f"Quantidade diferente: {unidades}")

    for unidade in unidades:
        apartamento = novo_apartamento()
        apartamento["Bloco"] = "BLOCO"
        apartamento["Unidade"] = unidade.lstrip("0")

        for nome, indice in despesas.items():
            valor = linha[indice]
            if valor:
                apartamento[nome] = converter_valor(valor)

        apartamentos.append(apartamento)


# Processa os totais usando as posições do cabeçalho
def processar_totais(linha, totais_pdf, despesas):
    if not despesas or len(linha) != len(despesas) + 3:
        raise ValueError(f"Estrutura de totais inválida: {linha}")

    for nome, indice in despesas.items():
        # A tabela de totais junta Bloco e Unidades em uma coluna
        texto = linha[indice - 1] or ""
        valor = texto.split("\n")[-1].strip()

        if not re.fullmatch(r"-?[\d.]+,\d{2}", valor):
            raise ValueError(f"Total inválido para {nome}: {texto}")

        totais_pdf[nome] = converter_valor(valor)


def extrair_aurum_oma_noocr(caminho_pdf):
    apartamentos = []
    despesas = {}
    totais_pdf = {
        "Cota do mês": 0,
        "Agua": 0,
        "Energia Eletrica": 0,
        "Fundo Reserva": 0,
        "Consumo de Gas": 0,
        "Salão de Festas (Desconto)": 0,
    }
    quantidade_total = None
    total_geral = None

    with pdfplumber.open(caminho_pdf) as pdf:
        for numero, pagina in enumerate(pdf.pages, start=1):
            print(f"\nPÁGINA {numero}")
            tabelas = pagina.extract_tables(table_settings={
                "vertical_strategy": "lines",
                "horizontal_strategy": "lines",
            })

            for tabela in tabelas:
                for indice, linha in enumerate(tabela):
                    if not linha:
                        continue

                    # Identifica a linha de totais
                    if linha[0] and "Total rateado" in linha[0]:
                        quantidade_total = int(linha[1])
                        total_geral = converter_valor(linha[2])
                        # No PDF novo os valores ficam na linha seguinte
                        if linha[3] and "," not in linha[3]:
                            if indice + 1 >= len(tabela):
                                raise ValueError("Linha de valores totais ausente")
                            linha = tabela[indice + 1]

                        processar_totais(linha, totais_pdf, despesas)
                        continue

                    # Procura o cabeçalho das despesas
                    novas_despesas = identificar_despesas(linha)
                    if novas_despesas:
                        despesas = novas_despesas
                        print("DESPESAS:", despesas)
                        continue

                    processar_linha(linha, apartamentos, despesas)

    df = pd.DataFrame(apartamentos)

    # Confere se todas as unidades foram extraídas
    if quantidade_total is None or len(df) != quantidade_total:
        raise ValueError("Quantidade de unidades diferente do PDF ou total ausente")

    if df.duplicated(subset=["Bloco", "Unidade"]).any():
        raise ValueError("Unidades duplicadas")

    if round(sum(totais_pdf.values()), 2) != total_geral:
        raise ValueError("Soma das despesas diferente do total geral do PDF")

    #Ordena as unidades em ordem numerica
    df = df.sort_values(
        by="Unidade",
        key=lambda coluna: pd.to_numeric(coluna, errors="coerce")
    ).reset_index(drop=True)

    return df, totais_pdf
