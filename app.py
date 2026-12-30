from flask import Flask, render_template, request, send_file, jsonify, url_for
import tempfile
from pathlib import Path
import webbrowser
import threading
from datetime import datetime
from uuid import uuid4, UUID
from hashlib import sha256
from io import BytesIO
import shutil


from Condominios.Marechal.marechal import extrair_marechal
from Condominios.Ilhabela.ilhabela import extrair_ilhabela
from Condominios.DuetBarra.duet_barra import extrair_duet
from Condominios.Aurum.Aurum_v2 import extrair_aurum
from Condominios.DezRamos.Dez_Ramos import extrair_dez_ramos
from Condominios.GrandVille.GrandVille import extrair_grandville
from Condominios.SierraAndorra.Sierra_Andorra import extrair_sierraandorra
from Condominios.SolLife.Sol_Life import extrair_sollife
from Condominios.Sol_Engenho.Sol_Engenho import extrair_soldoengenho
from Condominios.Aleixo.Aleixo import extrair_aleixo
from Condominios.Conviva.Conviva import extrair_conviva
from Condominios.Esplendor.Esplendor import extrair_esplendor
from Condominios.Bougainvillea.Bougainvillea import extrair_bougainvillea
from Condominios.Aurum.Aurum_OMA import extrair_aurum_oma
from Condominios.Aurum.Aurum_OMA_NOOCR import extrair_aurum_oma_noocr
from Condominios.Sapucaia.sapucaia import extrair_sapucaia
from Condominios.Eucalipto.Eucalipto import extrair_eucalipto
from Condominios.EkosMonjolos.ekos_monjolos import extrair_ekos_monjolos
from Condominios.Marambaia.marambaia import extrair_jardim_marambaia
from Condominios.Massape.massape import extrair_massape
from Condominios.PedraDoSol.pedra_do_sol import extrair_pedra_do_sol

from Exportacao.layout_revo import montar_layout_revo
from Exportacao.validacao import gerar_validacao
from Exportacao.salvar_validacao import salvar_validacao
from Exportacao.salvar_csv import salvar_csv
from Exportacao.salvar_excel import salvar_excel
from Exportacao.salvar_excel_aleixo import salvar_excel_aleixo
from Exportacao.salvar_zip import salvar_zip

#Rateios Excel
from Rateio_Excel.PrimeiroDeMaio.primeiro_de_maio import extrair_primeiro_de_maio
from Rateio_Excel.GildoDeFreitas.gildo_de_freitas import extrair_gildo_de_freitas
from Rateio_Excel.MarechalHermes.marechal_hermes import extrair_marechal_hermes
from Rateio_Excel.NovolarMoinho.novolar_moinho import extrair_novolar_moinho
from Rateio_Excel.NovolarMoinho.salvar_csv_novolar import salvar_csv_novolar
from Rateio_Excel.SaoJoao.sao_joao import extrair_sao_joao


# Rateios Fixos
from Rateio_Fixo.gerenciar_rateios import (
    cadastrar_condominio,
    listar_condominios,
    buscar_planilha,
    atualizar_planilha
)

from Rateio_Fixo.rateio_fixo import (
    ler_planilha,
    higienizar_planilha,
    gerar_aquisicao_fixa,
    validar_rateio,
    resumir_despesas
)

import re

from Rateio_Fixo.rateio_fixo import (
    ler_planilha,
    higienizar_planilha
)

# Rateios por Fração
from Rateio_Fracao.gerenciar_fracoes import (
    cadastrar_condominio as cadastrar_condominio_fracao,
    listar_condominios as listar_condominios_fracao,
    buscar_planilha as buscar_planilha_fracao,
    carregar_despesas_condominio,
    salvar_configuracoes,
    obter_quantidade_unidades,
)

from Rateio_Fracao.rateio_fracao import (
    executar_rateio_fracao,
    preparar_exportacao,
    consolidar_totais
)

app = Flask(__name__)
pasta_resultados = tempfile.TemporaryDirectory()

#armazena temporariamente as aquisições fixas geradas
aquisicoes_fixas = {}

#Armazena temporariamente as aquisições por fração geradas
aquisicoes_fracoes = {}

#Impede duas finalizações simultaneas
bloqueio_rateio = threading.Lock()

