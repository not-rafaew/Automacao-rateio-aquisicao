// Localiza o seletor de condominios no HTML
const seletorCondominio = document.getElementById("condominio");

let quantidadeUnidades = 0;

//Armazena o identificador da aquisição em conferencia
let identificadorAquisicaoFracao = null;

// Detecta quando o condominio selecionado muda
seletorCondominio.addEventListener("change", async function () {

    // Armazena o condominio selecionado
    const condominio = seletorCondominio.value;

    //Limpa os dados do condominio anterior
    quantidadeUnidades = 0;
    renderizarDespesas({});

    // Interrompe a execução caso nenhum condominio seja selecionado
    if (!condominio) {
        return;
    }

    try {

        // Solicita as despesas do condominio ao Flask
        const resposta = await fetch(
            `/rateio-fracao/despesas/${encodeURIComponent(condominio)}`
        );

        // Converte a resposta JSON em um objeto JavaScript
        const dados = await resposta.json();

        // Verifica se a requisição foi bem-sucedida
        if (!resposta.ok) {
            throw new Error(dados.erro || "Erro ao carregar condominio");
        }

        //Verifica se o condominio continua selecionado
        if (seletorCondominio.value !== condominio) {
            return;
        }

        //Armazena a quantidade de unidades
        quantidadeUnidades = dados.quantidade_unidades;

        // Exibe as despesas recebidas na interface
        renderizarDespesas(dados.despesas);

        //Exibe a quantidade de unidades para teste
        console.log("Quantidade de unidades", quantidadeUnidades);

    } catch (erro) {

        // Exibe os erros durante a requisição
        console.error(erro.message);

    }

});

// Função responsavel por exibir as despesas na interface
function renderizarDespesas(despesas) {

    // Localiza o recipiente das despesas
    const listaDespesas = document.getElementById("listaDespesas");

    // Remove as despesas exibidas anteriormente
    listaDespesas.replaceChildren();

    // Percorre todas as despesas recebidas
    Object.entries(despesas).forEach(([nome, tipo]) => {


       // Cria a linha completa da despesa
       const linha = criarLinhaDespesa(nome, tipo);

       // Insere a linha na interface
       listaDespesas.appendChild(linha);

    });

    //Atualiza o resumo financeiro após renderizar as despesas
    atualizarTotalDespesas();

}

// Função responsavel por criar os campos de uma despesa
function criarLinhaDespesa(nome, tipo) {

    // Cria o recipiente da despesa
    const linha = document.createElement("div");
    linha.className = "linha-despesa";

    // Cria o campo com o nome da despesa
    const campoNome = document.createElement("input");
    campoNome.type = "text"
    campoNome.className = "nome-despesa";
    campoNome.value = nome;
    campoNome.required = true;

    //Cria o seletor de tipos de rateio
    const seletorTipo = document.createElement("select");
    seletorTipo.className = "tipo-rateio";
    seletorTipo.required = true;

    //Define os tipos de rateio disponiveis
    const tiposRateio = {
        "": "Selecione o tipo",
        "fracao": "Por fração",
        "igualitario": "Igualitario",
        "fixo": "Valor fixo"
    }

    //Cria as opções do seletor
    Object.entries(tiposRateio).forEach(([valor, descricao]) => {

        const opcao = document.createElement("option");

        opcao.value = valor;
        opcao.textContent = descricao;

        seletorTipo.appendChild(opcao);
    })

    // Seleciona o tipo de rateio cadastrado
    seletorTipo.value = tipo ?? "";

    //Cria o campo monetario
    const campoValor = document.createElement("input");
    campoValor.type = "number";
    campoValor.className = "valor-despesa";
    campoValor.step = "0.01";
    campoValor.placeholder = "0,00";
    campoValor.required = true;

    // Cria o botão de remover despesa
    const botaoRemover = document.createElement("button");
    botaoRemover.type = "button";
    botaoRemover.className = "remover-despesa";

    // Insere o icone de lixeira no botão
    botaoRemover.innerHTML = `
    <svg xmlns="http://www.w3.org/2000/svg"
         width="18"
         height="18"
         viewBox="0 0 24 24"
         fill="none"
         stroke="currentColor"
         stroke-width="2"
         stroke-linecap="round"
         stroke-linejoin="round"
         aria-hidden="true">
        <path d="M3 6h18"/>
        <path d="M19 6v14H5V6"/>
        <path d="M9 6V3h6v3"/>
        <path d="M10 10v6"/>
        <path d="M14 10v6"/>
    </svg>
    `;
    botaoRemover.setAttribute("aria-label", "Remover despesa");

    botaoRemover.title = "Remover despesa";

    //Detecta o clique no botão remover
    botaoRemover.addEventListener("click", function () {

        //Remove somente a linha correspondente
        linha.remove();

        atualizarTotalDespesas();
    });

    //Adicione os campos ao recipiente
    linha.appendChild(campoNome);
    linha.appendChild(seletorTipo);
    linha.appendChild(campoValor);
    linha.appendChild(botaoRemover);

    //Atualiza o total enquanto o usuario digita o valor
    campoValor.addEventListener("input", atualizarTotalDespesas);

    //Atualiza o total quando o tipo rateio é alterado
    seletorTipo.addEventListener("change", atualizarTotalDespesas);

    //Retorna a linha completa
    return linha;

}

