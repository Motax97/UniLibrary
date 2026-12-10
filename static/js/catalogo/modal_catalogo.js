 const modal = document.getElementById('modalRequisicao');
  const form = document.getElementById('formRequisicao');
  const textoConfirmacao = document.getElementById('textoConfirmacao');
  const passoData = document.getElementById('passoData');
  const inputData = document.getElementById('data_dev_prev');
  const btnProsseguir = document.getElementById('btnProsseguir');
  const btnConfirmarFinal = document.getElementById('btnConfirmarFinal');

  // Função auxiliar para formatar YYYY-MM-DD na hora local
  function formatarDataLocal(data) {
    const ano = data.getFullYear();
    const mes = String(data.getMonth() + 1).padStart(2, '0');
    const dia = String(data.getDate()).padStart(2, '0');
    return `${ano}-${mes}-${dia}`;
  }

  function iniciarRequisicao(urlAction, tituloLivro) {
    // Repor estado inicial do modal
    form.action = urlAction;
    textoConfirmacao.textContent = `Tens a certeza que pretendes requisitar o livro '${tituloLivro}'?`;
    passoData.style.display = 'none';
    btnProsseguir.style.display = 'inline-block';
    btnConfirmarFinal.style.display = 'none';
    inputData.value = '';

    // Definir data mínima (amanhã) e máxima (4 semanas a partir de hoje)
    const hoje = new Date();
    
    const amanha = new Date(hoje);
    amanha.setDate(hoje.getDate() + 1);
    inputData.min = formatarDataLocal(amanha);

    const maxData = new Date(hoje);
    maxData.setDate(hoje.getDate() + 28); // 4 semanas exatas (28 dias) a partir de hoje
    inputData.max = formatarDataLocal(maxData);

    modal.showModal();
  }

  function mostrarCampoData() {
    textoConfirmacao.textContent = 'Escolhe a data prevista para a devolução:';
    passoData.style.display = 'block';
    btnProsseguir.style.display = 'none';
    btnConfirmarFinal.style.display = 'inline-block';
  }

  function fecharModal() {
    modal.close();
  }