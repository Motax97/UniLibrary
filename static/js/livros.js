let estadoTabela = {
    idLivro: null,
    pagina: 1,
    filtro: '',
    ordenarPor: 'id_copia_livro',
    direcao: 'asc'
};

let timeoutFiltro = null;

function abrirModalCopias(idLivro, tituloLivro) {
    document.getElementById('modalTitulo').innerText = 'Cópias: ' + tituloLivro;
    document.getElementById('inputFiltroCopias').value = '';
    
    // Reinicia o estado ao abrir um novo livro
    estadoTabela = {
        idLivro: idLivro,
        pagina: 1,
        filtro: '',
        ordenarPor: 'id_copia_livro',
        direcao: 'asc'
    };

    document.getElementById('modalCopias').style.display = 'flex';
    carregarDadosCopias();
}

function carregarDadosCopias() {
    const tbody = document.getElementById('listaCopiasBody');
    tbody.style.opacity = '1'; 
  

    const params = new URLSearchParams({
        pagina: estadoTabela.pagina,
        por_pagina: 5,
        filtro: estadoTabela.filtro,
        ordenar_por: estadoTabela.ordenarPor,
        direcao: estadoTabela.direcao
    });

    fetch(`admin/livros/${estadoTabela.idLivro}/copias?${params.toString()}`)
        .then(response => response.json())
        .then(resposta => {
            tbody.style.opacity = '1'
            tbody.innerHTML = '';
            const copias = resposta.dados;

            if (copias.length === 0) {
                tbody.innerHTML = '<tr><td colspan="5" style="text-align:center;">Nenhuma cópia encontrada.</td></tr>';
            } else {
                copias.forEach(copia => {
                    const tr = document.createElement('tr');
                    const badgeCor = copia.emprestado ?  '#dc3545' : '#28a745' ;
                    const badgeTexto = copia.emprestado ? 'Indisponível' : 'Disponível';

                    tr.innerHTML = `
                        <td><strong>${copia.id_copia_livro}</strong></td>
                        <td>${copia.estado}</td>
                        <td>${copia.numero_exemplar}</td>
                        <td>
                            <span style="background-color: ${badgeCor}; color: white; padding: 3px 8px; border-radius: 12px; font-size: 0.85em;">
                                ${badgeTexto}
                            </span>
                        </td>
                        <td>
                            <a href="admin/copias/editar/${copia.id_copia_livro}" class="btn-edit">Editar</a>
                        </td>
                    `;
                    tbody.appendChild(tr);
                });
            }

            // Atualizar controlos de paginação
            document.getElementById('indicadorPagina').innerText = `Página ${resposta.pagina_atual} de ${resposta.total_paginas}`;
            document.getElementById('infoTotalCopias').innerText = `Total: ${resposta.total_registos} cópia(s)`;
            document.getElementById('btnPaginaAnterior').disabled = resposta.pagina_atual <= 1;
            document.getElementById('btnPaginaSeguinte').disabled = resposta.pagina_atual >= resposta.total_paginas;
        })
        .catch(error => {
            tbody.style.opacity = '1';
            console.error('Erro:', error);
            tbody.innerHTML = '<tr><td colspan="5" style="text-align:center; color:red;">Erro ao carregar as cópias.</td></tr>';
        });
}

function alterarOrdenacao(coluna) {
    if (estadoTabela.ordenarPor === coluna) {
        estadoTabela.direcao = estadoTabela.direcao === 'asc' ? 'desc' : 'asc';
    } else {
        estadoTabela.ordenarPor = coluna;
        estadoTabela.direcao = 'asc';
    }
    estadoTabela.pagina = 1; // Volta à primeira página ao ordenar
    carregarDadosCopias();
}

function filtrarCopias() {
    // Aguarda 300ms após o utilizador parar de escrever para não sobrecarregar o servidor
    clearTimeout(timeoutFiltro);
    timeoutFiltro = setTimeout(() => {
        estadoTabela.filtro = document.getElementById('inputFiltroCopias').value;
        estadoTabela.pagina = 1;
        carregarDadosCopias();
    }, 300);
}

function mudarPagina(delta) {
    estadoTabela.pagina += delta;
    carregarDadosCopias();
}

function fecharModalCopias() {
    document.getElementById('modalCopias').style.display = 'none';
    clearTimeout(timeoutFiltro); // Opcional: cancela pesquisas pendentes
}