//Localiza o botão de adicionar despesas
const botaoAdicionarDespesa = document.getElementById("adicionarDespesa");

// Detecta o clique no botão de adicionar despesas
botaoAdicionarDespesa.addEventListener("click", function () {

    //Verifica se existe um condominio selecionado
    if (!seletorCondominio.value) {
        alert("Selecione um condominio primeiro.");
        return;
    }

    //Localiza o recipiente das despesas
    const listaDespesas = document.getElementById("listaDespesas");

    // Cria uma nova despesa com os campos vazios
    const linha = criarLinhaDespesa("", "");

    //Insere a nova despesa na interface
    listaDespesas.appendChild(linha);

    //Atualiza o resumo após adicionar uma despesa
    atualizarTotalDespesas();

});

// Função responsavel por calcular o total informado das despesas
function calcularTotalDespesas() {

    //Inicializa o acumulador
    let total = 0;

    //Localiza todas as linhas de despesas
    const linhas = document.querySelectorAll(".linha-despesa");

    // Percorre cada despesa da interface
    linhas.forEach(linha => {

        //Localiza os campos da despesa
        const campoValor = linha.querySelector(".valor-despesa");
        const seletorTipo = linha.querySelector(".tipo-rateio");

        //Converte o valor informado em numero
        const valor = Number(campoValor.value);

        //Identifica o tipo de rateio
        const tipo = seletorTipo.value;

        // Aplica a regra correspondente ao tipo de rateio
        if (tipo === "fixo") {

            total += valor * quantidadeUnidades;
        } else if (tipo === "fracao" || tipo === "igualitario") {

            total += valor;
        }
    });

    //Retorna o total das despesas
    return total;

}

// Função responsavel por atualizar o resumo financeiro da aquisição
function atualizarTotalDespesas()  {

    // Obtém o toal calculado das despesas
    const total = calcularTotalDespesas();

    //Localiza os elementos do resumo financeiro
    const campoTotal = document.getElementById("totalDespesas");
    const campoUnidades = document.getElementById("quantidadeUnidadesExibida");

    //Formata o total para o padrão monetario brasileiro
    const totalFormatado = total.toLocaleString("pt-BR", {
        style: "currency",
        currency: "BRL"

    });

    //Atualiza o total exibido na interface
    campoTotal.textContent = totalFormatado;

    // Atualiza a quantidade de unidades exibida
    campoUnidades.textContent = `Quantidade de unidades: ${quantidadeUnidades}`;

}