extratores = {
    "marechal": extrair_marechal,
    "ilhabela": extrair_ilhabela,
    "duet_barra": extrair_duet,
    "aurum": extrair_aurum,
    "dez_ramos": extrair_dez_ramos,
    "grandville": extrair_grandville,
    "sierra_andorra": extrair_sierraandorra,
    "sol_life": extrair_sollife,
    "sol_engenho": extrair_soldoengenho,
    "aleixo": extrair_aleixo,
    "conviva": extrair_conviva,
    "esplendor": extrair_esplendor,
    "bougainvillea": extrair_bougainvillea,
    "aurum_oma": extrair_aurum_oma,
    "aurum_oma_noocr": extrair_aurum_oma_noocr,
    "sapucaia": extrair_sapucaia,
    "eucalipto": extrair_eucalipto,
    "ekos_monjolos": extrair_ekos_monjolos,
    "marambaia": extrair_jardim_marambaia,
    "massape": extrair_massape,
    "pedra_do_sol": extrair_pedra_do_sol,
}

# Nomes dos condominios para exportação
nomes_condominios = {
    "aleixo": "Aleixo",
    "aurum": "Aurum",
    "aurum_oma": "Aurum",
    "aurum_oma_noocr": "Aurum",
    "bougainvillea": "Bougainvillea",
    "conviva": "Conviva",
    "dez_ramos": "Dez Ramos",
    "duet_barra": "Duet Barra",
    "esplendor": "Esplendor",
    "grandville": "Grand Ville",
    "ilhabela": "Ilhabela",
    "marechal": "Marechal",
    "sapucaia": "Sapucaia",
    "sierra_andorra": "Sierra Andorra",
    "sol_engenho": "Sol do Engenho",
    "sol_life": "Sol Life",
    "eucalipto": "Reserva dos Eucaliptos II",
    "ekos_monjolos": "Ekos Monjolos",
    "marambaia": "Jardim Marambaia",
    "massape": "Massape",
    "pedra_do_sol": "Pedra do Sol",
}

#Conversores de planilhas excel
extratores_excel = {
    "primeiro_de_maio": extrair_primeiro_de_maio,
    "gildo_de_freitas": extrair_gildo_de_freitas,
    "marechal_hermes": extrair_marechal_hermes,
    "novolar_moinho": extrair_novolar_moinho,
    "sao_joao": extrair_sao_joao,
}

#Nomes dos condominios de rateio Excel
nomes_condominios_excel = {
    "primeiro_de_maio": "PrimeiroDeMaio",
    "gildo_de_freitas": "GildoDeFreitas",
    "marechal_hermes": "MarechalHermes",
    "novolar_moinho": "NovolarMoinho",
    "sao_joao": "SaoJoao",
}

