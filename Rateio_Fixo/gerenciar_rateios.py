from pathlib import Path
import shutil
import re
import sys

# Identifica o diretorio da automacao
if getattr(sys, "frozen", False):
    PASTA_BASE = Path(sys.executable).resolve().parent
else:
    PASTA_BASE = Path(__file__).resolve().parent.parent

#Diretorio de armazenamento dos rateios fixos
PASTA_RATEIOS = PASTA_BASE / "Dados" / "Rateios_Fixos"



# Função responsavel por cadastrar um novo condominio
def cadastrar_condominio(nome_condominio, caminho_excel):

    # Padroniza o nome do condominio
    nome_condominio = nome_condominio.strip().replace(" ", "_")

    # Valida o nome
    if not re.fullmatch(r"[\w-]+", nome_condominio):

        print("Nome do condominio invalido")

        return False

    # Cria a pasta de rateios caso não exista
    PASTA_RATEIOS.mkdir(parents=True, exist_ok=True)

    # Monta o caminho da planilha
    caminho_destino = PASTA_RATEIOS / f"{nome_condominio}.xlsx"

    # Verifica se o condominio ja existe
    if caminho_destino.exists():

        print("Condominio ja cadastrado")

        return False

    # Copia a planilha
    shutil.copy2(caminho_excel, caminho_destino)

    print("Condominio cadastrado com sucesso!")

    return True


# Função responsavel por listar os condominios cadastrados
def listar_condominios():

    condominios = []

    # Verifica se a pasta existe
    if not PASTA_RATEIOS.exists():

        return condominios

    # Percorre as planilhas cadastradas
    for arquivo in PASTA_RATEIOS.glob("*.xlsx"):

        if arquivo.is_file() and not arquivo.name.startswith("~$"):

            condominios.append(arquivo.stem)

    # Organiza em ordem alfabetica
    condominios.sort()

    return condominios


# Função responsavel por buscar a planilha do condominio
def buscar_planilha(nome_condominio):

    # Padroniza o nome do condominio
    nome_condominio = nome_condominio.strip().replace(" ", "_")

    # Verifica se o condominio esta cadastrado
    if nome_condominio not in listar_condominios():

        print("Condominio não encontrado")

        return None

    # Retorna o caminho da planilha
    return PASTA_RATEIOS / f"{nome_condominio}.xlsx"


# Função responsavel por atualizar a planilha cadastrada
def atualizar_planilha(nome_condominio, df):

    # Busca a planilha cadastrada
    caminho = buscar_planilha(nome_condominio)

    if caminho is None:

        return False

    # Salva primeiro em um arquivo temporario
    caminho_temporario = caminho.with_suffix(".tmp.xlsx")

    try:

        df.to_excel(caminho_temporario, index=False)

        # Substitui a planilha anterior
        caminho_temporario.replace(caminho)

    finally:

        if caminho_temporario.exists():

            caminho_temporario.unlink()

    print("Planilha atualizada com sucesso!")

    return True