// Função responsavel por coletar e validar as despesas da interface
function coletarDespesas() {

    //Inicializa o objeto que armazenara as despesas
    const despesas = Object.create(null);

    //Localiza todas as linhas de despesas
    const linhas = document.querySelectorAll(".linha-despesa");

    // Verifica se existe pelo menos uma despesa
    if (linhas.length === 0) {
        throw new Error("Adicione pelo menos uma despesa.")
    }

    //Percorre todas as despesas da interface
    linhas.forEach(linha => {

        //Localiza os campos da despesa
        const campoNome = linha.querySelector(".nome-despesa");
        const campoTipo = linha.querySelector(".tipo-rateio");
        const campoValor = linha.querySelector(".valor-despesa");

        //Obtém as informações preenchidas pelo usuario
        const nome = campoNome.value.trim();
        const tipo = campoTipo.value;
        const valor = campoValor.value;

        //Valida o nome da despesa
        if (!nome) {
            throw new Error ("Existe uma despesa sem nome.");
        }

        // Impede despesas duplicadas
        if (Object.hasOwn(despesas, nome)) {
            throw new Error(`Despesa duplicada ${nome}`);
        }

        //Valida o tipo de rateio
        if (!["fracao", "igualitario", "fixo"].includes(tipo)) {
            throw new Error(`Tipo de rateio invalido: ${nome}`);
        }

        // Valida o preenchimento do valor
        if (valor === "" || !campoValor.validity.valid) {
            throw new Error(`Informe um valor valido para: ${nome}`);
        }

        //Armazena a despesa no objeto
        despesas[nome] = {
            tipo: tipo,
            valor: valor
        };
    });

    //Retorna todas as despesas coletadas
    return despesas;
}

// Função responsavel por coletar os dados gerais da aquisição
function coletarDadosAquisicao() {

    //Captura os dados preenchidos pelo usuario
    const condominio = document.getElementById("condominio").value;
    const vencimento = document.getElementById("vencimento").value;
    const competencia = document.getElementById("competencia").value;

    //Valida a seleção do condominio
    if (!condominio) {
        throw new Error("Selecione um condomínio");
    }

    //Verifica se o condominio foi carregado corretamente
    if (quantidadeUnidades <= 0) {
        throw new Error("Aguarde o carregamento do condomínio");
    }

    //Valida o preenchimento do vencimento
    if (!vencimento) {
        throw new Error("Informe o vencimento");
    }

    //Valida o preenchimento da competencia
    if (!competencia) {
        throw new Error("informe a competência.");
    }

    //Coleta e valida todas as despesas da aquisição
    const despesas = coletarDespesas();

    //Retorna os dados completos da aquisição
    return {
        condominio: condominio,
        vencimento: vencimento,
        competencia: competencia,
        despesas: despesas
    };

}

//Localiza o botão responsavel por gerar a aqusição
const botaoGerarAquisicao = document.getElementById("gerarAquisicaoFracao");


//Detecta o clique no botão de gerar aquisição
botaoGerarAquisicao.addEventListener("click", async function () {

    try {

        //Coleta e valida os dados da aquisição
        const dados = coletarDadosAquisicao();

        // Envia os dados para a rota de processamento do Flask
        const resposta = await fetch("/rateio-fracao/processar", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(dados)
        });

        //Converte a resposta do Flask em um objeto JavaScript
        const resultado = await resposta.json();

        //Verifica se ocorreu algum erro no processamento
        if (!resposta.ok) {
            throw new Error(
                resultado.erro || "Erro ao processar aquisição."
            );
        }

        //Aramzena o identificador da aquisição processada
        identificadorAquisicaoFracao = resultado.identificador;

        //Exibe o resultado do processamento para conferencia
        console.log("Resultado da aquisição", resultado);

        //Preenche a tabela com os resultados da validação
        renderizarTabelaValidacao(resultado.validacao);

        //Preenche o resumo financeiro
        renderizarResumoConferencia(
            resultado.resumo,
            dados.condominio,
            resultado.quantidade_unidades
        );

        //Exibe a situação geral da aquisição
        renderizarMensagemValidacao(resultado.validacao)

        //Abre o modal após o processamento bem-sucedido
        controlarModalConferencia(true);

    } catch (erro) {

        // Apresenta a mensagem de erro ao usuario
        alert(erro.message);
    }
});