@app.route("/", methods=["GET", "POST"])
def inicio():
    
    if request.method == "POST":

        condominio = request.form.get("condominio")
        arquivo = request.files.get("arquivo")

        vencimento = request.form.get("vencimento")
        competencia = request.form.get("competencia")

        if not vencimento or not competencia:
            return render_template(
                "index.html",
                erro="Selecione o vencimento e a competência"
            )

        try:
            vencimento = datetime.strptime(
                vencimento, "%Y-%m-%d"
            ).strftime("%d/%m/%Y")

            competencia = datetime.strptime(
                competencia, "%Y-%m"
            ).strftime("%m/%Y")

        except ValueError:
            return render_template(
                "index.html",
                erro="Formato de data invalido."
            )

        if not condominio:
            return render_template(
                "index.html",
                erro="Selecione um condominio"
            )

        if not arquivo or arquivo.filename == "":
            return render_template(
                "index.html",
                erro="Selecione um arquivo PDF."
            )

        if not arquivo.filename.lower().endswith(".pdf"):
            return render_template(
                "index.html",
                erro="O arquivo selecionado deve ser um PDF"
            )

        print ("Condominio:", condominio)
        print ("Arquivo", arquivo.filename)

        with tempfile.TemporaryDirectory() as pasta_temporaria:

            caminho_pdf = Path(pasta_temporaria) / arquivo.filename

            arquivo.save(caminho_pdf)

            print ("PDF salvo em:")
            print (caminho_pdf)

            print ("Arquivo existe?")
            print (caminho_pdf.exists())

            extrator = extratores[condominio]

            
            pendencias = []
            novas_despesas = []

            #Marambaia possui uma validação adicional de cobertura
            if condominio == "marambaia":
                df, totais_pdf, pendencias, novas_despesas = (
                    extrator(caminho_pdf)
                )

            else:
                df, totais_pdf = extrator(caminho_pdf)

            df["Vencimento"] = vencimento

            print(df.columns.tolist())
            print(totais_pdf)
            
            # Gera a validação das despesas
            relatorio = gerar_validacao(
                df,
                totais_pdf,
                condominio
            )

            # Verifica a validação geral
            aprovado = bool(relatorio) and all(
                verba["Status"] == "OK"
                for verba in relatorio
            ) and not pendencias

            # Montar o layout Revo
            df = montar_layout_revo(df, competencia)

            # Identificar único da geração
            identificador = str(uuid4())

            # Cria a pasta dos resultados
            pasta_saida = (
                Path(pasta_resultados.name)
                / identificador.replace("-", "")
            )

            pasta_saida.mkdir()

            #Nome do conominio
            nome_condominio = nomes_condominios[condominio]

            #Identifica o mes e o ano da competencia
            mes, ano = competencia.split("/")

            # Nome dos arquivos da aquisição
            nome_aquisicao = f"aquisicao_{mes}_{ano}_{nome_condominio}"

            # Caminhos dos arquivos
            caminho_csv = pasta_saida / f"{nome_aquisicao}.csv"
            caminho_excel = pasta_saida / f"{nome_aquisicao}.xlsx"
            caminho_validacao = pasta_saida / "validacao.xlsx"

            #Nome padronizado do quadro de rateio 
            caminho_pdf_renomeado =  (
                pasta_saida /
                f"13.QUADRO_DE_RATEIO_{nome_condominio}_{mes}_{ano}.pdf"
            )

            # Caminho do aqruivo ZIP
            caminho_zip = pasta_saida / "aquisicao.zip"

            #Exportar a aquisicao em CSV
            salvar_csv(df, caminho_csv)

            #Exportar a aquisicao em Excel
            if condominio == "aleixo":
                salvar_excel_aleixo(df, caminho_excel)
            else:
                salvar_excel(df, caminho_excel)

            # Exportar a validacao
            salvar_validacao(relatorio, caminho_validacao)

            #Copiar o PDF original com o novo nome
            shutil.copy2(caminho_pdf, caminho_pdf_renomeado)

            #Compactar os arquivos
            salvar_zip(
                [
                    caminho_csv,
                    caminho_excel,
                    caminho_validacao,
                    caminho_pdf_renomeado
                ],
                caminho_zip
            )

            # Envia os resultados para o front-end
            return render_template (
                "index.html",
                relatorio=relatorio,
                aprovado=aprovado,
                identificador=identificador,
                condominio=condominio,
                pendencias=pendencias ,
                novas_despesas=novas_despesas
            )

    return render_template("index.html")

@app.route("/download/<uuid:identificador>/<tipo>")
def download(identificador, tipo):

    arquivos = {
        "completa": "aquisicao.zip"
    }

    if tipo not in arquivos:
        return "Arquivo inválido", 404

    caminho = (
        Path(pasta_resultados.name)
        / identificador.hex
        / arquivos[tipo]
    )

    if not caminho.exists():
        return "Arquivo não encontrado", 404

    return send_file(
        caminho,
        as_attachment=True,
        download_name=arquivos[tipo]
    )

#RATEIO FIXO
# Rota responsavel pela tela de rateios fixos
@app.route("/rateio-fixo")
def rateio_fixo():

    return render_template(
        "rateio_fixo.html",
        condominios=listar_condominios()
    )


