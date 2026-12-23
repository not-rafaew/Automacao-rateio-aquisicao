# Bibliotecas usadas
from pathlib import Path
import shutil
import re
import sys
import json

# Importa as funções de leitura e validação das planilhas
from Rateio_Fracao.rateio_fracao import (
    ler_planilha,
    higienizar_planilha,
    validar_fracoes,
    identificar_despesas
)

# Identifica o diretorio da automação
if getattr(sys, "frozen", False):
    PASTA_BASE = Path(sys.executable).resolve().parent
else:
    PASTA_BASE = Path(__file__).resolve().parent.parent

# Diretorio de armazenamento dos rateios por fração
PASTA_FRACOES = PASTA_BASE / "Dados" / "Rateios_Fracao"

# Função responsavel por cadastrar um novo condominio
def cadastrar_condominio(nome_condominio, caminho_excel):

    #Padroniza o nome do condominio
    nome_condominio = nome_condominio.strip().replace(" ", "_")

    #Valida o nome
    if not re.fullmatch(r"[\w-]+", nome_condominio):

        print("Nome do condominio invalido")
        return False

    #Cria a pasta de frações caso não exista
    PASTA_FRACOES.mkdir(parents=True, exist_ok=True)

    caminho_destino = PASTA_FRACOES / f"{nome_condominio}.xlsx"

    #Impede o cadastro de condominios duplicados
    if caminho_destino.exists():
        print("Condominio ja cadastrado")
        return False

    # Realiza a leitura e validação da planilha
    df = ler_planilha(caminho_excel)
    df = higienizar_planilha(df)

    #Captura as informações da validação
    validacao = validar_fracoes(df)

    #Armazena a planilha original apos as validações
    shutil.copy2(caminho_excel, caminho_destino)

    print("Condominio cadastrado com sucesso!")

    #Retorna a confirmação e os dados da validação
    return {
        "sucesso": True,
        "validacao": validacao
    }

#Função responsavel por listar os condominios cadastrados
def listar_condominios():

    condominios = []

    #Verifica se a pasta existe
    if not PASTA_FRACOES.exists():

        return condominios

    #Percorre as planilhas cadastradas
    for arquivo in PASTA_FRACOES.glob("*.xlsx"):

        if arquivo.is_file() and not arquivo.name.startswith("~$"):

            condominios.append(arquivo.stem)

    #Organiza em ordem alfabetica
    condominios.sort()

    return condominios

#Função responsavel por buscar a planilha do condominio
def buscar_planilha(nome_condominio):

    #Padroniza o nome do condominio
    nome_condominio = nome_condominio.strip().replace(" ", "_")

    #Verifica se o condominio esta cadastrado
    if nome_condominio not in listar_condominios():

        print("Condominio não encontrado")
        return None

    #Retorna o caminho da planilha
    return PASTA_FRACOES / f"{nome_condominio}.xlsx"

# Função responsavel por salvar as configurações das despesas
def salvar_configuracoes(nome_condominio, despesas):

    #Padroniza o nome do condominio
    nome_condominio = nome_condominio.strip().replace(" ", "_")

    #Verifica se o condominio esta cadastrado
    if buscar_planilha(nome_condominio) is None:
        raise ValueError("Condominio não cadastrado")

    #Cria o dicionario de configurações
    configuracoes = {}

    #Percorre as despesas e armazena somente tipo de rateio
    for nome, dados in despesas.items():

        configuracoes[nome] = dados["tipo"]

    #Define o caminho do arquivo JSON
    caminho_json = PASTA_FRACOES / f"{nome_condominio}.json"

    #Salva as configurações no arquivo JSON
    with open(caminho_json, "w", encoding="utf=8") as arquivo:

        json.dump(
            configuracoes,
            arquivo,
            ensure_ascii=False,
            indent=4
        )

    print("Configurações salvas com sucesso!")

    return True

#Função responsavel por carregar as configurações das despesas
def carregar_configuracoes(nome_condominio):

    #Padroniza o nome do condominio
    nome_condominio = nome_condominio.strip().replace(" ", "_")

    #Verifica se o condominio esta cadastrado
    if buscar_planilha(nome_condominio) is None:
        raise ValueError("Condominio não cadastrado")

    #Define o caminho do arquivo JSON
    caminho_json = PASTA_FRACOES / f"{nome_condominio}.json"

    #Retorna um dicionario vazio caso não existam configurações
    if not caminho_json.exists():
        return {}

    #Abre o arquivo JSON para leitura
    with open(caminho_json, "r", encoding="utf-8") as arquivo:

        configuracoes = json.load(arquivo)

    #Retorna as configurações armazenadas
    return configuracoes

#Função responsavel por carregar as despesas do condominio
def carregar_despesas_condominio(nome_condominio):

    #Padroniza o nome do condominio
    nome_condominio = nome_condominio.strip().replace(" ", "_")

    #Localiza a planilha de referencia
    caminho_excel = buscar_planilha(nome_condominio)

    #Verifica se o condominio esta cadastrado
    if caminho_excel is None:
        raise ValueError("Condominio não cadastrado")

    #Define o caminho das configurações
    caminho_json = PASTA_FRACOES / f"{nome_condominio}.json"

    # Carrega as configurações caso o JSON exista
    if caminho_json.exists():
        return carregar_configuracoes(nome_condominio)

    #Leitura e higienização da planilha original
    df = ler_planilha(caminho_excel)
    df = higienizar_planilha(df)

    #Identifica as despesas presentes na planilha
    despesas = identificar_despesas(df)

    #Cria as configurações iniciais
    configuracoes = {}

    #Adiciona as despesas sem definir o tipo de rateio
    for nome in despesas:

        configuracoes[nome] = None

    return configuracoes

#Função responsavel por obter a quantidade de unidades do condominio
def obter_quantidade_unidades(nome_condominio):

    #Localiza a planilha de referencia
    caminho_excel = buscar_planilha(nome_condominio)

    #Verifica se o cndominio esta cadastrado
    if caminho_excel is None:
        raise ValueError("Condominio não cadastrado")

    #Carrega a planilha de referencia
    df = ler_planilha(caminho_excel)

    #Higieniza os dados da planilha
    df = higienizar_planilha(df)

    #Valida as unidades e suas respectivas frações
    validar_fracoes(df)

    #Retorna a quantidade de unidades
    return len(df)

if __name__ == "__main__":

    caminho_excel = "Dados/Entrada/Aquisição - Janeiro-27 - Condomínio Rossi Ideal Vila Guandu Sape.xlsx"

    resultado = cadastrar_condominio(
        "Sape_Teste",
        caminho_excel
    )

    print(resultado)