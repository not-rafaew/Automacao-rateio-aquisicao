import pdfplumber
import re
import pandas as pd

def novo_apartamento():

    # Estrutura inicial da unidade
    return {
        "Bloco": "",
        "Unidade": "",
        "Cota do mês": None,
        "Fundo de Reserva": None,
        "Taxa Extra - Inst. Molas": None,
        "Taxa Garantidora": None
    }

def converter_valor(valor):

    # Converte o valor monetário para float
    return float(valor.replace(".", "").replace(",", "."))

def salvar_apartamento(apartamento, apartamentos):

    # Salva somente unidades identificadas
    if apartamento["Unidade"]:
        apartamentos.append(apartamento.copy())

def processar_linha(linha, apartamentos):

    linha = linha.strip()

    #Identifica o bloco e a unidade
    resultado = re.match(r"^(\d+)-(\d+)\s", linha)

    if not resultado:
        return

    #Captura todos os valores monetarios
    valores = re.findall(r"R\$\s*([\d.]+,\d{2})", linha)

    #Verifica se a linha possui todos os valores esperados
    if len(valores) != 9:
        raise ValueError(f"Linha com valores incompletos: {linha}")

    #Impede que despesas não mapeadas sejam ignoradas
    if any(converter_valor(v) != 0 for v in valores[4:8]):
        raise ValueError(f"Despesa ou desconto não mapeado: {linha}")

    #Cria um novo apartamento
    apartamento = novo_apartamento()

    #Preenche a identificação
    apartamento["Bloco"] = int(resultado.group(1))
    apartamento["Unidade"] = int(resultado.group(2))

    #Preenche as despesas conforme sua posições
    apartamento["Cota do mês"] = converter_valor(valores[0])
    apartamento["Fundo de Reserva"] = converter_valor(valores[1])
    apartamento["Taxa Extra - Inst. Molas"] = converter_valor(valores[2])
    apartamento["Taxa Garantidora"] = converter_valor(valores[3])

    #Salva o apartamento preenchido
    salvar_apartamento(apartamento, apartamentos)

def processar_totais(linha, totais_pdf):

    linha = linha.strip()

    #Verifica se a linha começa com um valor monetario
    if not linha.startswith("R$"):
        return

    #Captura os valores monetarios
    valores = re.findall(r"R\$\s*([\d.]+,\d{2})", linha)

    #Verifica a quantidade de valores esperados
    if len(valores) != 9:
        return

    #Preenche os totais conforme a posição das despesas
    totais_pdf["Cota do mês"] = converter_valor(valores[0])
    totais_pdf["Fundo de Reserva"] = converter_valor(valores[1])
    totais_pdf["Taxa Extra - Inst. Molas"] = converter_valor(valores[2])
    totais_pdf["Taxa Garantidora"] = converter_valor(valores[3])

def extrair_pedra_do_sol(caminho_pdf):

    apartamentos = []
    totais_pdf = {}

    #Abre o PDF
    with pdfplumber.open(caminho_pdf) as pdf:

        #Percorre todas as paginas
        for pagina in pdf.pages:

            texto = pagina.extract_text()

            if not texto:
                continue

            #Percorre todas as linhas
            for linha in texto.splitlines():

                #Identifica e salva as unidades
                processar_linha(linha, apartamentos)

                #Identifica os totais do PDF
                processar_totais(linha, totais_pdf)

    #Impede a validação sem os totais originais
    if not totais_pdf:
        raise ValueError("Totais do PDF não encontrados")

    #Gera o DataFrame
    df = pd.DataFrame(apartamentos)

    return df, totais_pdf