# Rota responsavel pelo cadastro de condominios
@app.route("/rateio-fixo/cadastrar", methods=["POST"])
def cadastrar_rateio_fixo():

    nome = request.form.get("nome", "").strip()
    arquivo = request.files.get("arquivo")

    # Valida o nome do condominio
    if not nome or not re.fullmatch(r"[\w -]+", nome):

        return render_template(
            "rateio_fixo.html",
            condominios=listar_condominios(),
            erro="Nome do condomínio inválido"
        )

    # Valida o arquivo
    if not arquivo or not arquivo.filename.lower().endswith(".xlsx"):

        return render_template(
            "rateio_fixo.html",
            condominios=listar_condominios(),
            erro="Selecione uma planilha Excel (.xlsx)"
        )

    # Salva temporariamente a planilha enviada
    with tempfile.TemporaryDirectory() as pasta:

        caminho_excel = Path(pasta) / "referencia.xlsx"

        arquivo.save(caminho_excel)

        # Valida a estrutura da planilha
        try:

            df = ler_planilha(caminho_excel)
            df = higienizar_planilha(df)

            colunas_obrigatorias = [
                "Bloco",
                "Unidade",
                "Vencimento",
                "Competencia",
                "DescontoPontualidade",
                "Valor Negociado",
                "Livre2",
                "Livre3",
                "Livre4",
                "Livre5",
                "Cota do mês"
            ]

            if (
                df.empty
                or not df.columns.is_unique
                or not all(
                    coluna in df.columns
                    for coluna in colunas_obrigatorias
                )
            ):

                return render_template(
                    "rateio_fixo.html",
                    condominios=listar_condominios(),
                    erro="Planilha fora do layout de aquisição"
                )

        except Exception:

            return render_template(
                "rateio_fixo.html",
                condominios=listar_condominios(),
                erro="Não foi possível ler a planilha"
            )

        # Cadastra o condominio
        cadastrado = cadastrar_condominio(
            nome,
            caminho_excel
        )

    if not cadastrado:

        return render_template(
            "rateio_fixo.html",
            condominios=listar_condominios(),
            erro="Não foi possível cadastrar o condomínio"
        )

    return render_template(
        "rateio_fixo.html",
        condominios=listar_condominios(),
        sucesso="Condomínio cadastrado com sucesso!"
    )

# Rota responsavel por gerar uma aquisição fixa
@app.route("/rateio-fixo/gerar", methods=["POST"])
def gerar_rateio_fixo():

    condominio = request.form.get("condominio")
    vencimento = request.form.get("vencimento")
    competencia = request.form.get("competencia")

    # Busca a planilha cadastrada
    caminho = buscar_planilha(condominio or "")

    if caminho is None:

        return render_template(
            "rateio_fixo.html",
            condominios=listar_condominios(),
            erro="Condominio não encontrado"
        )

    try:

        # Formata o vencimento
        vencimento = datetime.strptime(
            vencimento or "", "%Y-%m-%d"
        ).strftime("%d/%m/%Y")

        # Formata a competencia
        competencia = datetime.strptime(
            competencia or "", "%Y-%m"
        ).strftime("%m/%Y")

        # Identifica a versão da planilha original
        versao_original = sha256(
            caminho.read_bytes()
        ).hexdigest()

        # Gera a aquisição fixa
        df_original, df_atualizado = gerar_aquisicao_fixa(
            caminho,
            vencimento,
            competencia
        )

        # Valida a integridade da aquisição
        validacao = validar_rateio(
            df_original,
            df_atualizado
        )

        if not all(validacao.values()):

            raise ValueError(
                "Falha na validação da aquisição"
            )

        # Resume as despesas
        resumo = resumir_despesas(df_atualizado)

        # Calcula o total das despesas
        total = sum(
            despesa["Total"]
            for despesa in resumo
        )

        # Verifica se a referencia mudou durante a geração
        if sha256(caminho.read_bytes()).hexdigest() != versao_original:

            raise ValueError("A planilha foi alterada. Gere Novamente.")

        # identifica a aquisição gerada
        identificador = str(uuid4())

        #armazena temporariamente a aquisição
        aquisicoes_fixas[identificador] = {
            "Condominio": condominio,
            "DataFrame": df_atualizado,
            "Versao": versao_original
        }


    except Exception as erro:

        return render_template(
            "rateio_fixo.html",
            condominios=listar_condominios(),
            erro=str(erro)
        )

    # Envia os resultados para a tela
    return render_template(
        "rateio_fixo.html",
        condominios=listar_condominios(),
        condominio_selecionado=condominio,
        vencimento_gerado=vencimento,
        competencia_gerada=competencia,
        quantidade_unidades=len(df_atualizado),
        resumo=resumo,
        total=total,
        identificador=identificador
    )