// Controla a abertura e o fechamento do modal de conferencia
function controlarModalConferencia(abrir) {

    const modal = document.getElementById("modalConferenciaFracao");

    //Limpa o identificador quando a conferencia é encerrada
    if (!abrir) {

        identificadorAquisicaoFracao = null;
    }


    // define a visibilidade do modal conforma o parametro recebido
    modal.style.display = abrir ? "flex" : "none";
}

//Fecha o modal pelo botão 
document.getElementById("fecharConferenciaFracao")
    .addEventListener("click", function () {

        controlarModalConferencia(false);
    });

// Fecha o modal e permite editar os dados da aquisição
document.getElementById("voltarEditarFracao")
    .addEventListener("click", function () {

        controlarModalConferencia(false);
    });

// Função responsavel por preencher a tabela de conferencia
function renderizarTabelaValidacao(validacao) {

    //Localiza o corpo da tabela
    const tabela = document.getElementById("tabelaValidacaoFracao");

    //Remove os resultados da aquisição anterior
    tabela.replaceChildren();

    //Percorre todas as despesas validadas pelo Flask
    validacao.forEach(despesa => {

        //Cria uma nova linha da tabela
        const linha = document.createElement("tr");

        //Identifica a classe visual conforme o status da despesa
        const classeValidacao = obterClasseValidacao(
            despesa["Status"]
        );

        //Define os valores das celulas na ordem do cabecalho
        const valores = [
            despesa["Despesa"],
            formatarMoeda(despesa["Valor Informado"]),
            formatarMoeda(despesa["Valor Calculado"]),
            formatarDiferenca(despesa["Diferença"]),
            despesa["Status"]

        ];


        //Pecoree os valores e cria as celulas da linha
        valores.forEach((valor, indice) => {

            const celula = document.createElement("td");

            celula.textContent = valor;

            //Aplica a classe visual nas colunas Diferença e Status
            if (indice === 3 || indice === 4) {

                celula.classList.add(classeValidacao);
            }

            linha.appendChild(celula);
        });

        //Insere a linha completa na tabela
        tabela.appendChild(linha);

    });

}

//Função responsavel por formatar valores monetarios
function formatarMoeda(valor) {

    //Converte o valor recebido e aplica o padrão brasileiro
    return Number(valor).toLocaleString("pt-BR", {
        style: "currency",
        currency: "BRL"
    })
}

//Função responsavel por formatar diferenças financeiras
function formatarDiferenca(valor) {

    //Converte o valor recebido em numero
    const numero = Number(valor);

    //Adiciona o sinal positivo quando existe um acrescimo
    if (numero > 0) {
        return `+ ${formatarMoeda(numero)}`;
    }

    // Mantem a formatação original para valores negativos ou zerados
    return formatarMoeda(numero);
}

// Função responsavel por exibir o resumo financeiro no modal
function renderizarResumoConferencia(resumo, condominio, quantidade) {

    // Localiza os elementos do resumo financeiro
    const campoCondominio = document.getElementById(
        "condominioConferenciaFracao"
    );

    const campoInformado = document.getElementById(
        "totalInformadoFracao"
    );

    const campoCalculado = document.getElementById(
        "totalCalculadoFracao"
    );

    const campoDiferenca = document.getElementById(
        "diferencaGeralFracao"
    );

    // Formata o nome do condominio
    const nomeCondominio = condominio.replaceAll("_", " ");

    // Exibe a identificação do condominio
    campoCondominio.textContent =
        `${nomeCondominio} — ${quantidade} unidades`;

    // Exibe os totais financeiros recebidos do Flask
    campoInformado.textContent = formatarMoeda(
        resumo.total_informado
    );

    campoCalculado.textContent = formatarMoeda(
        resumo.total_calculado
    );

    campoDiferenca.textContent = formatarDiferenca(
        resumo.diferenca_geral
    );

}

// Define a classe visual de cada status financeiro.
function obterClasseValidacao(status) {

    if (status === "Sem diferença") {

        return "validacao-sem-diferenca";

    } else if (
        status === "Possivel arredondamento" ||
        status === "Divergência nas frações"
    ) {

        return "validacao-arredondamento";

    } else {

        return "validacao-verificar";

    }
}

