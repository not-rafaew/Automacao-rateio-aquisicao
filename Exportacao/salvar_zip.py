from zipfile import ZipFile, ZIP_DEFLATED
from pathlib import Path

#Compactar os arquivos da aquisição
def salvar_zip (arquivos, caminho_saida):

    with ZipFile(caminho_saida, "w", ZIP_DEFLATED) as zip_saida:

        for arquivo in arquivos:

            arquivo = Path(arquivo)

            zip_saida.write(
                arquivo,
                arcname=arquivo.name
            )

