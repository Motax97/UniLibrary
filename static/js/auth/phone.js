 const indicativoSelect = document.getElementById('indicativo');
    const telemovelInput = document.getElementById('telemovel');
    const telemovelCompleto = document.getElementById('telemovel_completo');

    function atualizarTelemovel() {
        // Remove espaços extras que o utilizador possa digitar
        const numeroLimpo = telemovelInput.value.replace(/\s+/g, '');
        telemovelCompleto.value = indicativoSelect.value + numeroLimpo;
    }

    indicativoSelect.addEventListener('change', atualizarTelemovel);
    telemovelInput.addEventListener('input', atualizarTelemovel);