#Rota responsavel por finalizar a aquisição fixa
@app.route("/rateio-fixo/finalizar", methods=["POST"])
def finalizar_rateio_fixo():

    identificador = request.form.get("identificador")

    with bloqueio_rateio:

        # Busca a aquisição gerada
        aquisicao = aquisicoes_fixas.get(identificador)

        if aquisicao is None:

            return render_template(
                "rateio_fixo.html",
                condominios=listar_condominios(),
                erro="Aquisição não encontrada ou ja finalizada"
            )

        condominio = aquisicao["Condominio"]
        df = aquisicao["DataFrame"]

        try: 

            #Padroniza o nome do arquivo de aquisição
            competencia = df["Competencia"].iloc[0]
            mes, ano = competencia.split("/")
            nomes_condominio = condominio.replace(" ", "_")

            nome_aquisicao = f"aquisicao_{mes}_{ano}_{nomes_condominio}.csv"

            #Busca a planilha de referencia
            caminho = buscar_planilha(condominio)

            #Verifica se a referencia continua sendo a mesma
            if (
                caminho is None
                or sha256(caminho.read_bytes()).hexdigest()
                != aquisicao["Versao"]
            ):

                raise ValueError(
                    "A referencia foi alterada. Gere novamente"
                )

            # Gere temporariamente o CSV
            with tempfile.TemporaryDirectory() as pasta:

                caminho_csv = Path(pasta) / "aquisicao.csv"

                salvar_csv(df, caminho_csv)

                arquivo_csv = BytesIO(
                    caminho_csv.read_bytes()
                )

            # Substitui a planilha de referencia
            atualizado = atualizar_planilha(
                condominio,
                df
            )

            if not atualizado:

                raise ValueError(
                    "Não foi possivel atualizar a planilha"
                )

            #Remove a aqusição temporariamente
            aquisicoes_fixas.pop(identificador)

        except Exception as erro:

            return render_template(
                "rateio_fixo.html",
                condominios=listar_condominios(),
                erro=str(erro)
            )

    #Disponibiliza o csv para download
    return send_file(
        arquivo_csv,
        as_attachment=True,
        download_name=nome_aquisicao,
        mimetype="text/csv"
    )

#RATEIO EXCEL
# Rota responsavel pela geração de aquisições por excel
@app.route("/rateio-excel", methods=["GET", "POST"])
def rateio_excel():

    if request.method == "POST":

        condominio = request.form.get("condominio")
        arquivo = request.files.get("arquivo")

        competencia = request.form.get("competencia")
        vencimento = request.form.get("vencimento")

        try:

            #Valida o condominio selecionado
            if condominio not in extratores_excel:
                raise ValueError("Selecione um condominio valido")

            #Valida o arquivo enviado
            if not arquivo or not arquivo.filename.lower().endswith(".xlsx"):
                raise ValueError("Selecione uma planilha Excel (.xlsx)")

            #Formata a competencia
            competencia = datetime.strptime(
                competencia or "", "%Y-%m"
            ).strftime("%m/%Y")

            # Formata o vencimento
            vencimento = datetime.strptime(
                vencimento or "", "%Y-%m-%d"
            ).strftime("%d/%m/%Y")

            # Salva temporariamente a planilha
            with tempfile.TemporaryDirectory() as pasta:

                caminho_excel = Path(pasta) / "rateio.xlsx"

                arquivo.save(caminho_excel)

                #Busca o conversor do condominio
                extrator = extratores_excel[condominio]
                
                #Processa a planilha
                df, total_excel = extrator(
                    caminho_excel,
                    competencia,
                    vencimento
                )

                #Monta o layout Revo
                df = montar_layout_revo(df, competencia)

                #Identificador unico da aquisição
                identificador = str(uuid4())

                #Cria a pasta dos resultados
                pasta_saida = (
                    Path(pasta_resultados.name)
                    / identificador.replace("-", "")
                )

                pasta_saida.mkdir()

                #Padroniza o nome da aqusição
                nome_condominio = nomes_condominios_excel[condominio]

                mes, ano = competencia.split("/")

                nome_aquisicao = (
                    f"aquisicao_{mes}_{ano}_{nome_condominio}"
                )

                #Caminhos dos arquivos
                caminho_csv = pasta_saida / f"{nome_aquisicao}.csv"

                caminho_aquisicao_excel = (
                    pasta_saida / f"{nome_aquisicao}.xlsx"
                )

                caminho_excel_original = (
                    pasta_saida / Path(arquivo.filename).name
                )

                caminho_zip = pasta_saida / "aquisicao.zip"

                #Exportar a aquisição
                if condominio == "novolar_moinho":

                    salvar_csv_novolar(df, caminho_csv)

                else:

                    salvar_csv(df, caminho_csv)

                salvar_excel(df, caminho_aquisicao_excel)

                #Copia a planilha original
                shutil.copy2(
                    caminho_excel,
                    caminho_excel_original
                )

                #Compacta os arquivos
                salvar_zip(
                    [
                        caminho_csv,
                        caminho_aquisicao_excel,
                        caminho_excel_original
                    ],
                    caminho_zip
                )

            #Envia os resultados para a tela
            return render_template(
                "rateio_excel.html",
                condominios=nomes_condominios_excel,
                condominio_selecionado=condominio,
                competencia_gerada=competencia,
                vencimento_gerado=vencimento,
                quantidade_unidades=len(df),
                total=round(total_excel, 2),
                identificador=identificador,
                aprovado=True
            )
        
        except Exception as erro:

            return render_template(
                "rateio_excel.html",
                condominios=nomes_condominios_excel,
                erro=str(erro) 
            )

    return render_template(
        "rateio_excel.html",
        condominios=nomes_condominios_excel
    )

