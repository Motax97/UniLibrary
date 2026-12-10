function abrirModalPagamento(idMulta, valor) {
    document.getElementById('modal_id_multa').value = idMulta;
    document.getElementById('modal_valor').value = valor;
    
    // Preenche a data de hoje (YYYY-MM-DD)
    const hoje = new Date().toISOString().split('T')[0];
    document.getElementById('modal_data').value = hoje;
    
    // Reinicia para Numerário por defeito
    document.getElementById('modal_metodo').value = 'Numerário';
    alternarMultibanco();
    
    document.getElementById('modalPagamento').style.display = 'block';
}

function fecharModalPagamento() {
    document.getElementById('modalPagamento').style.display = 'none';
}

function alternarMultibanco() {
    const metodo = document.getElementById('modal_metodo').value;
    const blocoMB = document.getElementById('bloco_multibanco');
    const inputRef = document.getElementById('modal_referencia');

    if (metodo === 'Multibanco') {
        blocoMB.style.display = 'block';
        // Gera uma referência numérica de 9 dígitos (ex: 482 910 374)
        const ref = Math.floor(100000000 + Math.random() * 900000000);
        inputRef.value = ref;
    } else {
        blocoMB.style.display = 'none';
        inputRef.value = '';
    }
}