// Exibe a mensagem geral da conferência financeira.
function renderizarMensagemValidacao(validacao) {

    const campoMensagem = document.getElementById(
        "mensagemValidacaoFracao"
    );

    // Identifica os diferentes resultados da validação.
    const possuiDiferenca = validacao.some(
        despesa =>
            obterClasseValidacao(despesa["Status"]) ===
            "validacao-verificar"
    );

    const possuiArredondamento = validacao.some(
        despesa =>
            despesa["Status"] === "Possivel arredondamento"
    );

    const possuiDivergenciaFracoes = validacao.some(
        despesa =>
            despesa["Status"] === "Divergência nas frações"
    );

    // Remove a classificação visual anterior.
    campoMensagem.classList.remove(
        "validacao-sem-diferenca",
        "validacao-arredondamento",
        "validacao-verificar"
    );

    // Prioriza resultados que precisam de verificação.
    if (possuiDiferenca || validacao.length === 0) {

        campoMensagem.textContent =
            "Existem resultados que precisam de verificação.";

        campoMensagem.classList.add("validacao-verificar");

    } else if (
        possuiDivergenciaFracoes &&
        possuiArredondamento
    ) {

        campoMensagem.textContent =
            "Foram identificadas divergências nas frações " +
            "e possíveis diferenças de arredondamento.";

        campoMensagem.classList.add("validacao-arredondamento");

    } else if (possuiDivergenciaFracoes) {

        campoMensagem.textContent =
            "Foram identificadas diferenças relacionadas " +
            "às frações ideais cadastradas.";

        campoMensagem.classList.add("validacao-arredondamento");

    } else if (possuiArredondamento) {

        campoMensagem.textContent =
            "Possíveis diferenças de arredondamento.";

        campoMensagem.classList.add("validacao-arredondamento");

    } else {

        campoMensagem.textContent =
            "Todas as despesas estão sem diferença financeira.";

        campoMensagem.classList.add("validacao-sem-diferenca");

    }
}


// Localiza o botão de finalização da aquisição
const botaoFinalizarAquisicao = document.getElementById(
    "finalizarAquisicaoFracao"
);

// Processa a solicitação de finalização
botaoFinalizarAquisicao.addEventListener("click", async function () {

    // Verifica se existe uma aquisição em conferencia
    if (!identificadorAquisicaoFracao) {

        alert("Nenhuma aquisição disponível para finalização.");
        return;

    }

    // Impede cliques repetidos durante o processamento
    botaoFinalizarAquisicao.disabled = true;
    botaoFinalizarAquisicao.textContent = "Finalizando...";

    const botaoVoltar = document.getElementById("voltarEditarFracao");
    const botaoFechar = document.getElementById("fecharConferenciaFracao");

    // Impede o fechamento do modal durante a finalização
    botaoVoltar.disabled = true;
    botaoFechar.disabled = true;

    try {

        // Envia o identificador da aquisição ao backend
        const resposta = await fetch("/rateio-fracao/finalizar", {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                identificador: identificadorAquisicaoFracao
            })

        });

        // Recebe o resultado da finalização
        const resultado = await resposta.json();

        // Verifica se ocorreu algum erro
        if (!resposta.ok || !resultado.sucesso) {

            throw new Error(
                resultado.erro || "Erro ao finalizar aquisição."
            );

        }

        // Inicia o download do arquivo ZIP
        window.location.href =
            `/download/${resultado.identificador_download}/completa`;

        // Fecha o modal e limpa o identificador
        controlarModalConferencia(false);

    } catch (erro) {

        // Informa o erro ao usuario
        alert(erro.message);

    } finally {

        // Restaura os botões após o processamento
        botaoFinalizarAquisicao.disabled = false;
        botaoFinalizarAquisicao.textContent = "Finalizar aquisição";

        botaoVoltar.disabled = false;
        botaoFechar.disabled = false;

    }

});