#RATEIO POR FRAÇÃO
#Rota responsavel pela tela de rateios por fração
@app.route("/rateio-fracao")
def rateio_fracao():

    return render_template(
        "rateio_fracao.html",
        condominios=listar_condominios_fracao()
    )

@app.route("/rateio-fracao/cadastrar", methods=["POST"])
def cadastrar_rateio_fracao():

    #Recebe os dados enviados pelo formulario
    nome = request.form.get("nome", "").strip()
    arquivo = request.files.get("arquivo")

    try:

        #Valida o nome do condominio
        if not nome or not re.fullmatch(r"[\w -]+", nome):
            raise ValueError("Nome do condominio invalido")

        #Valida o arquivo enviado
        if not arquivo or not arquivo.filename.lower().endswith(".xlsx"):
            raise ValueError("Seleciona uma planilha Excel (.xlsx)")

        #Cria uma pasta temporaria para receber a planilha
        with tempfile.TemporaryDirectory() as pasta:

            caminho_excel = Path(pasta) / "referencia.xlsx"

            #Salva temporariamente o arquivo enviado
            arquivo.save(caminho_excel)

            #Valida e cadastra o condominio
            resultado = cadastrar_condominio_fracao(
                nome,
                caminho_excel
            )

            #Verifica se o cadastro foi realizado
            if not resultado or not resultado["sucesso"]:
                raise ValueError(
                    "Não foi possivel cadastrar o condomínio."
                    "Verifique se ele já está cadastrado."
                )

            # Recupera as informações da validação das fracoes
            validacao_fracoes = resultado["validacao"]

    #Trata os erros durante o cadastro
    except Exception as erro:

        return render_template(
            "rateio_fracao.html",
            condominios=listar_condominios_fracao(),
            erro=str(erro)
        )

    #Retorna a pagina com os condominios atualizados
    return render_template(
        "rateio_fracao.html",
        condominios=listar_condominios_fracao(),
        sucesso="Condomínio cadastrado com sucesso!",
        validacao_fracoes=validacao_fracoes
    )

#Rota responsavel pelo carregamento das despesas do condominio
@app.route("/rateio-fracao/despesas/<condominio>", methods=["GET"])
def carregar_despesas_fracao(condominio):

    try:

        #Carrega as despesas e os tipos de rateio do condominio
        despesas = carregar_despesas_condominio(condominio)

        #Obtem a quantidade de unidades do condominio
        quantidade_unidades = obter_quantidade_unidades(condominio)

        #Retorna as despesas em formato JSON
        return jsonify({
            "despesas": despesas,
            "quantidade_unidades": quantidade_unidades
        })

    #Trata os erros durante o carregamento
    except Exception as erro:

        #Retorna a mensagem de erro da operação
        return jsonify({"erro": str(erro)}), 400

