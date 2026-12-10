// Pré-visualização imediata da foto selecionada
function previsualizarImagem(event) {
    const reader = new FileReader();
    reader.onload = function() {
        document.getElementById('preview-foto').src = reader.result;
    };
    if (event.target.files[0]) {
        reader.readAsDataURL(event.target.files[0]);
    }
}

// Validação visual em tempo real para ajudar o utilizador
function verificarRequisitos() {
    const pass = document.getElementById('nova_password').value;
    const confirm = document.getElementById('confirmar_password').value;
    const feedback = document.getElementById('pass-feedback');
    const matchFeedback = document.getElementById('match-feedback');

    if (pass.length === 0) {
        feedback.style.color = '#666';
        matchFeedback.textContent = '';
        return;
    }

    const regex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*[!@#$%^&*(),.?":{}|<>_\-+=\[\]\\\/~`]).{8,}$/;
    if (regex.test(pass)) {
        feedback.style.color = 'green';
        feedback.textContent = '✔ Palavra-passe forte.';
    } else {
        feedback.style.color = 'red';
        feedback.textContent = '✖ Requer 8+ caracteres, 1 maiúscula, 1 minúscula e 1 símbolo.';
    }

    if (confirm.length > 0) {
        if (pass === confirm) {
            matchFeedback.style.color = 'green';
            matchFeedback.textContent = '✔ As palavras-passe coincidem.';
        } else {
            matchFeedback.style.color = 'red';
            matchFeedback.textContent = '✖ As palavras-passe não coincidem.';
        }
    }
}