# Rota responsavel por processar a aquisição por fração
@app.route("/rateio-fracao/processar", methods=["POST"])
def processar_rateio_fracao():

    try:

        #Recebe os dados enviados pelo JavaScript
        dados = request.get_json()

        #Captura as informações da aquisição
        condominio = dados.get("condominio")
        vencimento = dados.get("vencimento")
        competencia = dados.get("competencia")
        despesas = dados.get("despesas")

        #Localiza a planilha de referencia
        caminho_excel = buscar_planilha_fracao(condominio)

        #Valida a existencia do condominio
        if caminho_excel is None: 
            raise ValueError("Condominio não encontrado")

        #Valida e converte o vencimento para o padrão brasileiro
        vencimento = datetime.strptime(
            vencimento, "%Y-%m-%d"
        ).strftime("%d/%m/%Y")

        #Valida e converte a competencia para o padrão da aquisição
        competencia = datetime.strptime(
            competencia, "%Y-%m"
        ).strftime("%m/%Y")

        # Executa o motor de calculo do rateio por fração
        df, validacao = executar_rateio_fracao(
            caminho_excel,
            despesas,
            vencimento,
            competencia
        )

        #Consolida os totais financeiros da aquisição
        resumo = consolidar_totais(validacao)

        #Gera um identificador unico para a aquisição processada
        identificador = uuid4().hex

        #Armazena temporariamente os resultados da aquisição
        aquisicoes_fracoes[identificador] = {
            "Condominio": condominio,
            "DataFrame": df,
            "Validacao": validacao,
            "Despesas": despesas,
            "Resumo": resumo
        }

        #Retorno temporario para teste
        return jsonify({
            "sucesso": True,
            "identificador": identificador,
            "quantidade_unidades": len(df),
            "validacao": validacao.to_dict(orient="records"),
            "resumo": resumo
        })

    except Exception as erro:

        return jsonify({
            "erro": str(erro)
        }), 400

#Recebe a solicitação de finalização da aquisição por fração
@app.route("/rateio-fracao/finalizar", methods=["POST"])
def finalizar_rateio_fracao():

    try:

        #Recebe o identificador enviado pelo JavaScript
        dados = request.get_json()
        identificador = dados.get("identificador")

        if not identificador:
            raise ValueError("Identificador não informado")

        #Impede finalizações simultaneas
        with bloqueio_rateio:

            #Recupera a aquisição armazenada
            aquisicao = aquisicoes_fracoes.get(identificador)

            if aquisicao is None:
                raise ValueError(
                    "Aquisição não encontrada ou expirada"
                )

            #Recupera os dados conferidos
            condominio = aquisicao["Condominio"]
            df = aquisicao["DataFrame"]
            despesas = aquisicao["Despesas"]

            #Prepara os DataFrames para exportação
            df_excel, df_csv = preparar_exportacao(df)

            #Cria a pasta temporaria da aquisição
            pasta_saida = Path(pasta_resultados.name) / identificador
            pasta_saida.mkdir(parents=True, exist_ok=True)

            #Define os caminhos dos arquivos
            caminho_excel = pasta_saida / "aquisicao.xlsx"
            caminho_csv = pasta_saida / "aquisicao.csv"
            caminho_zip = pasta_saida / "aquisicao.zip"

            #Exportar os arquivos
            salvar_excel(df_excel, caminho_excel)
            salvar_csv(df_csv, caminho_csv)

            #Compacta os arquivos da aquisição
            salvar_zip(
                [caminho_excel, caminho_csv],
                caminho_zip
            )

            #Atualiza as configurações do condominio
            salvar_configuracoes(condominio, despesas)

            #Remvove a aquisição após a finalização bem-sucedida
            aquisicoes_fracoes.pop(identificador, None)

        #Retorna os dados da aquisições finalizada
        return jsonify({
            "sucesso": True,
            "identificador": identificador,
            "identificador_download": str(UUID(identificador)),
            "condominio": condominio,
            "quantidade_unidades": len(df),
            "quantidade_despesas": len(despesas)
        })
    except Exception as erro:

        return jsonify({
            "erro": str(erro)
        }), 400

def abrir_navegador():
    webbrowser.open("http://127.0.0.1:5000")


if __name__ == "__main__":
    threading.Timer(1.5, abrir_navegador).start()
    app.run()